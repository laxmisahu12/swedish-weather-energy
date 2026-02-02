# data_generation/load_to_snowflake.py
import snowflake.connector
import pandas as pd
from snowflake.connector.pandas_tools import write_pandas

# Snowflake connection
conn = snowflake.connector.connect(
    user='YOUR_USERNAME',
    password='YOUR_PASSWORD',
    account='YOUR_ACCOUNT',  # e.g., 'abc12345.eu-north-1'
    warehouse='COMPUTE_WH',
    database='WEATHER_ENERGY',
    schema='BRONZE'
)

print("✅ Connected to Snowflake")

# Load weather data
print("\n🔄 Loading weather data...")
weather_df = pd.read_csv('weather_data.csv')
weather_df['timestamp'] = pd.to_datetime(weather_df['timestamp'])

success, nchunks, nrows, _ = write_pandas(
    conn=conn,
    df=weather_df,
    table_name='RAW_SMHI_WEATHER',
    database='WEATHER_ENERGY',
    schema='BRONZE',
    quote_identifiers=False
)

print(f"✅ Loaded {nrows} weather records")

# Load energy data
print("\n🔄 Loading energy data...")
energy_df = pd.read_csv('energy_data.csv')
energy_df['timestamp'] = pd.to_datetime(energy_df['timestamp'])

success, nchunks, nrows, _ = write_pandas(
    conn=conn,
    df=energy_df,
    table_name='RAW_SVK_ENERGY',
    database='WEATHER_ENERGY',
    schema='BRONZE',
    quote_identifiers=False
)

print(f"✅ Loaded {nrows} energy records")

conn.close()
print("\n✅ All data loaded successfully!")