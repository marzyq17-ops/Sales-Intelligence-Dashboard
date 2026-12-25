# Sales Intelligence Dashboard

SQITK 3073 Business Analytic Programming, group project.

A Streamlit dashboard for a Sales Senior Manager, with three pages:
Overview, Performance and Forecast.

## Tools
Python, Pandas, NumPy, SQLite3, statsmodels, Streamlit, Plotly

## Dataset
Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning
Repository. https://doi.org/10.24432/C5CG6D (CC BY 4.0)

The data is not stored in this repository. Download it and save it as
`data/raw/online_retail_II.xlsx`.

## How to run (Windows PowerShell)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\01_load_clean.py
python src\02_build_database.py
python src\03_forecast.py
python src\04_rfm.py
streamlit run app.py
```

## Tests
```
python -m unittest discover -s tests -v
```

## Forecast
The dashboard uses a seasonal naive method to forecast 12 months
(Dec 2011 to Nov 2012). It repeats the previous year's monthly values,
so it does not capture year-on-year growth.

`src/03_forecast.py` compares six methods on a 3-month horizon.
The 12-month result is tested on one period only.