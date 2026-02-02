from airflow import DAG
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from datetime import datetime

with DAG('test_snowflake_connection', start_date=datetime(2025, 1, 1), schedule_interval=None) as dag:
    SnowflakeOperator(
        task_id='verify_snowflake',
        snowflake_conn_id='snowflake_conn', # Match your Connection ID
        sql='SELECT CURRENT_VERSION();'
    )