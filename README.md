# Website-Backend

Backend app for main site containing APIs for patient and admin portals

## Setup for local development

0. Prerequisites: Install Python 3.10 and MySQL Server (and optionally MySQL Workbench) on your machine
1. Create a virtual environment (`pip install virtualenv` and `virtualenv venv`)
2. Activate the virtual env (`source venv/bin/activate` on unix, `venv\Scripts\Activate` on windows) (Note: for the following steps your virtual environment MUST BE activate or you will run into problems!)
3. Install libraries into venv (`pip install -r requirements.txt`)
4. Create a copy of .env.example, rename it ".env", and fill in details (e.g. MYSQL_PWD should be your local MySQL admin user's password)
5. Create a local test database by running `database_init.py` (`python database_init.py`), please view the code before running the script as you may need to uncomment out some lines.
6. Create a local food database by doing the following:
   - getting a copy of `embeddings.json` from the Dropbox (`ECG/Patient Portal Files/embeddings.json`) and placing it in `Website-Backend/food_api/utils/data/`(so the file's new location will be at`Website-Backend/food_api/utils/data/embeddings.json`)
   - running `cd food_api` (if you are not already in the `food_api` directory) and run `python food_nutrient_info_init.py`
7. Modify `app.py` (in the main directory). On the last line of the file, you should see the line `app.run(host='0.0.0.0', port=5001)`. On your local machine, you change this line to `app.run(debug=True, port=5001)`
8. Finally, in your terminal (assuming you are in the main directory, Website-Backend/), run `python app.py`.

Now, you should have the website backend running on `http://localhost:5001`. You should be able to see requests in your terminal. If there are errors, they should automatically be logged in your terminal and at `Website-Backend/app.log`

Quick Tip: You can see if your website is working by going to `http://localhost:5001` in your local browser. It should return a static page that says "Welcome to the Flask App!"

# Updates

- When new modules are installed with pip, update requirements.txt (`pip freeze > requirements.txt`)
- When db schema changes are made, update database_init.py (most of the time you will be updating this) OR food_nutrient_info_init.py (if you are updating the database of food items we have stored)
- API keys and sensitive information should go in the .env file, and the variable name (without the actual key attached) should also be stored in .env.example
- On the production server (on the VM), changes to the backend are not automatically detected like they are in Debug mode. Stop the server (Pressing `Ctrl + C` in the terminal), and then restart it (`python app.py`)
