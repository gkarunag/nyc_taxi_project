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

markdown
Copy code

3. Install dependencies:
pip install -r requirements.txt

kotlin
Copy code

4. Create database by importing data:
python importer.py

markdown
Copy code

5. Run the server:
python manage.py runserver

yaml
Copy code

---

## API Endpoints

Once the server is running, you can access:

- Busiest hours  
/busiest-hours

diff
Copy code

- Revenue analysis  
/revenue-analysis

diff
Copy code

- Long distance trips  
/long-distance-trips

diff
Copy code

- Location hotspots  
/location-hotspots

makefile
Copy code

Example:
http://127.0.0.1:8000/busiest-hours

yaml
Copy code

---

## Notes

- Database files are ignored using `.gitignore`.
- The project is designed to keep code and data separate.
- Data must be regenerated locally using `importer.py`.

---

## Author
Gobi Karunagaran







