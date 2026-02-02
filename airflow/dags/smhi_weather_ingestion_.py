from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from datetime import datetime, timedelta
import requests
import json

def fetch_smhi_weather():
    # Stations: Stockholm (98210), Gothenburg (71420), Malmö (52240)
    stations = {'Stockholm': '98230', 'Gothenburg': '71420', 'Malmö': '52240'}
    weather_data = []
    
    for city, sid in stations.items():
        # url = f"https://opendata-download-metobs.smhi.se/api/version/1.0/parameter/1/station/{sid}/period/latest-hour/data.json"
        url = f"https://opendata-download-metobs.smhi.se/api/version/1.0/parameter/1/station/{sid}/period/latest-months/data.json"
        response = requests.get(url)
        response.raise_for_status() # Stop if the API is down
        
        data = response.json()
        weather_data.append({
            'city': city,
            'temp': data['value'][0]['value'],
            'timestamp': datetime.fromtimestamp(data['value'][0]['date']/1000).isoformat()
        })
    return weather_data

with DAG(
    'smhi_weather_ingestion_',
    start_date=datetime(2025, 1, 27),
    schedule_interval='@hourly',
    catchup=False
) as dag:

    fetch_weather = PythonOperator(
        task_id='fetch_from_smhi',
        python_callable=fetch_smhi_weather

    )

    # Use a Snowflake Stage or Direct Insert for Bronze Layer
    load_to_snowflake = SnowflakeOperator(
        task_id='load_to_bronze',
        snowflake_conn_id='snowflake_conn',
        sql="""
        INSERT INTO WEATHER_ENERGY.BRONZE.RAW_SMHI_WEATHER (location, timestamp, temperature)
        SELECT value:location, value:timestamp, value:temperature
        FROM TABLE(FLATTEN(input => PARSE_JSON('{{ task_instance.xcom_pull(task_ids="fetch_from_smhi") | tojson }}')))
        """
    )

    fetch_weather >> load_to_snowflake