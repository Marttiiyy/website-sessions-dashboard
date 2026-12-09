WEBSITE SESSIONS DASHBOARD
==========================

Requirements: Python 3.10 or newer, pip, and an internet connection for installing packages.

1. Extract the ZIP into a folder.
2. Open that folder in VS Code (File > Open Folder).
3. Open a terminal (Terminal > New Terminal).
4. Install the dependencies:
   python -m pip install -r requirements.txt
5. Run the dashboard:
   python -m streamlit run app.py
6. Open the Local URL shown in the terminal (usually http://localhost:8501).
   Stop the server with Ctrl+C.

FILES
app.py                  Streamlit dashboard
silver_sessions.parquet  Original transformed dataset (700 rows in file metadata)
requirements.txt        Required packages
extract.py              Original extraction script (reference)
transform.py            Original transformation script (reference)
verify.py               Original verification script (reference)

The dashboard uses silver_sessions.parquet directly. No need to run the original
ETL scripts. The original CSV and bronze Parquet are not included. The original
verify.py expects a different output filename/schema and is not used by the app.

All aggregations and filters use raw DuckDB SQL with bound parameters. Query
results are fetched with fetchall() and passed as Python dictionaries to the UI.
No pandas code is used. Streamlit may install pandas as its own dependency.

Metrics: Total session records, purchased records, conversion rate (purchased
records divided by all selected records), average pages, average quality score.
Charts: monthly sessions, sessions by device, purchase distribution, quality tier.
Filters: month, device, quality tier, purchase status.
The table previews the first 100 matching records.

Validation: Python syntax and Parquet metadata checked. Live execution could not
be tested in the authoring environment because DuckDB and Streamlit were not
installed and package installation was unavailable.
