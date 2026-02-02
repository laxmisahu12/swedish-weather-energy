import snowflake.connector
import sys

print("Testing Snowflake Connection...")
print("=" * 50)

# Replace these with your actual values
USER = "LAXMISAHU698"
PASSWORD = "laxmiSahu@698698"
ACCOUNT = "WPRPGUR-ZI01925"  # Try different formats

print(f"User: {USER}")
print(f"Account: {ACCOUNT}")
print(f"Warehouse: COMPUTE_WH")
print(f"Database: WEATHER_ENERGY")
print("=" * 50)

try:
    print("\n1. Attempting connection...")
    
    conn = snowflake.connector.connect(
        user=USER,
        password=PASSWORD,
        account=ACCOUNT,
        warehouse='COMPUTE_WH',
        database='WEATHER_ENERGY',
        schema='GOLD',
        login_timeout=30,
        network_timeout=30
    )
    
    print("✅ Connection successful!\n")
    
    cursor = conn.cursor()
    
    print("2. Testing query...")
    cursor.execute("SELECT CURRENT_VERSION()")
    version = cursor.fetchone()[0]
    print(f"✅ Snowflake version: {version}\n")
    
    print("3. Getting account info...")
    cursor.execute("""
        SELECT 
            CURRENT_ACCOUNT(),
            CURRENT_REGION(),
            CURRENT_DATABASE(),
            CURRENT_SCHEMA()
    """)
    
    result = cursor.fetchone()
    print(f"Account: {result[0]}")
    print(f"Region: {result[1]}")
    print(f"Database: {result[2]}")
    print(f"Schema: {result[3]}")
    
    print("\n✅ All tests passed!")
    
    cursor.close()
    conn.close()
    
except snowflake.connector.errors.DatabaseError as e:
    print(f"\n❌ Database Error: {e}")
    print("\nTroubleshooting:")
    print("1. Check account identifier format")
    print("2. Verify credentials")
    print("3. Check if IP is whitelisted (if network policy exists)")
    sys.exit(1)
    
except Exception as e:
    print(f"\n❌ Error: {type(e).__name__}: {e}")
    sys.exit(1)