import pandas as pd
import json
import mysql.connector
from dotenv import load_dotenv
from os import getenv
load_dotenv()

# Load the CSV files
food_stats = pd.read_csv('NUTRIENT AMOUNT.csv')
food_name = pd.read_csv('FOOD NAME.csv', encoding='ISO-8859-1')

# Filter the food_stats for the relevant nutrient IDs
nutrient_ids = [208, 204, 203, 205, 269]
filtered_stats = food_stats[food_stats['NutrientID'].isin(nutrient_ids)]

# Pivot the dataframe to have nutrient values as columns
pivoted_stats = filtered_stats.pivot(
    index='FoodID', columns='NutrientID', values='NutrientValue').reset_index()

# Rename the columns based on the nutrient IDs
pivoted_stats.columns.name = None
pivoted_stats = pivoted_stats.rename(columns={
    208: 'Calories',
    204: 'Fat',
    203: 'Protein',
    205: 'Carbs',
    269: 'Total Sugar'
})

# Merge the dataframes on FoodID
merged = pd.merge(food_name, pivoted_stats, on='FoodID')

# Create the new dataframe with the required columns
result = merged[['FoodID', 'FoodCode', 'FoodDescription',
                 'Calories', 'Fat', 'Protein', 'Carbs', 'Total Sugar']]

result = result.drop('FoodID', axis=1)
result = result.fillna(0)
# print(result)
result['serving_sizes'] = None

measure_name = pd.read_csv("MEASURE NAME.csv", encoding='ISO-8859-1')
measure_name = measure_name.drop(columns=['MeasureDescriptionF'], axis=1)

conversion_factors = pd.read_csv(
    "CONVERSION FACTOR.csv", encoding='ISO-8859-1')
conversion_factors = conversion_factors.drop(
    columns=['ConvFactorDateOfEntry'], axis=1)

merged_df = pd.merge(conversion_factors, measure_name[[
                     'MeasureID', 'MeasureDescription']], on='MeasureID', how='left')
conversion_factors['MeasureID'] = merged_df['MeasureDescription']

for i, row in result.iterrows():
    food_id = row['FoodCode']
    serving_sizes = conversion_factors[conversion_factors['FoodID'] == food_id][[
        'MeasureID', 'ConversionFactorValue']].set_index('MeasureID').to_dict()['ConversionFactorValue']
    result.at[i, 'serving_sizes'] = json.dumps(serving_sizes)

print(result)

# Connect to the MySQL database
with mysql.connector.connect(
    host='localhost',
    user=getenv("MYSQL_USER"),
    password=getenv("MYSQL_PWD"),
    database=getenv("DATABASE")
) as connection:
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS food_nutrient_info (
                food_code INT PRIMARY KEY,
                food_description TEXT,
                calories FLOAT,
                fat FLOAT,
                protein FLOAT,
                carbs FLOAT,
                total_sugar FLOAT,
                serving_sizes TEXT,
                created_by_user BOOLEAN DEFAULT 0, 
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            insert_query = """
            INSERT INTO food_nutrient_info (food_code, food_description, calories, fat, protein, carbs, total_sugar, serving_sizes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            # Insert the dataframe records into the table
            for row in result.itertuples(index=False):
                cursor.execute(insert_query, tuple(row))

            # Commit the transaction
            connection.commit()
        except:
            connection.rollback()
            print("Error while creating table or inserting data for food_api")