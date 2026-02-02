import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import snowflake.connector
from datetime import datetime, timedelta
import numpy as np

# Page configuration
st.set_page_config(
    page_title="Swedish Weather & Energy Analytics",
    page_icon="🇸🇪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced Custom CSS
st.markdown("""
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #334155 100%);
    }
    
    /* Content container */
    .main .block-container {
        background: rgba(255, 255, 255, 0.98);
        border-radius: 24px;
        padding: 2.5rem;
        box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        margin: 1rem;
        backdrop-filter: blur(10px);
    }
    
    /* Metrics cards */
    [data-testid="stMetricValue"] {
        font-size: 2.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .stMetric {
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        padding: 1.5rem;
        border-radius: 16px;
        border: 2px solid transparent;
        background-clip: padding-box;
        box-shadow: 0 8px 24px rgba(59, 130, 246, 0.15);
        transition: all 0.3s ease;
    }
    
    .stMetric:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 32px rgba(59, 130, 246, 0.25);
    }
    
    /* Headers */
    h1 {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 50%, #8b5cf6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3.5rem !important;
        font-weight: 900 !important;
        text-align: center;
        margin-bottom: 0.5rem !important;
        letter-spacing: -1px;
    }
    
    h2 {
        color: #1e3a8a;
        font-size: 2rem !important;
        font-weight: 700 !important;
        margin-top: 2rem !important;
        padding: 1rem;
        background: linear-gradient(90deg, #eff6ff 0%, transparent 100%);
        border-left: 6px solid #3b82f6;
        border-radius: 8px;
    }
    
    h3 {
        color: #1e40af;
        font-size: 1.5rem !important;
        font-weight: 600 !important;
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e3a8a 0%, #3b82f6 100%);
        padding: 2rem 1rem;
    }
    
    [data-testid="stSidebar"] * {
        color: white !important;
    }
    
    [data-testid="stSidebar"] .stSelectbox, 
    [data-testid="stSidebar"] .stSlider {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 8px;
        padding: 0.5rem;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
        background: #f8fafc;
        padding: 8px;
        border-radius: 12px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: white;
        border-radius: 10px;
        padding: 12px 24px;
        font-weight: 600;
        border: 2px solid #e2e8f0;
        transition: all 0.3s ease;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        border-color: #3b82f6;
        transform: translateY(-2px);
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white !important;
        border-color: #3b82f6;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
    }
    
    /* Info boxes */
    .stAlert {
        border-radius: 12px;
        border: none;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(59, 130, 246, 0.4);
    }
    
    /* Dataframe */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    </style>
""", unsafe_allow_html=True)

# Initialize connection
@st.cache_resource
def init_connection():
    """Initialize Snowflake connection"""
    try:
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
            client_session_keep_alive=True
        )
        return conn
    except Exception as e:
        st.error(f"Failed to connect to Snowflake: {e}")
        raise

def run_query(query):
    """Execute a query and return results as DataFrame"""
    conn = init_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        df = pd.DataFrame(results, columns=columns)
        return df
    finally:
        cursor.close()

@st.cache_data(ttl=3600)
def load_data():
    """Load main dataset"""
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
        WHERE date IS NOT NULL
          AND date >= DATEADD('day', -365, CURRENT_DATE())
        ORDER BY date DESC, location
    """
    
    df = run_query(query)
    
    # Ensure DATE column is datetime and handle NULLs
    df['DATE'] = pd.to_datetime(df['DATE'], errors='coerce')
    
    # Drop rows where DATE is still NULL after conversion
    df = df.dropna(subset=['DATE'])
    
    # Fill other NULL values with 0
    numeric_cols = ['AVG_TEMPERATURE', 'AVG_WIND_SPEED', 'WIND_PRODUCTION_MWH', 'TOTAL_PRODUCTION_MWH']
    df[numeric_cols] = df[numeric_cols].fillna(0)
    
    return df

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
            SUM(total_production_mwh) as total_energy_produced,
            MAX(date) as latest_date,
            MIN(date) as earliest_date
        FROM {database}.{schema}.FACT_DAILY_WEATHER_ENERGY
        WHERE date IS NOT NULL  -- Add this line
    """
    
    df = run_query(query)
    
    # Ensure dates are datetime objects
    if 'LATEST_DATE' in df.columns:
        df['LATEST_DATE'] = pd.to_datetime(df['LATEST_DATE'])
    if 'EARLIEST_DATE' in df.columns:
        df['EARLIEST_DATE'] = pd.to_datetime(df['EARLIEST_DATE'])
    
    return df.iloc[0]

# Animated header
st.markdown("""
    <div style='text-align: center; padding: 2rem 0;'>
        <h1>🇸🇪 Swedish Weather & Energy Analytics</h1>
        <p style='font-size: 1.3rem; color: #64748b; font-weight: 500;'>
            Real-time insights into renewable energy and climate patterns
        </p>
    </div>
""", unsafe_allow_html=True)

st.markdown("---")

# Load data
try:
    with st.spinner("🔄 Loading data from Snowflake..."):
        df = load_data()
        stats = load_summary_stats()
    
    # Sidebar
    with st.sidebar:
        st.markdown("### 🎛️ Controls")
        st.markdown("---")
        
        # Date range filter
    try:
        # Ensure dates are datetime objects
        df['DATE'] = pd.to_datetime(df['DATE'])
        
        # Get min and max dates
        min_date = df['DATE'].min()
        max_date = df['DATE'].max()
        
        # Convert to date objects for slider
        min_date_obj = min_date.date() if pd.notna(min_date) else datetime.now().date() - timedelta(days=365)
        max_date_obj = max_date.date() if pd.notna(max_date) else datetime.now().date()
        
        date_range = st.slider(
            "📅 Date Range",
            min_value=min_date_obj,
            max_value=max_date_obj,
            value=(
                max_date_obj - timedelta(days=90),
                max_date_obj
            ),
            format="YYYY-MM-DD"
        )
    except Exception as e:
        st.error(f"Error with date filter: {e}")
        # Fallback to default dates
        date_range = (
            (datetime.now() - timedelta(days=90)).date(),
            datetime.now().date()
        )
        
        # City filter
        cities = ['All Cities'] + sorted(df['LOCATION'].unique().tolist())
        selected_city = st.selectbox("🏙️ Location", cities)
        
        st.markdown("---")
        st.markdown("### 📊 Data Overview")
        st.metric("Total Days", f"{int(stats['TOTAL_DAYS']):,}")
        st.metric("Cities", int(stats['TOTAL_CITIES']))
        st.metric("Latest Update", stats['LATEST_DATE'].strftime('%Y-%m-%d'))
        
        st.markdown("---")
        st.markdown("""
            <div style='text-align: center; font-size: 0.9rem;'>
                <p><strong>Data Sources</strong></p>
                <p>🌤️ SMHI</p>
                <p>⚡ Svenska Kraftnät</p>
            </div>
        """, unsafe_allow_html=True)
    
    # Filter data
    # Filter data
    if not df.empty:
        try:
            # Ensure DATE is datetime
            df['DATE'] = pd.to_datetime(df['DATE'])
            
            # Create mask
            mask = (df['DATE'].dt.date >= date_range[0]) & (df['DATE'].dt.date <= date_range[1])
            
            if selected_city != 'All Cities':
                mask = mask & (df['LOCATION'] == selected_city)
            
            filtered_df = df[mask].copy()
            
        except Exception as e:
            st.error(f"Filtering error: {e}")
            filtered_df = df.copy()
    else:
        filtered_df = pd.DataFrame()

    if len(filtered_df) == 0:
        st.warning("⚠️ No data available for selected filters. Try adjusting the date range.")
    else:
        # KPI Section
        st.markdown("## 📈 Key Performance Indicators")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            avg_temp = filtered_df['AVG_TEMPERATURE'].mean()
            temp_change = filtered_df.groupby('DATE')['AVG_TEMPERATURE'].mean().pct_change().iloc[-1] * 100
            st.metric(
                "🌡️ Avg Temperature",
                f"{avg_temp:.1f}°C",
                delta=f"{temp_change:+.1f}%" if not pd.isna(temp_change) else None
            )
        
        with col2:
            avg_wind = filtered_df['AVG_WIND_SPEED'].mean()
            wind_change = filtered_df.groupby('DATE')['AVG_WIND_SPEED'].mean().pct_change().iloc[-1] * 100
            st.metric(
                "💨 Avg Wind Speed",
                f"{avg_wind:.1f} m/s",
                delta=f"{wind_change:+.1f}%" if not pd.isna(wind_change) else None
            )
        
        with col3:
            total_wind = filtered_df['WIND_PRODUCTION_MWH'].sum()
            st.metric(
                "🌬️ Wind Energy",
                f"{total_wind:,.0f} MWh"
            )
        
        with col4:
            total_energy = filtered_df['TOTAL_PRODUCTION_MWH'].sum()
            st.metric(
                "⚡ Total Energy",
                f"{total_energy:,.0f} MWh"
            )
        
        with col5:
            wind_percent = (total_wind / total_energy * 100) if total_energy > 0 else 0
            st.metric(
                "🍃 Wind Share",
                f"{wind_percent:.1f}%"
            )
        
        st.markdown("---")
        
        # Tabs for different analyses
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📊 Overview", 
            "🌡️ Temperature Analysis", 
            "💨 Wind Analysis",
            "🔗 Correlations",
            "📋 Data Explorer"
        ])
        
        with tab1:
            st.markdown("## 📊 Energy Production Overview")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Energy production trend
                daily_energy = filtered_df.groupby('DATE')['TOTAL_PRODUCTION_MWH'].sum().reset_index()
                
                fig_energy_trend = go.Figure()
                fig_energy_trend.add_trace(go.Scatter(
                    x=daily_energy['DATE'],
                    y=daily_energy['TOTAL_PRODUCTION_MWH'],
                    fill='tozeroy',
                    fillcolor='rgba(59, 130, 246, 0.2)',
                    line=dict(color='#3b82f6', width=3),
                    name='Total Production'
                ))
                
                fig_energy_trend.update_layout(
                    title='Daily Total Energy Production',
                    xaxis_title='Date',
                    yaxis_title='Production (MWh)',
                    height=400,
                    hovermode='x unified',
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_energy_trend, use_container_width=True)
            
            with col2:
                # Wind production pie chart
                total_wind = filtered_df['WIND_PRODUCTION_MWH'].sum()
                total_other = filtered_df['TOTAL_PRODUCTION_MWH'].sum() - total_wind
                
                fig_pie = go.Figure(data=[go.Pie(
                    labels=['Wind Energy', 'Other Sources'],
                    values=[total_wind, total_other],
                    hole=0.4,
                    marker=dict(colors=['#10b981', '#64748b']),
                    textfont=dict(size=16, color='white'),
                    textposition='inside'
                )])
                
                fig_pie.update_layout(
                    title='Energy Mix Distribution',
                    height=400,
                    showlegend=True,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            # Monthly comparison
            if len(filtered_df) > 30:
                st.markdown("### 📅 Monthly Energy Trends")
                
                filtered_df['MONTH'] = pd.to_datetime(filtered_df['DATE']).dt.to_period('M').astype(str)
                monthly = filtered_df.groupby('MONTH').agg({
                    'TOTAL_PRODUCTION_MWH': 'sum',
                    'WIND_PRODUCTION_MWH': 'sum',
                    'AVG_TEMPERATURE': 'mean'
                }).reset_index()
                
                fig_monthly = make_subplots(
                    rows=2, cols=1,
                    subplot_titles=('Monthly Energy Production', 'Average Monthly Temperature'),
                    vertical_spacing=0.15
                )
                
                fig_monthly.add_trace(
                    go.Bar(x=monthly['MONTH'], y=monthly['TOTAL_PRODUCTION_MWH'], 
                           name='Total', marker_color='#3b82f6'),
                    row=1, col=1
                )
                
                fig_monthly.add_trace(
                    go.Bar(x=monthly['MONTH'], y=monthly['WIND_PRODUCTION_MWH'], 
                           name='Wind', marker_color='#10b981'),
                    row=1, col=1
                )
                
                fig_monthly.add_trace(
                    go.Scatter(x=monthly['MONTH'], y=monthly['AVG_TEMPERATURE'],
                              mode='lines+markers', name='Temperature',
                              line=dict(color='#ef4444', width=3)),
                    row=2, col=1
                )
                
                fig_monthly.update_xaxes(title_text="Month", row=2, col=1)
                fig_monthly.update_yaxes(title_text="Energy (MWh)", row=1, col=1)
                fig_monthly.update_yaxes(title_text="Temperature (°C)", row=2, col=1)
                
                fig_monthly.update_layout(
                    height=600,
                    showlegend=True,
                    hovermode='x unified',
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig_monthly, use_container_width=True)
        
        with tab2:
            st.markdown("## 🌡️ Temperature Analysis")
            
            # Temperature trends by city
            if selected_city == 'All Cities':
                fig_temp = px.line(
                    filtered_df,
                    x='DATE',
                    y='AVG_TEMPERATURE',
                    color='LOCATION',
                    title='Temperature Trends by City',
                    labels={'AVG_TEMPERATURE': 'Temperature (°C)', 'DATE': 'Date'},
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
            else:
                fig_temp = px.line(
                    filtered_df,
                    x='DATE',
                    y='AVG_TEMPERATURE',
                    title=f'Temperature Trend - {selected_city}',
                    labels={'AVG_TEMPERATURE': 'Temperature (°C)', 'DATE': 'Date'}
                )
                fig_temp.update_traces(line_color='#ef4444', line_width=3)
            
            fig_temp.update_layout(
                height=500,
                hovermode='x unified',
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_temp, use_container_width=True)
            
            # Temperature distribution
            col1, col2 = st.columns(2)
            
            with col1:
                fig_hist = px.histogram(
                    filtered_df,
                    x='AVG_TEMPERATURE',
                    nbins=30,
                    title='Temperature Distribution',
                    labels={'AVG_TEMPERATURE': 'Temperature (°C)'},
                    color_discrete_sequence=['#3b82f6']
                )
                fig_hist.update_layout(
                    height=400,
                    showlegend=False,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_hist, use_container_width=True)
            
            with col2:
                # Temperature statistics
                temp_stats = filtered_df['AVG_TEMPERATURE'].describe()
                
                st.markdown("### 📊 Temperature Statistics")
                st.dataframe(
                    pd.DataFrame({
                        'Metric': ['Mean', 'Median', 'Std Dev', 'Min', 'Max'],
                        'Value (°C)': [
                            f"{temp_stats['mean']:.1f}",
                            f"{filtered_df['AVG_TEMPERATURE'].median():.1f}",
                            f"{temp_stats['std']:.1f}",
                            f"{temp_stats['min']:.1f}",
                            f"{temp_stats['max']:.1f}"
                        ]
                    }),
                    hide_index=True,
                    use_container_width=True
                )
        
        with tab3:
            st.markdown("## 💨 Wind Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Wind speed trend
                daily_wind = filtered_df.groupby('DATE')['AVG_WIND_SPEED'].mean().reset_index()
                
                fig_wind = px.area(
                    daily_wind,
                    x='DATE',
                    y='AVG_WIND_SPEED',
                    title='Average Wind Speed Over Time',
                    labels={'AVG_WIND_SPEED': 'Wind Speed (m/s)', 'DATE': 'Date'}
                )
                fig_wind.update_traces(
                    fillcolor='rgba(16, 185, 129, 0.3)',
                    line_color='#10b981',
                    line_width=3
                )
                fig_wind.update_layout(
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_wind, use_container_width=True)
            
            with col2:
                # Wind production
                daily_wind_prod = filtered_df.groupby('DATE')['WIND_PRODUCTION_MWH'].sum().reset_index()
                
                fig_wind_prod = px.bar(
                    daily_wind_prod,
                    x='DATE',
                    y='WIND_PRODUCTION_MWH',
                    title='Daily Wind Energy Production',
                    labels={'WIND_PRODUCTION_MWH': 'Production (MWh)', 'DATE': 'Date'}
                )
                fig_wind_prod.update_traces(marker_color='#3b82f6')
                fig_wind_prod.update_layout(
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_wind_prod, use_container_width=True)
            
            # Wind efficiency analysis
            st.markdown("### ⚙️ Wind Energy Efficiency")
            
            # Calculate efficiency (production per wind speed unit)
            daily_combined = filtered_df.groupby('DATE').agg({
                'AVG_WIND_SPEED': 'mean',
                'WIND_PRODUCTION_MWH': 'sum'
            }).reset_index()
            
            daily_combined['EFFICIENCY'] = daily_combined['WIND_PRODUCTION_MWH'] / daily_combined['AVG_WIND_SPEED']
            
            fig_efficiency = px.line(
                daily_combined,
                x='DATE',
                y='EFFICIENCY',
                title='Wind Energy Conversion Efficiency (MWh per m/s)',
                labels={'EFFICIENCY': 'Efficiency (MWh / m/s)', 'DATE': 'Date'}
            )
            fig_efficiency.update_traces(line_color='#8b5cf6', line_width=3)
            fig_efficiency.update_layout(
                height=400,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_efficiency, use_container_width=True)
        
        with tab4:
            st.markdown("## 🔗 Correlation Analysis")
            
            # Wind Speed vs Production scatter
            daily_agg = filtered_df.groupby('DATE').agg({
                'AVG_WIND_SPEED': 'mean',
                'WIND_PRODUCTION_MWH': 'sum',
                'AVG_TEMPERATURE': 'mean',
                'TOTAL_PRODUCTION_MWH': 'sum'
            }).reset_index()
            
            correlation = daily_agg['AVG_WIND_SPEED'].corr(daily_agg['WIND_PRODUCTION_MWH'])
            
            col1, col2 = st.columns([3, 1])
            
            with col1:
                fig_scatter = px.scatter(
                    daily_agg,
                    x='AVG_WIND_SPEED',
                    y='WIND_PRODUCTION_MWH',
                    trendline='ols',
                    title='Wind Speed vs Wind Production',
                    labels={
                        'AVG_WIND_SPEED': 'Avg Wind Speed (m/s)',
                        'WIND_PRODUCTION_MWH': 'Wind Production (MWh)'
                    }
                )
                fig_scatter.update_traces(
                    marker=dict(size=12, color='#3b82f6', opacity=0.6, 
                               line=dict(color='white', width=2))
                )
                fig_scatter.update_layout(
                    height=500,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
            
            with col2:
                st.markdown("### 📊 Correlation Score")
                
                # Correlation gauge
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=correlation,
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "Pearson r"},
                    gauge={
                        'axis': {'range': [-1, 1]},
                        'bar': {'color': "#3b82f6"},
                        'steps': [
                            {'range': [-1, 0], 'color': "#fee2e2"},
                            {'range': [0, 0.5], 'color': "#fef3c7"},
                            {'range': [0.5, 1], 'color': "#d1fae5"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 0.7
                        }
                    }
                ))
                
                fig_gauge.update_layout(
                    height=300,
                    margin=dict(l=20, r=20, t=50, b=20)
                )
                st.plotly_chart(fig_gauge, use_container_width=True)
                
                # Interpretation
                if correlation > 0.7:
                    st.success("🟢 **Strong Positive**\n\nWind speed strongly predicts production")
                elif correlation > 0.4:
                    st.info("🟡 **Moderate Positive**\n\nReasonable correlation exists")
                else:
                    st.warning("🔴 **Weak Correlation**\n\nOther factors dominate")
            
            # Correlation matrix
            st.markdown("### 📊 Multi-Variable Correlation Matrix")
            
            corr_data = daily_agg[['AVG_WIND_SPEED', 'WIND_PRODUCTION_MWH', 
                                   'AVG_TEMPERATURE', 'TOTAL_PRODUCTION_MWH']].corr()
            
            fig_heatmap = px.imshow(
                corr_data,
                text_auto='.2f',
                aspect='auto',
                color_continuous_scale='RdBu_r',
                color_continuous_midpoint=0,
                title='Correlation Heatmap'
            )
            fig_heatmap.update_layout(
                height=500,
                xaxis_title='',
                yaxis_title=''
            )
            st.plotly_chart(fig_heatmap, use_container_width=True)
        
        with tab5:
            st.markdown("## 📋 Data Explorer")
            
            # Summary statistics
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 🌡️ Temperature Stats by City")
                temp_by_city = filtered_df.groupby('LOCATION')['AVG_TEMPERATURE'].agg([
                    ('Mean', 'mean'),
                    ('Min', 'min'),
                    ('Max', 'max'),
                    ('Std Dev', 'std')
                ]).round(2)
                st.dataframe(temp_by_city, use_container_width=True)
            
            with col2:
                st.markdown("### 💨 Wind Stats by City")
                wind_by_city = filtered_df.groupby('LOCATION')['AVG_WIND_SPEED'].agg([
                    ('Mean', 'mean'),
                    ('Min', 'min'),
                    ('Max', 'max'),
                    ('Std Dev', 'std')
                ]).round(2)
                st.dataframe(wind_by_city, use_container_width=True)
                # Raw data table
        st.markdown("### 📊 Raw Data Table")
        
        display_df = filtered_df.copy()
        display_df['DATE'] = pd.to_datetime(display_df['DATE']).dt.strftime('%Y-%m-%d')
        display_df = display_df.sort_values('DATE', ascending=False)
        
        # Rename columns for better display
        display_df = display_df.rename(columns={
            'DATE': 'Date',
            'LOCATION': 'City',
            'AVG_TEMPERATURE': 'Avg Temp (°C)',
            'AVG_WIND_SPEED': 'Avg Wind (m/s)',
            'WIND_PRODUCTION_MWH': 'Wind Energy (MWh)',
            'TOTAL_PRODUCTION_MWH': 'Total Energy (MWh)'
        })
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=400
        )
        
        # Download button
        csv = display_df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"swedish_energy_data_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
except Exception as e:
    st.error(f"❌ Error loading data: {str(e)}")
    st.info("Please check your Snowflake connection settings.")
    with st.expander("🔍 Debug Information"):
        st.code(str(e))

st.markdown("---")
st.markdown("""
<div style='text-align: center; padding: 2rem; background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%); border-radius: 16px; margin-top: 2rem;'>
    <h3 style='color: #1e3a8a; margin-bottom: 1rem;'>Swedish Weather & Energy Analytics Platform</h3>
    <p style='color: #64748b; font-size: 1rem; margin-bottom: 0.5rem;'>
        <strong>Data Sources:</strong> SMHI (Swedish Meteorological Institute) • Svenska Kraftnät (Swedish Grid Operator)
    </p>
    <p style='color: #64748b; font-size: 1rem; margin-bottom: 1rem;'>
        <strong>Tech Stack:</strong> Snowflake • dbt • Apache Airflow • Streamlit • Python
    </p>
    <p style='color: #64748b; font-size: 0.9rem;'>
        Built by <strong>Laxmi Sahu</strong> | 
        <a href='https://linkedin.com/in/laxmisahu12' style='color: #3b82f6;'>LinkedIn</a> | 
        <a href='https://github.com/laxmisahu12' style='color: #3b82f6;'>GitHub</a>
    </p>
</div>
""", unsafe_allow_html=True)