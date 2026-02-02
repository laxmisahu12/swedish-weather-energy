# data_generation/generate_test_data.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import uuid

def generate_weather_data(days=90):
    """
    Generate realistic Swedish weather data for Stockholm, Gothenburg, Malmö, Uppsala
    """
    
    cities = [
        {'name': 'Stockholm', 'lat': 59.3293, 'lon': 18.0686, 'base_temp': 5},
        {'name': 'Gothenburg', 'lat': 57.7089, 'lon': 11.9746, 'base_temp': 6},
        {'name': 'Malmö', 'lat': 55.6050, 'lon': 13.0038, 'base_temp': 7},
        {'name': 'Uppsala', 'lat': 59.8586, 'lon': 17.6389, 'base_temp': 4},
    ]
    
    records = []
    start_date = datetime.now() - timedelta(days=days)
    
    for city in cities:
        for day in range(days):
            current_date = start_date + timedelta(days=day)
            
            # Generate hourly data for each day
            for hour in range(24):
                timestamp = current_date.replace(hour=hour, minute=0, second=0)
                
                # Realistic temperature patterns
                # Winter (Dec-Feb): -5 to 5°C
                # Spring (Mar-May): 0 to 15°C
                # Summer (Jun-Aug): 15 to 25°C
                # Autumn (Sep-Nov): 5 to 15°C
                
                month = timestamp.month
                
                if month in [12, 1, 2]:  # Winter
                    base_temp = city['base_temp'] - 5
                    temp_variation = 10
                elif month in [3, 4, 5]:  # Spring
                    base_temp = city['base_temp'] + 5
                    temp_variation = 10
                elif month in [6, 7, 8]:  # Summer
                    base_temp = city['base_temp'] + 15
                    temp_variation = 8
                else:  # Autumn
                    base_temp = city['base_temp'] + 5
                    temp_variation = 10
                
                # Daily temperature variation (colder at night)
                if 0 <= hour <= 6:  # Night
                    hour_adjustment = -3
                elif 7 <= hour <= 11:  # Morning
                    hour_adjustment = 0
                elif 12 <= hour <= 17:  # Afternoon (warmest)
                    hour_adjustment = 3
                else:  # Evening
                    hour_adjustment = -1
                
                temperature = base_temp + hour_adjustment + np.random.normal(0, 2)
                
                # Wind speed (m/s) - higher in winter and coastal cities
                base_wind = 5 if city['name'] in ['Gothenburg', 'Malmö'] else 3
                wind_speed = max(0, base_wind + np.random.normal(0, 2))
                if month in [12, 1, 2]:  # Windier in winter
                    wind_speed += 2
                
                # Humidity (%) - higher in winter and coastal
                base_humidity = 75 if city['name'] in ['Gothenburg', 'Malmö'] else 65
                humidity = np.clip(base_humidity + np.random.normal(0, 10), 30, 100)
                
                # Precipitation (mm) - more likely in autumn/winter
                precip_chance = 0.3 if month in [9, 10, 11, 12, 1, 2] else 0.15
                precipitation = np.random.exponential(2) if np.random.random() < precip_chance else 0
                
                record = {
                    'id': str(uuid.uuid4()),
                    'station_name': f'{city["name"]} Weather Station',
                    'location': city['name'],
                    'latitude': city['lat'],
                    'longitude': city['lon'],
                    'timestamp': timestamp,
                    'temperature': round(temperature, 1),
                    'wind_speed': round(wind_speed, 1),
                    'humidity': round(humidity, 1),
                    'precipitation': round(precipitation, 2),
                }
                
                records.append(record)
    
    df = pd.DataFrame(records)
    df = df.sort_values('timestamp')
    
    print(f"✅ Generated {len(df):,} weather records")
    print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"   Cities: {df['location'].nunique()}")
    
    return df

def generate_energy_data(days=90):
    """
    Generate realistic Swedish energy production and consumption data
    Based on actual Swedish energy mix
    """
    
    records = []
    start_date = datetime.now() - timedelta(days=days)
    
    # Swedish energy sources with typical production ranges (MWh)
    energy_sources = {
        'wind': {'min': 500, 'max': 3000, 'seasonal_boost_winter': True},
        'hydro': {'min': 2000, 'max': 5000, 'seasonal_boost_summer': True},
        'nuclear': {'min': 4000, 'max': 6000, 'seasonal_boost_winter': False},
        'solar': {'min': 0, 'max': 200, 'seasonal_boost_summer': True},
        'thermal': {'min': 200, 'max': 800, 'seasonal_boost_winter': True},
    }
    
    for day in range(days):
        current_date = start_date + timedelta(days=day)
        
        # Generate hourly data
        for hour in range(24):
            timestamp = current_date.replace(hour=hour, minute=0, second=0)
            month = timestamp.month
            
            # Generate production for each source
            for source_type, params in energy_sources.items():
                base_production = (params['min'] + params['max']) / 2
                variation = (params['max'] - params['min']) / 4
                
                # Seasonal adjustments
                if params.get('seasonal_boost_winter') and month in [12, 1, 2]:
                    base_production *= 1.2
                elif params.get('seasonal_boost_summer') and month in [6, 7, 8]:
                    base_production *= 1.3
                
                # Solar is zero at night
                if source_type == 'solar':
                    if 6 <= hour <= 18:
                        # Peak at noon
                        hour_factor = 1 - abs(hour - 12) / 6
                        production = base_production * hour_factor + np.random.normal(0, 20)
                    else:
                        production = 0
                else:
                    production = base_production + np.random.normal(0, variation)
                
                production = max(0, production)
                
                record = {
                    'id': str(uuid.uuid4()),
                    'timestamp': timestamp,
                    'source_type': source_type,
                    'production_mwh': round(production, 2),
                    'consumption_mwh': None,
                    'region': 'Sweden',
                }
                
                records.append(record)
            
            # Total consumption (usually 1.05x production to show import needs)
            total_production = sum(r['production_mwh'] for r in records if r['timestamp'] == timestamp)
            
            # Consumption varies by time of day
            if 6 <= hour <= 9 or 17 <= hour <= 22:  # Peak hours
                consumption_multiplier = 1.15
            elif 0 <= hour <= 5:  # Night
                consumption_multiplier = 0.85
            else:
                consumption_multiplier = 1.0
            
            consumption = total_production * consumption_multiplier
            
            consumption_record = {
                'id': str(uuid.uuid4()),
                'timestamp': timestamp,
                'source_type': 'total_consumption',
                'production_mwh': None,
                'consumption_mwh': round(consumption, 2),
                'region': 'Sweden',
            }
            
            records.append(consumption_record)
    
    df = pd.DataFrame(records)
    df = df.sort_values('timestamp')
    
    print(f"✅ Generated {len(df):,} energy records")
    print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"   Energy sources: {df['source_type'].nunique()}")
    
    return df

if __name__ == '__main__':
    print("🔄 Generating test data for Swedish Weather & Energy platform...\n")
    
    # Generate data for last 90 days
    weather_df = generate_weather_data(days=90)
    energy_df = generate_energy_data(days=90)
    
    # Save to CSV files
    weather_df.to_csv('weather_data.csv', index=False)
    energy_df.to_csv('energy_data.csv', index=False)
    
    print("\n📁 Files created:")
    print(f"   - weather_data.csv ({len(weather_df):,} rows)")
    print(f"   - energy_data.csv ({len(energy_df):,} rows)")
    
    # Show sample data
    print("\n📊 Sample Weather Data:")
    print(weather_df.head(3))
    
    print("\n📊 Sample Energy Data:")
    print(energy_df.head(3))
    
    print("\n✅ Test data generation complete!")