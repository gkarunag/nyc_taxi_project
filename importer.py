"""
NYC Taxi Parquet → SQLite Importer

This script loads NYC taxi parquet data into SQLite using batch processing.
Optimized for:
- Low memory usage
- Fast bulk inserts
- Robust handling of NaN values
- Analytical query performance using generated columns + indexes
"""

import sqlite3
import pyarrow.parquet as pq
from pathlib import Path
from time import time
import math

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "nyc_taxi.db"
PARQUET_PATH = BASE_DIR / "data/yellow_tripdata_2025-02.parquet"

# Keeping batch size at 100k so memory stays low and inserts are fast
CHUNK_SIZE = 100_000


def to_int(x):
    """Safely convert to int. Replace None or NaN with 0."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return 0
    return int(x)


def to_float(x):
    """Safely convert to float. Replace None or NaN with 0.0."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return 0.0
    return float(x)


def create_schema(conn):
    """
    Create schema with GENERATED columns for hour and weekday.

    Why this change:
    ----------------
    Earlier we were calculating hour and weekday dynamically in SQL using
    substr() and strftime(). That forces SQLite to scan millions of rows
    and compute these values every time a query runs.

    By introducing:
      - pickup_hour  (pre-computed hour)
      - pickup_weekday (pre-computed weekday)

    SQLite stores these values once at insert time and can index them.
    This converts full table scans into fast index lookups.
    """

    conn.executescript("""
    PRAGMA journal_mode = WAL;
    PRAGMA synchronous = OFF;
    PRAGMA temp_store = MEMORY;

    DROP TABLE IF EXISTS trips;

    CREATE TABLE trips (
        trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
        pickup_datetime TEXT,
        dropoff_datetime TEXT,

        -- Generated columns (pre-calculated once at insert time)
        pickup_hour TEXT GENERATED ALWAYS AS (substr(pickup_datetime, 12, 2)) STORED,
        pickup_weekday INTEGER GENERATED ALWAYS AS (strftime('%w', pickup_datetime)) STORED,

        passenger_count INTEGER,
        trip_distance REAL,
        pickup_location_id INTEGER,
        dropoff_location_id INTEGER,
        fare_amount REAL,
        tip_amount REAL,
        total_amount REAL
    );

    -- Indexes for fastest analytics
    CREATE INDEX idx_pickup_hour ON trips(pickup_hour);
    CREATE INDEX idx_pickup_weekday ON trips(pickup_weekday);

    CREATE INDEX idx_revenue_covering
        ON trips(pickup_weekday, total_amount, fare_amount, tip_amount);

    CREATE INDEX idx_long_trip_covering
        ON trips(trip_distance, fare_amount);

    CREATE INDEX idx_hotspot_covering
        ON trips(pickup_location_id, fare_amount, trip_distance);
    """)


def import_parquet():
    if not PARQUET_PATH.exists():
        raise FileNotFoundError(f"Parquet file not found: {PARQUET_PATH}")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Creating schema and indexes...")
    create_schema(conn)

    # Removing existing records so each run always starts with a clean table.
    # This avoids duplicate rows if the importer is executed multiple times.
    print("Clearing old data.. Starting fresh import...")
    cur.execute("DELETE FROM trips")
    conn.commit()    
    print("Existing records removed. Starting fresh load from parquet file...")
    
    parquet = pq.ParquetFile(PARQUET_PATH)

    insert_sql = """
    INSERT INTO trips (
        pickup_datetime, dropoff_datetime, passenger_count,
        trip_distance, pickup_location_id, dropoff_location_id,
        fare_amount, tip_amount, total_amount
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    total_rows = 0
    start = time()

    for batch in parquet.iter_batches(batch_size=CHUNK_SIZE):
        df = batch.to_pandas()

        rows = [
            (
                str(r.tpep_pickup_datetime),
                str(r.tpep_dropoff_datetime),
                to_int(r.passenger_count),
                to_float(r.trip_distance),
                to_int(r.PULocationID),
                to_int(r.DOLocationID),
                to_float(r.fare_amount),
                to_float(r.tip_amount),
                to_float(r.total_amount),
            )
            for r in df.itertuples(index=False)
        ]

        cur.executemany(insert_sql, rows)
        conn.commit()

        total_rows += len(rows)
        print(f"Inserted {total_rows:,} records")

    # Build statistics so SQLite query planner can choose the best indexes
    print("Running ANALYZE for query optimization...")
    conn.execute("ANALYZE;")
    conn.commit()

    elapsed = time() - start
    speed = int(total_rows / elapsed)

    print("\n===== Import Summary =====")
    print(f"Total rows imported : {total_rows:,}")
    print(f"Time taken          : {elapsed:.2f} seconds")
    print(f"Import speed        : {speed:,} rows/second")
    print("==========================")

    conn.close()


if __name__ == "__main__":
    import_parquet()
