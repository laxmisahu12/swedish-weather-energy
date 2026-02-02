import streamlit as st
import snowflake.connector
from datetime import datetime

st.title("🔧 Snowflake Connection Test")

st.markdown("---")

# Display secrets (masked)
st.subheader("1️⃣ Configuration Check")

try:
    st.write("**Snowflake Account:**", st.secrets["snowflake"]["account"])
    st.write("**Database:**", st.secrets["snowflake"]["database"])
    st.write("**Schema:**", st.secrets["snowflake"]["schema"])
    st.write("**Warehouse:**", st.secrets["snowflake"]["warehouse"])
    st.write("**User:**", st.secrets["snowflake"]["user"])
    st.write("**Password:**", "***" * len(st.secrets["snowflake"]["password"]))
    st.success("✅ Secrets loaded successfully!")
except Exception as e:
    st.error(f"❌ Error loading secrets: {e}")
    st.stop()

st.markdown("---")

# Test connection
st.subheader("2️⃣ Connection Test")

try:
    with st.spinner("Connecting to Snowflake..."):
        conn = snowflake.connector.connect(
            user=st.secrets["snowflake"]["user"],
            password=st.secrets["snowflake"]["password"],
            account=st.secrets["snowflake"]["account"],
            warehouse=st.secrets["snowflake"]["warehouse"],
            database=st.secrets["snowflake"]["database"],
            schema=st.secrets["snowflake"]["schema"],
            role=st.secrets["snowflake"].get("role", "ACCOUNTADMIN"),
            login_timeout=30,
            network_timeout=30,
            client_session_keep_alive=True,
            ocsp_response_cache_filename=None
        )
    
    st.success("✅ Connected to Snowflake successfully!")
    
    # Get connection info
    cursor = conn.cursor()
    
    # Test query 1: Current database info
    st.markdown("---")
    st.subheader("3️⃣ Connection Details")
    
    cursor.execute("""
        SELECT 
            CURRENT_DATABASE() as database,
            CURRENT_SCHEMA() as schema,
            CURRENT_WAREHOUSE() as warehouse,
            CURRENT_USER() as user,
            CURRENT_ROLE() as role,
            CURRENT_TIMESTAMP() as timestamp
    """)
    
    result = cursor.fetchone()
    
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Current Database:**", result[0])
        st.write("**Current Schema:**", result[1])
        st.write("**Current Warehouse:**", result[2])
    with col2:
        st.write("**Current User:**", result[3])
        st.write("**Current Role:**", result[4])
        st.write("**Server Time:**", result[5])
    
    # Test query 2: Check if tables exist
    st.markdown("---")
    st.subheader("4️⃣ Table Availability Check")
    
    # Check for fact table
    cursor.execute(f"""
        SHOW TABLES LIKE 'FACT_DAILY_WEATHER_ENERGY' 
        IN SCHEMA {st.secrets["snowflake"]["database"]}.{st.secrets["snowflake"]["schema"]}
    """)
    
    fact_table_exists = len(cursor.fetchall()) > 0
    
    if fact_table_exists:
        st.success("✅ FACT_DAILY_WEATHER_ENERGY table found!")
    else:
        st.error("❌ FACT_DAILY_WEATHER_ENERGY table not found!")
    
    # Check for staging tables
    cursor.execute(f"""
        SHOW TABLES IN SCHEMA {st.secrets["snowflake"]["database"]}.{st.secrets["snowflake"]["schema"]}
    """)
    
    tables = cursor.fetchall()
    
    if tables:
        st.write(f"**Found {len(tables)} tables in schema:**")
        for table in tables:
            st.write(f"- {table[1]}")  # table[1] is the table name
    else:
        st.warning("⚠️ No tables found in schema!")
    
    # Test query 3: Sample data
    if fact_table_exists:
        st.markdown("---")
        st.subheader("5️⃣ Sample Data Test")
        
        cursor.execute(f"""
            SELECT 
                DATE,
                LOCATION,
                AVG_TEMPERATURE,
                AVG_WIND_SPEED,
                WIND_PRODUCTION_MWH,
                TOTAL_PRODUCTION_MWH
            FROM {st.secrets["snowflake"]["database"]}.{st.secrets["snowflake"]["schema"]}.FACT_DAILY_WEATHER_ENERGY
            ORDER BY DATE DESC
            LIMIT 5
        """)
        
        rows = cursor.fetchall()
        
        if rows:
            st.success(f"✅ Retrieved {len(rows)} sample rows!")
            
            # Display as table
            import pandas as pd
            df = pd.DataFrame(rows, columns=[
                'Date', 'Location', 'Avg Temp', 'Avg Wind Speed', 
                'Wind Production', 'Total Production'
            ])
            st.dataframe(df, use_container_width=True)
            
            # Data statistics
            st.markdown("---")
            st.subheader("6️⃣ Data Statistics")
            
            cursor.execute(f"""
                SELECT 
                    COUNT(*) as total_rows,
                    COUNT(DISTINCT DATE) as unique_dates,
                    COUNT(DISTINCT LOCATION) as unique_locations,
                    MIN(DATE) as earliest_date,
                    MAX(DATE) as latest_date
                FROM {st.secrets["snowflake"]["database"]}.{st.secrets["snowflake"]["schema"]}.FACT_DAILY_WEATHER_ENERGY
            """)
            
            stats = cursor.fetchone()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Rows", f"{stats[0]:,}")
                st.metric("Unique Dates", stats[1])
            with col2:
                st.metric("Unique Locations", stats[2])
            with col3:
                st.metric("Earliest Date", stats[3])
                st.metric("Latest Date", stats[4])
            
            st.success("🎉 All tests passed! Your Snowflake connection is working perfectly!")
            
        else:
            st.warning("⚠️ Table exists but contains no data!")
    
    cursor.close()
    conn.close()
    
except snowflake.connector.errors.ProgrammingError as e:
    st.error(f"❌ Snowflake Programming Error: {e}")
    st.info("**Possible issues:**")
    st.write("- Table name might be incorrect")
    st.write("- Schema name might be wrong")
    st.write("- User doesn't have permission to access the table")
    
    with st.expander("Full Error Details"):
        st.code(str(e))
    
except snowflake.connector.errors.DatabaseError as e:
    st.error(f"❌ Database Error: {e}")
    st.info("**Possible issues:**")
    st.write("- Account identifier might be wrong")
    st.write("- Warehouse might be suspended")
    st.write("- Database/Schema might not exist")
    
    with st.expander("Full Error Details"):
        st.code(str(e))
    
except Exception as e:
    st.error(f"❌ Connection Error: {e}")
    st.info("**Common issues:**")
    st.write("1. **Account format**: Should be `abc12345` (without region) or `abc12345.eu-north-1`")
    st.write("2. **Password**: Check for special characters that might need escaping")
    st.write("3. **Network**: Make sure you can access Snowflake from your network")
    st.write("4. **Warehouse**: Make sure warehouse is not suspended")
    
    with st.expander("Full Error Details"):
        st.code(str(e))

st.markdown("---")
st.markdown("### 🔍 Troubleshooting Tips")

with st.expander("Common Fixes"):
    st.markdown("""
    **If connection fails:**
    
    1. **Check account identifier:**
       - Go to Snowflake → Click your name → Account
       - Copy the account identifier exactly
       - Format: `abc12345` or `abc12345.eu-north-1`
    
    2. **Verify credentials:**
       - Username is case-sensitive
       - Password should be in quotes in secrets.toml
    
    3. **Check warehouse:**
       - In Snowflake, run: `ALTER WAREHOUSE COMPUTE_WH RESUME;`
    
    4. **Verify schema exists:**
       - In Snowflake, run: `SHOW SCHEMAS IN DATABASE WEATHER_ENERGY;`
       - Use the exact schema name in secrets.toml
    
    5. **Test in Snowflake directly:**
```sql
       SELECT * FROM WEATHER_ENERGY.YOUR_SCHEMA.FACT_DAILY_WEATHER_ENERGY LIMIT 1;
```
    """)