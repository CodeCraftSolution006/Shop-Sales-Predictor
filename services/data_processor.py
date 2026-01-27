import pandas as pd
import os
from database.models import db, Sale
from datetime import datetime

class DataProcessor:
    @staticmethod
    def process_excel(file_storage, filename):
        from database.models import Dataset
        import io
        
        try:
            # Load data based on extension in-memory
            file_content = file_storage.read()
            if filename.lower().endswith('.csv'):
                df = pd.read_csv(io.BytesIO(file_content))
            else:
                df = pd.read_excel(io.BytesIO(file_content))
            
            # OPTIMIZATION: Handle cases where data has a Title row at the top (like 'Sales_Data')
            required_columns = ['Date', 'Product', 'Quantity', 'Revenue']
            
            def find_columns(frame):
                mapping = {}
                for req in required_columns:
                    for actual in frame.columns:
                        if req.lower() == str(actual).strip().lower():
                            mapping[req] = actual
                            break
                return mapping

            col_map = find_columns(df)
            
            # If standard read failed, try re-indexing if a title row is suspected
            if len(col_map) < len(required_columns) and len(df) > 0:
                # Check the first 5 rows for headers
                for i in range(min(5, len(df))):
                    candidate_headers = df.iloc[i].astype(str).str.strip().str.lower().tolist()
                    if all(req.lower() in candidate_headers for req in required_columns):
                        # Found headers at row i. Re-read with this row as header.
                        df.columns = df.iloc[i]
                        df = df.iloc[i+1:].reset_index(drop=True)
                        col_map = find_columns(df)
                        break

            if len(col_map) < len(required_columns):
                raise ValueError(f"Incomplete Signal Index. Missing: {set(required_columns) - set(col_map.keys())}. Please ensure your file contains Date, Product, Quantity, and Revenue.")

            # Map Extended Signals (Optional)
            extended_cols = {
                'category': ['Category', 'Type', 'Class'],
                'order_id': ['Order_ID', 'Order ID', 'ID', 'Reference'],
                'store_location': ['Store_Location', 'Location', 'Region', 'Store']
            }
            ext_map = {}
            for key, choices in extended_cols.items():
                for choice in choices:
                    for actual in df.columns:
                        if choice.lower() == str(actual).strip().lower():
                            ext_map[key] = actual
                            break
                    if key in ext_map: break

            # Data Cleaning & Normalization
            df[col_map['Date']] = pd.to_datetime(df[col_map['Date']], errors='coerce')
            df = df.dropna(subset=[col_map['Date'], col_map['Product'], col_map['Quantity'], col_map['Revenue']])
            
            # Create Dataset Entry
            dataset = Dataset(filename=filename, record_count=len(df))
            db.session.add(dataset)
            db.session.flush()

            sales_to_add = []
            for _, row in df.iterrows():
                sale = Sale(
                    dataset_id=dataset.id,
                    date=row[col_map['Date']],
                    product=str(row[col_map['Product']]),
                    quantity=int(row[col_map['Quantity']]),
                    revenue=float(row[col_map['Revenue']]),
                    category=str(row[ext_map['category']]) if 'category' in ext_map else None,
                    order_id=str(row[ext_map['order_id']]) if 'order_id' in ext_map else None,
                    store_location=str(row[ext_map['store_location']]) if 'store_location' in ext_map else None
                )
                sales_to_add.append(sale)
            
            db.session.add_all(sales_to_add)
            db.session.commit()
            return len(sales_to_add)
        except Exception as e:
            db.session.rollback()
            raise e

    @staticmethod
    def get_aggregated_sales(product_name=None):
        query = db.session.query(Sale)
        if product_name:
            query = query.filter(Sale.product == product_name)
        
        data = [{
            'date': s.date, 
            'product': s.product, 
            'quantity': s.quantity, 
            'revenue': s.revenue,
            'category': s.category,
            'store_location': s.store_location
        } for s in query.all()]
        df = pd.DataFrame(data, columns=['date', 'product', 'quantity', 'revenue', 'category', 'store_location'])
        if df.empty:
            return df
            
        df['Date'] = pd.to_datetime(df['date'])
        return df
