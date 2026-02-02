import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import snowflake.connector
from datetime import datetime, timedelta

# Page configuration
st.set_page_config(
    page_title="Swedish Weather & Energy Analytics",
    page_icon="🇸🇪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize Snowflake connection
@st.cache_resource
def init_connection():
    """Initialize Snowflake connection"""
    return snowflake.connector.connect(
        user=st.secrets["snowflake"]["user"],
        password=st.secrets["snowflake"]["password"],
        account=st.secrets["snowflake"]["account"],
        warehouse=st.secrets["snowflake"]["warehouse"],
        database=st.secrets["snowflake"]["database"],
        schema=st.secrets["snowflake"]["schema"],
        role=st.secrets["snowflake"].get("role", "ACCOUNTADMIN"),
        login_timeout=30,
        network_timeout=30,
            client_session_keep_alive=True
    )

def run_query(query):
    """Execute a query and return results as DataFrame"""
    conn = init_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(query)
        
        # Fetch results
        results = cursor.fetchall()
        
        # Get column names
        columns = [desc[0] for desc in cursor.description]
        
        # Create DataFrame
        df = pd.DataFrame(results, columns=columns)
        
        return df
        
    finally:
        cursor.close()
        # Don't close conn - it's cached by @st.cache_resource


@st.cache_data(ttl=3600)
def load_data():
    """Load data from Snowflake"""
    schema = st.secrets["snowflake"]["schema"]
    database = st.secrets["snowflake"]["database"]
    
    query = f"""
        SELECT 
            date,
            location,
            avg_temperature,
            avg_wind_speed,
            wind_production_mwh,
            total_production_mwh
        FROM {database}.{schema}.FACT_DAILY_WEATHER_ENERGY
        WHERE date >= DATEADD('day', -90, CURRENT_DATE())
        ORDER BY date DESC, location
    """
    
    return run_query(query)

@st.cache_data(ttl=3600)
def load_summary_stats():
    """Load summary statistics"""
    schema = st.secrets["snowflake"]["schema"]
    database = st.secrets["snowflake"]["database"]
    
    query = f"""
        SELECT 
            COUNT(DISTINCT date) as total_days,
            COUNT(DISTINCT location) as total_cities,
            AVG(avg_temperature) as overall_avg_temp,
            AVG(wind_production_mwh) as avg_wind_production,
            MAX(date) as latest_date
        FROM {database}.{schema}.FACT_DAILY_WEATHER_ENERGY
    """
    
    df = run_query(query)
    return df.iloc[0]

# Header
st.title("🇸🇪 Swedish Weather & Energy Analytics Platform")
st.markdown("**Real-time insights into how weather affects energy production in Sweden**")
st.markdown("---")

# Load data
try:
    with st.spinner("Loading data from Snowflake..."):
        df = load_data()
        stats = load_summary_stats()
    
    # Sidebar
    st.sidebar.header("📊 Filters")
    
    # Date range filter
    min_date = df['DATE'].min()
    max_date = df['DATE'].max()
    
    date_range = st.sidebar.slider(
        "Select Date Range",
        min_value=min_date.date() if hasattr(min_date, 'date') else min_date,
        max_value=max_date.date() if hasattr(max_date, 'date') else max_date,
        value=(
            (max_date - timedelta(days=30)).date() if hasattr(max_date, 'date') else max_date - timedelta(days=30),
            max_date.date() if hasattr(max_date, 'date') else max_date
        )
    )
    
    # City filter
    cities = ['All'] + sorted(df['LOCATION'].unique().tolist())
    selected_city = st.sidebar.selectbox("Select City", cities)
    
    # Filter data
    mask = (pd.to_datetime(df['DATE']).dt.date >= date_range[0]) & \
           (pd.to_datetime(df['DATE']).dt.date <= date_range[1])
    
    if selected_city != 'All':
        mask = mask & (df['LOCATION'] == selected_city)
    
    filtered_df = df[mask].copy()
    
    # Sidebar info
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📈 Data Summary")
    st.sidebar.metric("Total Days", int(stats['TOTAL_DAYS']))
    st.sidebar.metric("Cities Monitored", int(stats['TOTAL_CITIES']))
    st.sidebar.metric("Latest Data", stats['LATEST_DATE'].strftime('%Y-%m-%d'))
    
    # Main dashboard
    if len(filtered_df) == 0:
        st.warning("No data available for selected filters.")
    else:
        # KPI Row
        st.subheader("📊 Key Metrics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            avg_temp = filtered_df['AVG_TEMPERATURE'].mean()
            st.metric(
                "Average Temperature",
                f"{avg_temp:.1f}°C",
                delta=None
            )
        
        with col2:
            avg_wind_speed = filtered_df['AVG_WIND_SPEED'].mean()
            st.metric(
                "Average Wind Speed",
                f"{avg_wind_speed:.1f} m/s",
                delta=None
            )
        
        with col3:
            total_wind_prod = filtered_df['WIND_PRODUCTION_MWH'].sum()
            st.metric(
                "Total Wind Production",
                f"{total_wind_prod:,.0f} MWh"
            )
        
        with col4:
            total_prod = filtered_df['TOTAL_PRODUCTION_MWH'].sum()
            st.metric(
                "Total Energy Production",
                f"{total_prod:,.0f} MWh"
            )
        
        st.markdown("---")
        
        # Temperature Trends
        st.subheader("🌡️ Temperature Trends")
        
        if selected_city == 'All':
            # Show all cities
            fig_temp = px.line(
                filtered_df,
                x='DATE',
                y='AVG_TEMPERATURE',
                color='LOCATION',
                title='Daily Average Temperature by City',
                labels={'AVG_TEMPERATURE': 'Temperature (°C)', 'DATE': 'Date'},
                color_discrete_sequence=px.colors.qualitative.Set2
            )
        else:
            # Single city
            fig_temp = px.line(
                filtered_df,
                x='DATE',
                y='AVG_TEMPERATURE',
                title=f'Daily Average Temperature - {selected_city}',
                labels={'AVG_TEMPERATURE': 'Temperature (°C)', 'DATE': 'Date'}
            )
            fig_temp.update_traces(line_color='#FF6B6B')
        
        fig_temp.update_layout(
            hovermode='x unified',
            height=400,
            showlegend=True
        )
        st.plotly_chart(fig_temp, use_container_width=True)
        
        # Wind & Energy Analysis
        st.markdown("---")
        st.subheader("⚡ Wind Speed vs Wind Energy Production")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Wind speed over time
            fig_wind = px.area(
                filtered_df.groupby('DATE')['AVG_WIND_SPEED'].mean().reset_index(),
                x='DATE',
                y='AVG_WIND_SPEED',
                title='Average Wind Speed Over Time',
                labels={'AVG_WIND_SPEED': 'Wind Speed (m/s)', 'DATE': 'Date'}
            )
            fig_wind.update_traces(fillcolor='rgba(135, 206, 235, 0.5)', line_color='#4682B4')
            fig_wind.update_layout(height=350)
            st.plotly_chart(fig_wind, use_container_width=True)
        
        with col2:
            # Wind production over time
            fig_wind_prod = px.bar(
                filtered_df.groupby('DATE')['WIND_PRODUCTION_MWH'].sum().reset_index(),
                x='DATE',
                y='WIND_PRODUCTION_MWH',
                title='Wind Energy Production Over Time',
                labels={'WIND_PRODUCTION_MWH': 'Production (MWh)', 'DATE': 'Date'}
            )
            fig_wind_prod.update_traces(marker_color='#90EE90')
            fig_wind_prod.update_layout(height=350)
            st.plotly_chart(fig_wind_prod, use_container_width=True)
        
        # Correlation Analysis
        st.markdown("---")
        st.subheader("🔗 Wind Speed vs Wind Production Correlation")
        
        # Aggregate by date for correlation
        daily_agg = filtered_df.groupby('DATE').agg({
            'AVG_WIND_SPEED': 'mean',
            'WIND_PRODUCTION_MWH': 'sum'
        }).reset_index()
        
        # Calculate correlation
        correlation = daily_agg['AVG_WIND_SPEED'].corr(daily_agg['WIND_PRODUCTION_MWH'])
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            fig_scatter = px.scatter(
                daily_agg,
                x='AVG_WIND_SPEED',
                y='WIND_PRODUCTION_MWH',
                trendline='ols',
                title='Wind Speed vs Wind Production',
                labels={
                    'AVG_WIND_SPEED': 'Average Wind Speed (m/s)',
                    'WIND_PRODUCTION_MWH': 'Wind Production (MWh)'
                }
            )
            fig_scatter.update_traces(marker=dict(size=10, color='#4CAF50', opacity=0.6))
            fig_scatter.update_layout(height=400)
            st.plotly_chart(fig_scatter, use_container_width=True)
        
        with col2:
            st.markdown("### Correlation Metrics")
            st.metric("Pearson Correlation", f"{correlation:.3f}")
            
            if correlation > 0.7:
                interpretation = "🟢 Strong positive correlation"
            elif correlation > 0.4:
                interpretation = "🟡 Moderate positive correlation"
            else:
                interpretation = "🔴 Weak correlation"
            
            st.info(interpretation)
            
            st.markdown("""
            **Interpretation:**
            - Correlation closer to 1.0 indicates strong relationship
            - Positive value means wind speed increases lead to higher production
            """)
        
        # City Comparison (if All cities selected)
        if selected_city == 'All':
            st.markdown("---")
            st.subheader("🏙️ City Comparison")
            
            city_summary = filtered_df.groupby('LOCATION').agg({
                'AVG_TEMPERATURE': 'mean',
                'AVG_WIND_SPEED': 'mean',
                'WIND_PRODUCTION_MWH': 'sum'
            }).reset_index()
            
            city_summary.columns = ['City', 'Avg Temperature (°C)', 'Avg Wind Speed (m/s)', 'Total Wind Production (MWh)']
            
            fig_city = go.Figure()
            
            fig_city.add_trace(go.Bar(
                name='Avg Temperature',
                x=city_summary['City'],
                y=city_summary['Avg Temperature (°C)'],
                yaxis='y',
                marker_color='#FF6B6B'
            ))
            
            fig_city.add_trace(go.Bar(
                name='Avg Wind Speed',
                x=city_summary['City'],
                y=city_summary['Avg Wind Speed (m/s)'],
                yaxis='y2',
                marker_color='#4ECDC4'
            ))
            
            fig_city.update_layout(
                title='Average Temperature and Wind Speed by City',
                xaxis=dict(title='City'),
                yaxis=dict(title='Temperature (°C)', side='left'),
                yaxis2=dict(title='Wind Speed (m/s)', overlaying='y', side='right'),
                barmode='group',
                height=400
            )
            
            st.plotly_chart(fig_city, use_container_width=True)
        
        # Data Table
        st.markdown("---")
        st.subheader("📋 Raw Data")
        
        with st.expander("View Raw Data Table"):
            st.dataframe(
                filtered_df.sort_values('DATE', ascending=False),
                use_container_width=True,
                hide_index=True
            )
            
            # Download button
            csv = filtered_df.to_csv(index=False)
            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name=f"swedish_weather_energy_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )

except Exception as e:
    st.error(f"Error loading data: {str(e)}")
    st.info("Please check your Snowflake connection settings in .streamlit/secrets.toml")
    
    with st.expander("Debug Information"):
        st.code(str(e))

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p><strong>Swedish Weather & Energy Analytics Platform</strong></p>
    <p>Data Sources: SMHI (Swedish Meteorological Institute), Svenska Kraftnät</p>
    <p>Tech Stack: Snowflake, dbt, Apache Airflow, Streamlit, Python</p>
    <p>Built by Laxmi Sahu | <a href='https://linkedin.com/in/laxmisahu12'>LinkedIn</a> | <a href='https://github.com/laxmisahu12'>GitHub</a></p>
</div>
""", unsafe_allow_html=True)