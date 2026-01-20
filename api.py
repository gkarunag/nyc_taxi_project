"""
NYC Taxi Analytics REST API

Thin FastAPI layer on top of SQLite.
All heavy computation is done in SQL using pre-generated columns and indexes.
"""

from fastapi import FastAPI, HTTPException
import sqlite3
from pathlib import Path
import time

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "nyc_taxi.db"


def execute_query(query, query_name="SQL Query"):
    """
    Executes a SQL query and logs execution time.
    Centralized error handling and performance monitoring.
    """
    conn = None
    start_time = time.perf_counter()

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query)
        rows = [dict(row) for row in cur.fetchall()]
        return rows

    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    finally:
        elapsed = time.perf_counter() - start_time
        print(f"[PERF] {query_name} executed in {elapsed:.4f} seconds")
        if conn:
            conn.close()


@app.get("/busiest-hours")
def busiest_hours():
    """
    Uses pre-generated pickup_hour column.
    No substr() or strftime() at query time → index-only scan.
    """
    q = """
    SELECT 
        pickup_hour AS hour,
        COUNT(*) AS trip_count
    FROM trips
    GROUP BY pickup_hour
    ORDER BY trip_count DESC
    LIMIT 5;
    """
    return execute_query(q, "Busiest Hours Query")


@app.get("/revenue-analysis")
def revenue_analysis():
    """
    Uses pre-generated pickup_weekday column.
    This removes expensive strftime() calls and makes the query extremely fast.
    """
    q = """
    SELECT 
        CASE pickup_weekday
            WHEN 0 THEN 'Sunday'
            WHEN 1 THEN 'Monday'
            WHEN 2 THEN 'Tuesday'
            WHEN 3 THEN 'Wednesday'
            WHEN 4 THEN 'Thursday'
            WHEN 5 THEN 'Friday'
            WHEN 6 THEN 'Saturday'
        END AS day_name,
        SUM(total_amount) AS total_revenue,
        ROUND(AVG(fare_amount), 2) AS avg_fare,
        ROUND(AVG(tip_amount), 2) AS avg_tip
    FROM trips
    WHERE total_amount > 0
    GROUP BY pickup_weekday;
    """
    return execute_query(q, "Revenue Analysis Query")


@app.get("/long-distance-trips")
def long_distance_trips():
    """
    Single scan query.
    Uses covering index on (trip_distance, fare_amount).
    """
    q = """
    SELECT 
        COUNT(*) AS total_trips,
        SUM(CASE WHEN trip_distance > 20 THEN 1 ELSE 0 END) AS long_trips,

        ROUND(
            SUM(CASE WHEN trip_distance > 20 THEN fare_amount ELSE 0 END) /
            NULLIF(SUM(CASE WHEN trip_distance > 20 THEN trip_distance ELSE 0 END), 0),
        2) AS avg_long_fare_per_mile,

        ROUND(
            SUM(fare_amount) / NULLIF(SUM(trip_distance), 0),
        2) AS avg_fare_per_mile_all,

        ROUND(
            (SUM(CASE WHEN trip_distance > 20 THEN 1 ELSE 0 END) * 100.0) / COUNT(*),
        2) AS percentage_long_trips
    FROM trips
    WHERE trip_distance > 0;
    """
    return execute_query(q, "Long Distance Trips Query")


@app.get("/location-hotspots")
def location_hotspots():
    """
    Uses covering index on (pickup_location_id, fare_amount, trip_distance).
    Optimized for GROUP BY + ORDER BY.
    """
    q = """
    SELECT 
        pickup_location_id,
        COUNT(*) AS total_trips,
        ROUND(AVG(fare_amount), 2) AS avg_fare,
        ROUND(AVG(trip_distance), 2) AS avg_distance
    FROM trips
    WHERE pickup_location_id > 0
    GROUP BY pickup_location_id
    ORDER BY total_trips DESC
    LIMIT 10;
    """
    return execute_query(q, "Location Hotspots Query")
