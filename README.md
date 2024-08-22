# Website-Backend
Backend app for main site containing APIs for patient and admin portals

## Setup for local development
0. Install Python 3.10 on your machine
1. Create a virtual environment (`pip install virtualenv` and `virtualenv venv`)
2. Activate the virtual env (`source venv/bin/activate` on unix, `venv\Scripts\Activate` on windows)
3. Install libraries into venv (`pip install -r requirements.txt`)
4. Create a copy of .env.example, rename it ".env", and fill in details (e.g. MYSQL_PWD should be your local MySQL admin user's password)
5. Create a local test database by running database_init.py (`python database_init.py`)
6. Create a local food database by running `cd food_api` and `python food_nutrient_info_init.py`

# Updates
- When new modules are installed with pip, update requirements.txt (`pip freeze > requirements.txt`)
- When db schema changes are made, update database_init.py
