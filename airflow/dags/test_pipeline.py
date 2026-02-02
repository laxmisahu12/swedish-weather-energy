from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from datetime import datetime
import requests

def test_smhi_api():
    # Fetching a single temperature point for Stockholm
    response = requests.get("https://opendata-download-metobs.smhi.se/api/version/1.0/parameter/1/station/98210/period/latest-hour/data.json")
    response.raise_for_status()
    print(f"API Connection Successful! Data: {response.json()['value'][0]['value']}°C")

with DAG('smoke_test_swedish_pipeline', start_date=datetime(2025, 1, 1), schedule_interval=None, catchup=False) as dag:
    
    api_test = PythonOperator(
        task_id='test_smhi_api_connection',
        python_callable=test_smhi_api
    )

    snowflake_test = SnowflakeOperator(
        task_id='test_snowflake_query',
        snowflake_conn_id='snowflake_conn',
        sql="SELECT CURRENT_TIMESTAMP(), 'Connection successful' as status;"
    )

    api_test >> snowflake_test