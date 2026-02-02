from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from datetime import datetime
import requests

def fetch_energy_data():
    # Correct eSett endpoint for production unit types
    # We must specify at least one MBA (SE3 is Stockholm/Gothenburg area)
    url = "https://api.opendata.esett.com/EXP16/Volumes"

    params = {
    "start": "2025-01-01T00:00:00.000Z",
    "end": "2025-01-02T00:00:00.000Z",
    "mba": "10Y1001A1001A44P"
}
    
    response = requests.get(url, params=params)
    if not response.text:
        raise ValueError("eSett API returned an empty response.")
    
    response.raise_for_status()
    return response.json()

with DAG('svk_energy_ingestion', start_date=datetime(2025, 1, 27), schedule_interval='@hourly', catchup=False) as dag:
    
    fetch_energy = PythonOperator(
        task_id='fetch_from_esett',
        python_callable=fetch_energy_data
    )

    load_energy = SnowflakeOperator(
        task_id='load_to_bronze_energy',
        snowflake_conn_id='snowflake_conn',
        sql="""
        INSERT INTO WEATHER_ENERGY.BRONZE.RAW_SVK_ENERGY (timestamp, production_mwh, source_type)
        SELECT value:timestamp, value:production, value:type
        FROM TABLE(FLATTEN(input => PARSE_JSON('{{ task_instance.xcom_pull(task_ids="fetch_from_esett") | tojson }}')))
        """
    )

    fetch_energy >> load_energy