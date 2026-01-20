# NYC Taxi Data Analysis API

This project provides REST APIs to analyze NYC Taxi trip data.  
It exposes endpoints to get busiest hours, revenue insights, long-distance trips, and location hotspots.

The database file is not included in this repository because it is large and environment-specific.  
You can generate it locally using the provided importer script.

---

## Tech Stack
- Python
- Django / Django REST Framework
- SQLite (for local development)
- Pandas / PyArrow (for data processing)

---

## Setup Instructions

1. Clone the repository:
2. Create and activate virtual environment:
python -m venv venv
.\venv\Scripts\activate



3. Install dependencies:
pip install -r requirements.txt



4. Create database by importing data:
python importer.py



5. Run the server:
python manage.py runserver



---

## API Endpoints

Once the server is running, you can access:

- Busiest hours  
/busiest-hours



- Revenue analysis  
/revenue-analysis



- Long distance trips  
/long-distance-trips



- Location hotspots  
/location-hotspots



Example:
http://127.0.0.1:8000/busiest-hours



---

## Notes

- Database files are ignored using `.gitignore`.
- The project is designed to keep code and data separate.
- Data must be regenerated locally using `importer.py`.

---

## Author
Gobi Karunagaran







