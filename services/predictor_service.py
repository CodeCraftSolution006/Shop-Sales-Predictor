import pandas as pd
import numpy as np
from database.models import db, Sale, Forecast
from datetime import datetime, timedelta

try:
    from prophet import Prophet
    HAS_PROPHET = True
except ImportError:
    HAS_PROPHET = False
    from sklearn.linear_model import LinearRegression

class PredictorService:
    @staticmethod
    def train_and_predict(product_name, periods=30, freq='D', dataset_id=None):
        # Get historical data
        query = db.session.query(Sale).filter(Sale.product == product_name)
        if dataset_id:
            query = query.filter(Sale.dataset_id == dataset_id)
        
        data = [{'date': s.date, 'revenue': s.revenue} for s in query.all()]
        df = pd.DataFrame(data, columns=['date', 'revenue'])
        
        if df.empty or len(df) < 5:
            return []

        df['date'] = pd.to_datetime(df['date'])
        # Aggregate by day
        df_daily = df.groupby('date')['revenue'].sum().reset_index()
        df_daily.columns = ['ds', 'y']

        if HAS_PROPHET:
            # OPTIMIZATION: Reduce uncertainty samples for speed, as we prioritze real-time response
            model = Prophet(
                yearly_seasonality=True, 
                weekly_seasonality=True, 
                daily_seasonality=False,
                uncertainty_samples=0 
            )
            model.fit(df_daily)
            
            future = model.make_future_dataframe(periods=periods, freq=freq)
            forecast = model.predict(future)
            
            # Ensure uncertainty columns exist for speed-optimized runs
            if 'yhat_lower' not in forecast.columns:
                forecast['yhat_lower'] = forecast['yhat']
                forecast['yhat_upper'] = forecast['yhat']

            output = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(periods)
            predictions = []
            for _, row in output.iterrows():
                predictions.append({
                    'date': row['ds'],
                    'predicted_sales': row['yhat'],
                    'lower': row['yhat_lower'],
                    'upper': row['yhat_upper']
                })
            return predictions
        else:
            # Fallback to Simple Linear Regression on timestamps
            df_daily['timestamp'] = df_daily['ds'].apply(lambda x: x.timestamp())
            X = df_daily[['timestamp']].values
            y = df_daily['y'].values
            
            model = LinearRegression()
            model.fit(X, y)
            
            last_date = df_daily['ds'].max()
            predictions = []
            for i in range(1, periods + 1):
                next_date = last_date + timedelta(days=i) if freq == 'D' else last_date + timedelta(weeks=i)
                if freq == 'M':
                    next_date = last_date + timedelta(days=30*i)
                
                pred_val = model.predict([[next_date.timestamp()]])[0]
                predictions.append({
                    'date': next_date,
                    'predicted_sales': max(0, pred_val),
                    'lower': max(0, pred_val * 0.9),
                    'upper': pred_val * 1.1
                })
            return predictions

    @staticmethod
    def get_forecasts(product_name, period_type='30d'):
        # In a real app, we might store these in the DB. 
        # For now, let's calculate on the fly or fetch from DB if we implement caching.
        periods = 7 if period_type == '7d' else 30 if period_type == '30d' else 365
        freq = 'D' if period_type in ['7d', '30d'] else 'D' # Prophet works well with daily
        
        return PredictorService.train_and_predict(product_name, periods=periods, freq=freq)
