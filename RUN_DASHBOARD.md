# Karachi Service Insights dashboard

The Streamlit app reads all three source files from the `messy` folder:

- `bookings_messy.csv`
- `customers_messy.csv`
- `payments_messy.csv`

Open PowerShell in this project folder and run:

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

The app prints a local URL (usually `http://localhost:8501`) to open in your browser. Stop it with `Ctrl+C` in the PowerShell window. The execution-policy setting applies only to that PowerShell process.

The single dashboard view contains shared filters, charts and trends for bookings, customers, and payments, cleaning and quality checks for each file, and expandable cleaned data tables. Source CSV files are never modified. Customer email and phone fields are omitted from the dashboard tables.
