# Shop Sales Predictor Dashboard

An interactive local web-based sales forecasting system built with Flask, Tailwind CSS, and Prophet/Scikit-learn.

## Features
- **Excel Upload**: Seamlessly import sales data from XLSX files.
- **Analytics Dashboard**: Real-time KPIs and product performance overview.
- **Interactive Forecasting**: Visualize future sales for 7 days, 30 days, or 1 year.
- **Modular Design**: Clean Flask services and modern Jinja2 templates.

## Tech Stack
- **Backend**: Flask, Pandas, Scikit-learn, Prophet, SQLAlchemy
- **Frontend**: Tailwind CSS, Chart.js, FontAwesome
- **Database**: SQLite

## Folder Structure
```
sales_predictor/
├── app.py              # Application entry point
├── config.py           # Configuration settings
├── requirements.txt    # Python dependencies
├── model/              # Forecast models logic
├── services/           # Data processing and business logic
├── database/           # SQLite models and DB init
├── templates/          # HTML structures (Tailwind + Jinja)
├── static/             # Static assets (CSS/JS)
└── uploads/            # Temporary storage for uploaded files
```

## Setup & Installation

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python app.py
   ```

4. Access the dashboard:
   Open `http://127.0.0.1:5000` in your browser.

## Excel Format Requirements
The uploaded Excel file should have:
- `Date`: Sales date (e.g., 2023-01-01)
- `Product`: Name of the item
- `Quantity`: Number of units sold
- `Revenue`: Total revenue for that entry

---
Developed as a professional sales forecasting solution.
