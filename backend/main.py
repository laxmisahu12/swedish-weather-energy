"""
Swedish Weather & Energy Analytics API
FastAPI backend for connecting Snowflake to Lovable frontend
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import snowflake.connector
from datetime import datetime, timedelta
import os
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
import pandas as pd
from functools import lru_cache

# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI(
    title="Swedish Weather & Energy API",
    description="API for accessing Swedish weather and energy production data",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Configuration - Allow all origins for development
# In production, replace with your actual Vercel domain
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to ["https://your-app.vercel.app"] in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Snowflake Configuration
SNOWFLAKE_CONFIG = {
    "user": os.getenv("SNOWFLAKE_USER"),
    "password": os.getenv("SNOWFLAKE_PASSWORD"),
    "account": os.getenv("SNOWFLAKE_ACCOUNT"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
    "database": os.getenv("SNOWFLAKE_DATABASE", "WEATHER_ENERGY"),
    "schema": os.getenv("SNOWFLAKE_SCHEMA", "DBT_LAXMI_DEV"),
    "role": os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN")
}

# Validate configuration
def validate_config():
    """Ensure all required environment variables are set"""
    required = ["user", "password", "account"]
    missing = [k for k in required if not SNOWFLAKE_CONFIG.get(k)]
    if missing:
        raise ValueError(f"Missing required Snowflake config: {', '.join(missing)}")

validate_config()

# Database Connection
@lru_cache()
def get_snowflake_connection():
    """Create and cache Snowflake connection"""
    try:
        conn = snowflake.connector.connect(
            user=SNOWFLAKE_CONFIG["user"],
            password=SNOWFLAKE_CONFIG["password"],
            account=SNOWFLAKE_CONFIG["account"],
            warehouse=SNOWFLAKE_CONFIG["warehouse"],
            database=SNOWFLAKE_CONFIG["database"],
            schema=SNOWFLAKE_CONFIG["schema"],
            role=SNOWFLAKE_CONFIG["role"],
            login_timeout=30,
            network_timeout=30
        )
        return conn
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to connect to Snowflake: {str(e)}")

def run_query(query: str) -> List[Dict[str, Any]]:
    """Execute Snowflake query and return results as list of dicts"""
    conn = get_snowflake_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(query)
        
        # Get column names
        columns = [desc[0].lower() for desc in cursor.description]
        
        # Fetch all results
        results = cursor.fetchall()
        
        # Convert to list of dicts
        data = []
        for row in results:
            row_dict = {}
            for col, val in zip(columns, row):
                # Convert datetime to string
                if isinstance(val, datetime):
                    row_dict[col] = val.strftime('%Y-%m-%d')
                # Convert Decimal to float
                elif hasattr(val, '__float__'):
                    row_dict[col] = float(val)
                else:
                    row_dict[col] = val
            data.append(row_dict)
        
        return data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")
    
    finally:
        cursor.close()

# API Endpoints

@app.get("/")
def read_root():
    """API root endpoint"""
    return {
        "name": "Swedish Weather & Energy API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "stats": "/api/stats",
            "weather_energy": "/api/weather-energy",
            "cities": "/api/cities",
            "correlation": "/api/correlation",
            "monthly": "/api/monthly-summary"
        }
    }

@app.get("/health")
def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        query = "SELECT 1"
        run_query(query)
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Unhealthy: {str(e)}")

@app.get("/api/stats")
def get_statistics():
    """
    Get summary statistics
    
    Returns overall metrics including:
    - Total days of data
    - Number of cities
    - Average temperature
    - Average wind production
    - Total energy produced
    """
    try:
        query = f"""
            SELECT 
                COUNT(DISTINCT date) as total_days,
                COUNT(DISTINCT location) as total_cities,
                ROUND(AVG(avg_temperature), 2) as avg_temperature,
                ROUND(MIN(avg_temperature), 2) as min_temperature,
                ROUND(MAX(avg_temperature), 2) as max_temperature,
                ROUND(AVG(wind_production_mwh), 2) as avg_wind_production,
                ROUND(SUM(total_production_mwh), 0) as total_energy_produced,
                ROUND(SUM(wind_production_mwh), 0) as total_wind_energy,
                MAX(date) as latest_date,
                MIN(date) as earliest_date
            FROM {SNOWFLAKE_CONFIG['database']}.{SNOWFLAKE_CONFIG['schema']}.FACT_DAILY_WEATHER_ENERGY
            WHERE date IS NOT NULL
        """
        
        data = run_query(query)
        
        if data:
            stats = data[0]
            # Calculate renewable percentage
            if stats['total_energy_produced'] and stats['total_wind_energy']:
                stats['wind_percentage'] = round(
                    (stats['total_wind_energy'] / stats['total_energy_produced']) * 100, 2
                )
            else:
                stats['wind_percentage'] = 0
            
            return {
                "success": True,
                "stats": stats
            }
        
        return {
            "success": False,
            "message": "No data available"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/weather-energy")
def get_weather_energy_data(
    city: Optional[str] = Query(None, description="City name (e.g., Stockholm) or 'all' for all cities"),
    days: int = Query(90, ge=1, le=365, description="Number of days to retrieve (1-365)"),
    limit: int = Query(1000, ge=1, le=10000, description="Maximum number of records to return")
):
    """
    Get weather and energy production data
    
    Parameters:
    - city: Filter by city name (Stockholm, Gothenburg, Malmö, Uppsala) or 'all'
    - days: Number of days to retrieve (default: 90)
    - limit: Maximum records to return (default: 1000)
    """
    try:
        # Build WHERE clause
        where_clause = f"WHERE date >= DATEADD('day', -{days}, CURRENT_DATE()) AND date IS NOT NULL"
        
        if city and city.lower() != "all":
            where_clause += f" AND LOWER(location) = LOWER('{city}')"
        
        query = f"""
            SELECT 
                date,
                location,
                ROUND(avg_temperature, 2) as avg_temperature,
                ROUND(avg_wind_speed, 2) as avg_wind_speed,
                ROUND(wind_production_mwh, 0) as wind_production_mwh,
                ROUND(total_production_mwh, 0) as total_production_mwh
            FROM {SNOWFLAKE_CONFIG['database']}.{SNOWFLAKE_CONFIG['schema']}.FACT_DAILY_WEATHER_ENERGY
            {where_clause}
            ORDER BY date DESC, location
            LIMIT {limit}
        """
        
        data = run_query(query)
        
        return {
            "success": True,
            "data": data,
            "count": len(data),
            "filters": {
                "city": city or "all",
                "days": days
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/cities")
def get_cities():
    """Get list of available cities"""
    try:
        query = f"""
            SELECT DISTINCT location as city
            FROM {SNOWFLAKE_CONFIG['database']}.{SNOWFLAKE_CONFIG['schema']}.FACT_DAILY_WEATHER_ENERGY
            WHERE location IS NOT NULL
            ORDER BY location
        """
        
        data = run_query(query)
        cities = [row['city'] for row in data]
        
        return {
            "success": True,
            "cities": cities,
            "count": len(cities)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/correlation")
def get_correlation_data(days: int = Query(90, ge=7, le=365)):
    """
    Get wind speed vs production correlation data
    
    Returns daily aggregated data for correlation analysis
    """
    try:
        query = f"""
            SELECT 
                date,
                ROUND(AVG(avg_wind_speed), 2) as avg_wind_speed,
                ROUND(SUM(wind_production_mwh), 0) as total_wind_production
            FROM {SNOWFLAKE_CONFIG['database']}.{SNOWFLAKE_CONFIG['schema']}.FACT_DAILY_WEATHER_ENERGY
            WHERE date >= DATEADD('day', -{days}, CURRENT_DATE())
              AND date IS NOT NULL
              AND avg_wind_speed IS NOT NULL
              AND wind_production_mwh IS NOT NULL
            GROUP BY date
            ORDER BY date
        """
        
        data = run_query(query)
        
        # Calculate Pearson correlation if enough data
        correlation = None
        if len(data) > 2:
            df = pd.DataFrame(data)
            correlation = round(df['avg_wind_speed'].corr(df['total_wind_production']), 3)
        
        return {
            "success": True,
            "data": data,
            "correlation_coefficient": correlation,
            "count": len(data)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/monthly-summary")
def get_monthly_summary(months: int = Query(12, ge=1, le=24)):
    """
    Get monthly aggregated summary
    
    Returns monthly totals for energy production and weather averages
    """
    try:
        query = f"""
            SELECT 
                DATE_TRUNC('month', date) as month,
                ROUND(AVG(avg_temperature), 2) as avg_temperature,
                ROUND(AVG(avg_wind_speed), 2) as avg_wind_speed,
                ROUND(SUM(wind_production_mwh), 0) as total_wind_production,
                ROUND(SUM(total_production_mwh), 0) as total_production,
                COUNT(DISTINCT date) as days_in_month
            FROM {SNOWFLAKE_CONFIG['database']}.{SNOWFLAKE_CONFIG['schema']}.FACT_DAILY_WEATHER_ENERGY
            WHERE date >= DATEADD('month', -{months}, CURRENT_DATE())
              AND date IS NOT NULL
            GROUP BY DATE_TRUNC('month', date)
            ORDER BY month DESC
        """
        
        data = run_query(query)
        
        # Calculate renewable percentage for each month
        for row in data:
            if row['total_production'] and row['total_wind_production']:
                row['wind_percentage'] = round(
                    (row['total_wind_production'] / row['total_production']) * 100, 2
                )
            else:
                row['wind_percentage'] = 0
        
        return {
            "success": True,
            "data": data,
            "count": len(data)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/city-comparison")
def get_city_comparison():
    """Compare statistics across all cities"""
    try:
        query = f"""
            SELECT 
                location as city,
                ROUND(AVG(avg_temperature), 2) as avg_temperature,
                ROUND(AVG(avg_wind_speed), 2) as avg_wind_speed,
                ROUND(SUM(wind_production_mwh), 0) as total_wind_production,
                COUNT(DISTINCT date) as days_recorded
            FROM {SNOWFLAKE_CONFIG['database']}.{SNOWFLAKE_CONFIG['schema']}.FACT_DAILY_WEATHER_ENERGY
            WHERE date >= DATEADD('day', -90, CURRENT_DATE())
              AND date IS NOT NULL
              AND location IS NOT NULL
            GROUP BY location
            ORDER BY location
        """
        
        data = run_query(query)
        
        return {
            "success": True,
            "data": data,
            "count": len(data)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Error handlers
@app.exception_handler(404)
def not_found_handler(request, exc):
    return {
        "success": False,
        "error": "Endpoint not found",
        "message": "The requested endpoint does not exist. Check /docs for available endpoints."
    }

@app.exception_handler(500)
def internal_error_handler(request, exc):
    return {
        "success": False,
        "error": "Internal server error",
        "message": str(exc)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=True
    )