import json
import requests
import pandas as pd
import os
import sqlite3 as sql
import time
from datetime import datetime, timezone
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

DATA_DIR = os.path.join(PROJECT_ROOT, "data")
os.makedirs(DATA_DIR, exist_ok=True)

load_dotenv()
api_key = os.getenv("API_KEY")

def init_db(cursor, conn):
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS weather_info (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                City TEXT,
                Weather TEXT,
                Weather_Description TEXT,
                Temperature REAL,
                Feels_like REAL,
                Temp_min REAL,
                Temp_max REAL,
                Pressure INTEGER,
                Humidity INTEGER,
                Clouds INTEGER,
                Event_time TEXT,
                Ingestion_time TEXT
                )
    ''')
    conn.commit()

# API LAYER
def fetch_data(City):
    try:
        weather_data = requests.get(
            f"https://api.openweathermap.org/data/2.5/weather?q={City},PH&units=metric&APPID={api_key}"
            , timeout=5)

        data = weather_data.json()

        if weather_data.status_code == 200:
            data_dict = format_data(data)
            return data_dict
        else:
            print(City, "failed:", data.get("message"))
            
    except requests.exceptions.RequestException:
        print("No internet / Request failed for", City)

def format_data(data):
    # capture the current timestamp when the data is fetched
    own_dt = int(time.time())

    # raw data from the API response, seperated by category
    weather = data.get('weather', [{}])[0].get('description')
    weather_main = data.get('weather', [{}])[0].get('main')

    main = data.get('main', {})
    temp = main.get('temp')
    feels_like = main.get('feels_like')
    temp_min = main.get('temp_min')
    temp_max = main.get('temp_max')
    pressure = main.get('pressure')
    humidity = main.get('humidity')

    wind = data.get('wind', {})
    wind_speed = wind.get('speed')
    wind_deg = wind.get('deg')

    visibility = data.get('visibility')

    clouds = data.get('clouds', {}).get('all')

    api_dt = data.get('dt')
    api_tz = data.get('timezone')

    sys = data.get('sys', {})
    sunrise = sys.get('sunrise')
    sunset = sys.get('sunset')

    city = data.get('name')

    country = sys.get('country')

    coord = data.get('coord', {})
    lat = coord.get('lat')
    lon = coord.get('lon')

    data_dict = {
        'city': city,
        'country': country,
        'lat': lat,
        'lon': lon,
        'own_dt_unix': own_dt,
        'dt_unix': api_dt,
        'timezone_s': api_tz,
        'weather_main': weather_main,
        'weather_description': weather,
        'temp_C': temp,
        'feels_like_C': feels_like,
        'temp_min_C': temp_min,
        'temp_max_C': temp_max,
        'pressure_hPa': pressure,
        'humidity_%': humidity,
        'wind_speed_m/s': wind_speed,
        'wind_deg°': wind_deg,
        'visibility_m': visibility,
        'clouds_%': clouds,
        'sunrise_unix': sunrise,
        'sunset_unix': sunset
    }

    store_raw_data(data_dict)
    return data_dict



# RAW STORAGE LAYER
def store_raw_data(data_dict): 
    # store the raw data into a csv
    raw_df = pd.DataFrame([data_dict])

    csv_file = os.path.join(DATA_DIR, 'raw_weather_data.csv')
    if not os.path.isfile(csv_file):
        raw_df.to_csv(csv_file, index=False)
    else:
        raw_df.to_csv(csv_file, mode='a', header=False, index=False)

# PROCESS LAYER
def insert_weather_data(data_dict, cursor, conn):
    event_time = datetime.fromtimestamp(data_dict['dt_unix'], tz=timezone.utc)
    ingestion_time = datetime.fromtimestamp(data_dict['own_dt_unix'], tz=timezone.utc)

    # display the data for debugging purposes
    display_data = {
        'City': data_dict['city'],
        'Weather': data_dict['weather_main'],
        'Weather_Description': data_dict['weather_description'],
        'Temperature': data_dict['temp_C'],
        'Feels_like': data_dict['feels_like_C'],
        'Temp_min': data_dict['temp_min_C'],
        'Temp_max': data_dict['temp_max_C'],
        'Pressure': data_dict['pressure_hPa'],
        'Humidity': data_dict['humidity_%'],
        'Clouds': data_dict['clouds_%'],
        'Event_time': event_time,
        'Ingestion_time': ingestion_time
    }

    cursor.execute('''INSERT OR IGNORE INTO weather_info 
                (City, Weather, Weather_Description, Temperature, Feels_like, Temp_min, Temp_max, Pressure, Humidity, Clouds, Event_time, Ingestion_time) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                (data_dict['city'], data_dict['weather_main'],
                 data_dict['weather_description'], data_dict['temp_C'],
                 data_dict['feels_like_C'], data_dict['temp_min_C'],
                 data_dict['temp_max_C'], data_dict['pressure_hPa'],
                 data_dict['humidity_%'], data_dict['clouds_%'],
                 event_time, ingestion_time)
                )
    conn.commit()

cities = [
    "Quezon City",
    "Manila",
    "Davao City",
    "Caloocan",
    "Taguig",
    "Zamboanga City",
    "Cebu City",
    "Cagayan de Oro",
    "Iloilo City",
    "Bacolod",
    "Baguio",
    "Angeles City",
    "General Santos",
    "Puerto Princesa"
]

def show_data(cursor):
    cursor.execute("SELECT * FROM weather_info")
    columns = [desc[0] for desc in cursor.description]
    print(" | ".join(columns))
    rows = cursor.fetchall()
    print("-" * 50)
    for row in rows:
        print(" | ".join(str(item) for item in row))

def run_etl():
    db_path = os.path.join(DATA_DIR, "Weather_data.db")
    conn = sql.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    cursor = conn.cursor()

    init_db(cursor, conn)
    for city in cities:
        data_dict = fetch_data(city)
        insert_weather_data(data_dict, cursor, conn)

    show_data(cursor)

run_etl()