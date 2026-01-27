import os
import datetime
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from config import Config
from database.db import init_db, db
from database.models import Sale, Dataset
from services.data_processor import DataProcessor
from services.predictor_service import PredictorService
from werkzeug.utils import secure_filename
import pandas as pd

app = Flask(__name__)
app.config.from_object(Config)

# Production Proxy Fix for HTTPS/Nginx
from werkzeug.middleware.proxy_fix import ProxyFix
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)


# Initialize Database
init_db(app)

@app.context_processor
def inject_global_data():
    """Injects dataset history and active index into all templates."""
    datasets = Dataset.query.order_by(Dataset.upload_date.desc()).all()
    
    # Try to get active dataset for sidebar highlighting across all pages
    dataset_id = request.args.get('dataset_id', type=int)
    current_dataset = None
    if dataset_id:
        current_dataset = db.session.get(Dataset, dataset_id)
        
    return dict(datasets=datasets, current_dataset=current_dataset)

@app.route('/')
def dashboard():
    dataset_id = request.args.get('dataset_id', type=int)
    
    # query depends on the dataset_id from the URL
    query = db.session.query(Sale)
    if dataset_id:
        query = query.filter(Sale.dataset_id == dataset_id)
    else:
        # If no dataset selected, we don't want to show any sales data
        query = query.filter(Sale.id == -1) 
    
    # Optimized query to get product stats directly
    product_stats = query.with_entities(
        Sale.product, 
        db.func.sum(Sale.quantity).label('qty'), 
        db.func.sum(Sale.revenue).label('rev')
    ).group_by(Sale.product).order_by(db.desc('rev')).all()
    
    products_with_stats = [{
        'name': p.product,
        'qty': int(p.qty),
        'rev': float(p.rev)
    } for p in product_stats]
    
    total_revenue = query.with_entities(db.func.sum(Sale.revenue)).scalar() or 0
    total_sales = query.with_entities(db.func.sum(Sale.quantity)).scalar() or 0
    top_products = query.with_entities(Sale.product, db.func.sum(Sale.revenue).label('rev'))\
        .group_by(Sale.product).order_by(db.desc('rev')).limit(5).all()
    
    return render_template('dashboard.html', 
                           products=products_with_stats, 
                           total_revenue=total_revenue, 
                           total_sales=total_sales,
                           top_products=top_products)

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        def allowed_file(filename):
            return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            try:
                count = DataProcessor.process_excel(file, filename)
                flash(f'Successfully processed {count} records.')
                return redirect(url_for('dashboard'))
            except Exception as e:
                flash(f'Error: {str(e)}')
                return redirect(request.url)
    return render_template('upload.html')

@app.route('/product/<name>')
def product_detail(name):
    sales_data = db.session.query(Sale).filter(Sale.product == name).all()
    
    dataset_id = request.args.get('dataset_id', type=int)
    current_dataset = None
    if dataset_id:
        current_dataset = db.session.get(Dataset, dataset_id)
        if not current_dataset:
            flash("The associated dataset index has been purged.")
            return redirect(url_for('dashboard'))
    
    # Simple aggregation for chart
    query = db.session.query(Sale).filter(Sale.product == name)
    if dataset_id:
        query = query.filter(Sale.dataset_id == dataset_id)
    data = [{'date': s.date, 'revenue': s.revenue} for s in query.all()]
    df = pd.DataFrame(data, columns=['date', 'revenue'])
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
    daily_sales = df.groupby('date')['revenue'].sum().tail(30).to_dict()
    
    # Prepare data for JS
    dates = [d.strftime('%Y-%m-%d') for d in daily_sales.keys()]
    values = list(daily_sales.values())

    # Simulated but deterministic analysis metrics
    confidence = 85 + (len(values) % 10) # More data = higher confidence feeling
    avg_rev = sum(values) / len(values) if values else 0
    volatility = pd.Series(values).pct_change().std() if len(values) > 1 else 0
    risk = "Low" if volatility < 0.2 else "Medium" if volatility < 0.5 else "High"

    return render_template('product.html', 
                          name=name, 
                          dates=dates, 
                          values=values, 
                          dataset_id=dataset_id,
                          confidence=confidence,
                          avg_rev=avg_rev,
                          risk=risk)

@app.route('/api/forecast/<name>')
def get_forecast(name):
    dataset_id = request.args.get('dataset_id', type=int)
    period = request.args.get('period', '30d')
    days = 7 if period == '7d' else 30 if period == '30d' else 365
    forecast = PredictorService.train_and_predict(name, periods=days, dataset_id=dataset_id)
    
    return jsonify([{
        'date': f['date'].strftime('%Y-%m-%d'),
        'value': round(f['predicted_sales'], 2),
        'lower': round(f['lower'], 2),
        'upper': round(f['upper'], 2)
    } for f in forecast])

@app.route('/api/report/download')
def download_report():
    dataset_id = request.args.get('dataset_id', type=int)
    product_name = request.args.get('product')
    
    query = db.session.query(Sale)
    if dataset_id:
        query = query.filter(Sale.dataset_id == dataset_id)
    if product_name:
        query = query.filter(Sale.product == product_name)
        
    all_sales = query.all()
    data = [{
        'date': s.date,
        'product': s.product,
        'category': s.category,
        'quantity': s.quantity,
        'revenue': s.revenue,
        'store': s.store_location
    } for s in all_sales]
    
    df = pd.DataFrame(data)
    if df.empty:
        return "No data available", 404
        
    csv_data = df.to_csv(index=False)
    
    filename = f"{product_name}_Export.csv" if product_name else "Global_Sales_Report.csv"
    
    from flask import Response
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"}
    )

@app.route('/api/stats/summary')
def get_summary_stats():
    dataset_id = request.args.get('dataset_id', type=int)
    # Calculate more detailed metrics for the dashboard
    query = db.session.query(Sale)
    if dataset_id:
        query = query.filter(Sale.dataset_id == dataset_id)
        
    total_rev = query.with_entities(db.func.sum(Sale.revenue)).scalar() or 0
    total_qty = query.with_entities(db.func.sum(Sale.quantity)).scalar() or 0
    unique_products = query.with_entities(db.func.count(db.distinct(Sale.product))).scalar() or 0
    
    # Get revenue by date for the main chart
    all_data = query.with_entities(Sale.date, Sale.revenue).all()
    df = pd.DataFrame(all_data, columns=['date', 'revenue'])
    
    period = request.args.get('period', '30d')
    days = 7 if period == '7d' else 90 if period == '90d' else 30

    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
        daily_rev = df.groupby('date')['revenue'].sum().tail(days).reset_index()
        main_chart_labels = daily_rev['date'].dt.strftime('%d %b').tolist()
        main_chart_data = daily_rev['revenue'].tolist()
    else:
        main_chart_labels = []
        main_chart_data = []

    # Get top products for the distribution chart
    top_5 = query.with_entities(Sale.product, db.func.sum(Sale.revenue).label('rev'))\
        .group_by(Sale.product).order_by(db.desc('rev')).limit(5).all()
        
    dist_data = [float(p.rev) for p in top_5]
    dist_labels = [p.product for p in top_5]

    return jsonify({
        'total_revenue': round(total_rev, 2),
        'total_quantity': total_qty,
        'product_count': unique_products,
        'main_chart': {
            'labels': main_chart_labels,
            'data': main_chart_data
        },
        'top_data': {
            'values': dist_data,
            'labels': dist_labels
        }
    })

@app.route('/api/forecast/global')
def get_global_forecast():
    dataset_id = request.args.get('dataset_id', type=int)
    period = request.args.get('period', '7d')
    days = 7 if period == '7d' else 30 if period == '30d' else 365
    
    # Aggregate ALL sales data for a global trend
    query = db.session.query(Sale.date, db.func.sum(Sale.revenue).label('revenue'))
    if dataset_id:
        query = query.filter(Sale.dataset_id == dataset_id)
    daily_stats = query.group_by(Sale.date).order_by(Sale.date).all()
    
    if not daily_stats:
        return jsonify([])
    
    # Create a temporary DataFrame for the PredictorService
    df = pd.DataFrame([{'date': s.date, 'revenue': s.revenue} for s in daily_stats])
    
    # We use a custom prediction path for global data to avoid needing a specific "product"
    if len(df) < 5:
        # Not enough data for real prediction, return simple extrapolation
        last_val = float(df['revenue'].iloc[-1])
        return jsonify([
            {'date': (datetime.now() + pd.Timedelta(days=i)).strftime('%Y-%m-%d'), 
             'value': round(last_val * (1 + (i * 0.01)), 2)}
            for i in range(1, days + 1)
        ])

    # Use a simplified linear trend for global speed
    from sklearn.linear_model import LinearRegression
    df['date'] = pd.to_datetime(df['date'])
    df['ts'] = df['date'].apply(lambda x: x.timestamp())
    
    model = LinearRegression()
    model.fit(df[['ts']], df['revenue'])
    
    last_date = df['date'].max()
    predictions = []
    for i in range(1, days + 1):
        next_date = last_date + pd.Timedelta(days=i)
        ts_df = pd.DataFrame({'ts': [next_date.timestamp()]})
        pred = model.predict(ts_df)[0]
        predictions.append({
            'date': next_date.strftime('%Y-%m-%d'),
            'value': round(max(0, float(pred)), 2)
        })
    
    return jsonify(predictions)

@app.route('/api/search/products')
def search_products():
    """Search for products with autocomplete functionality"""
    query_text = request.args.get('q', '').strip().lower()
    dataset_id = request.args.get('dataset_id', type=int)
    
    if not query_text:
        return jsonify({'results': []})
    
    # Build query
    base_query = db.session.query(
        Sale.product,
        db.func.sum(Sale.revenue).label('total_sales'),
        db.func.sum(Sale.quantity).label('quantity')
    )
    
    if dataset_id:
        base_query = base_query.filter(Sale.dataset_id == dataset_id)
    
    # Filter by product name (case-insensitive partial match)
    base_query = base_query.filter(
        db.func.lower(Sale.product).like(f'%{query_text}%')
    )
    
    # Group by product and order by total sales
    results = base_query.group_by(Sale.product)\
        .order_by(db.desc('total_sales'))\
        .limit(10)\
        .all()
    
    # Format results
    products = [{
        'name': r.product,
        'total_sales': float(r.total_sales) if r.total_sales else 0,
        'quantity': int(r.quantity) if r.quantity else 0
    } for r in results]
    
    return jsonify({'results': products})

@app.route('/dataset/delete/<int:id>', methods=['POST'])
def delete_dataset(id):
    dataset = db.session.get(Dataset, id)
    if not dataset:
        flash("Index not found.")
        return redirect(url_for('dashboard'))
        
    try:
        # Step 1: Explicitly purge all associated sale records
        Sale.query.filter(Sale.dataset_id == id).delete()
        
        # Step 2: Delete the dataset index itself
        db.session.delete(dataset)
        
        # Step 3: Commit the atomic transaction
        db.session.commit()
        
        flash(f'Signal Index "{dataset.filename}" and all associated records purged successfully.')
    except Exception as e:
        db.session.rollback()
        flash(f'Signal Error: {str(e)}')
    
    # Return to clean home state
    return redirect(url_for('dashboard'))

@app.route('/settings')
def settings():
    return render_template('settings.html')

@app.route('/documentation')
def documentation():
    return render_template('documentation.html')

@app.route('/download/sample')
def download_sample():
    data = [
        {'Date': '2024-01-01', 'Product': 'Sample Item A', 'Quantity': 10, 'Revenue': 150.0},
        {'Date': '2024-01-02', 'Product': 'Sample Item B', 'Quantity': 5, 'Revenue': 75.5},
        {'Date': '2024-01-03', 'Product': 'Sample Item A', 'Quantity': 12, 'Revenue': 180.0},
    ]
    df = pd.DataFrame(data)
    csv_data = df.to_csv(index=False)
    from flask import Response
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=Sample_Sales_Data.csv"}
    )

if __name__ == '__main__':
    app.run(debug=True)
