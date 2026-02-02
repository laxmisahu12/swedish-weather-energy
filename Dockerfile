FROM apache/airflow:2.7.1

# Switch to root to perform system-level tasks if needed
USER root
RUN apt-get update && apt-get install -y build-essential

# Switch back to airflow user to install python packages safely
USER airflow
RUN pip install --no-cache-dir \
    apache-airflow-providers-snowflake==5.1.0 \
    snowflake-connector-python==3.6.0