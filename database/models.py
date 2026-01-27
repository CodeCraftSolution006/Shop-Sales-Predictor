from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Dataset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    record_count = db.Column(db.Integer, default=0)
    sales = db.relationship('Sale', backref='dataset', cascade='all, delete-orphan', lazy=True)

    def __repr__(self):
        return f'<Dataset {self.filename}>'

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey('dataset.id'), nullable=True)
    date = db.Column(db.DateTime, nullable=False)
    product = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100))
    quantity = db.Column(db.Integer, nullable=False)
    revenue = db.Column(db.Float, nullable=False)
    order_id = db.Column(db.String(50))
    store_location = db.Column(db.String(100))

    def __repr__(self):
        return f'<Sale {self.product} - {self.date}>'

class Forecast(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product = db.Column(db.String(100), nullable=False)
    forecast_date = db.Column(db.DateTime, nullable=False)
    predicted_sales = db.Column(db.Float, nullable=False)
    confidence_interval_low = db.Column(db.Float)
    confidence_interval_high = db.Column(db.Float)
    period_type = db.Column(db.String(20)) # 'weekly', 'monthly', 'yearly'

    def __repr__(self):
        return f'<Forecast {self.product} - {self.forecast_date}>'
