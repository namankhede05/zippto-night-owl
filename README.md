# Zippto Night Owl
Analysis of night delivery: data quality, unit economics, 12 business questions, experiment, dashboard, CFO memo.

## Run
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run dashboard/app.py

## Rebuild from raw data
Copy the competition files into `data/raw/`, then:

    python src/build.py
    python src/export_public.py
    python src/report.py
    python -m pytest -q

## Deploy
Push to GitHub, then on share.streamlit.io create an app with main file `dashboard/app.py`.
The deployed app reads only `data/public/` (aggregates). Order-level files are git-ignored; check the competition rules even for aggregates.

## Where things are
- `sql/`: cleaning and the 12 queries
- `outputs/`: answer table, data quality audit, experiment, unit economics, store-night grid
- `reports/`: PDF report, CFO memo, methodology, AI usage
