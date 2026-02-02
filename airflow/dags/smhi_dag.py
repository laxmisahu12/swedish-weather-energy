from airflow import DAG
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'Laxmi Sahu',
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'smhi_weather_ingestion',
    default_args=default_args,
    start_date=datetime(2025, 1, 27),
    schedule_interval='@hourly',
    catchup=False
) as dag:

    # Example task to verify connection
    check_snowflake = SnowflakeOperator(
        task_id='check_snowflake_connection',
        snowflake_conn_id='snowflake_conn',
        sql="SELECT CURRENT_VERSION();"
    )