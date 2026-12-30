"""Tests for the dashboard. Run: python -m unittest discover -s tests -v"""
import sqlite3
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest

from components.sidebar import filter_data
from modules.calculations import comparison_periods, kpis, revenue_growth
from modules.database import DB_FILE, load_sales
from modules.forecasting import (HORIZON, evaluate, forecast,
                                 has_enough_history, monthly_series)
from modules.performance import customer_mix


def sample():
    """Small hand-made table, so every answer can be checked by hand."""
    rows = [  # invoice, date, customer, country, product, qty, revenue, cancel
        ("A1", "2011-01-05", 1, "UK", "P1", 10, 100.0, 0),
        ("A1", "2011-01-05", 1, "UK", "P2", 5, 50.0, 0),
        ("A2", "2011-01-31 18:00", 2, "France", "P1", 5, 50.0, 0),
        ("C1", "2011-02-01", 1, "UK", "P1", -2, -20.0, 1),
    ]
    df = pd.DataFrame(rows, columns=[
        "invoice", "invoice_date", "customer_id", "country", "stock_code",
        "quantity", "revenue", "is_cancellation"])
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], format="ISO8601")
    df["category"] = df["stock_code"]
    return df


class KpiTests(unittest.TestCase):
    def test_kpis(self):
        k = kpis(sample())
        self.assertEqual(k["gross"], 200)
        self.assertEqual(k["returns"], 20)
        self.assertEqual(k["net"], 180)
        self.assertEqual(k["orders"], 2)
        self.assertEqual(k["customers"], 2)
        self.assertEqual(k["aov"], 100)
        self.assertEqual(k["return_rate"], 10)

    def test_empty_selection(self):
        k = kpis(sample().iloc[0:0])
        self.assertIsNone(k["aov"])
        self.assertIsNone(k["return_rate"])

    def test_customer_mix(self):
        first = pd.Series(pd.to_datetime(["2010-05-01", "2011-01-31"]),
                          index=[1, 2])
        self.assertEqual(customer_mix(sample(), first, "2011-01-01"), (1, 1))

    def test_no_growth_without_last_year(self):
        first = pd.Timestamp("2009-12-01")
        self.assertIsNone(comparison_periods("2010-01-01", "2010-01-31",
                                             first, False))
        self.assertIsNone(revenue_growth(sample(), None))


class FilterTests(unittest.TestCase):
    def test_end_date_includes_whole_day(self):
        data = filter_data(sample(), "2011-01-01", "2011-01-31",
                           "All countries", "All products")
        self.assertEqual(len(data), 3)

    def test_country_and_product(self):
        data = filter_data(sample(), "2011-01-01", "2011-12-31", "UK", "P1")
        self.assertEqual(data["revenue"].sum(), 80)


class RealDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = load_sales()
        cls.series = monthly_series(cls.df)

    def test_totals(self):
        k = kpis(self.df)
        self.assertAlmostEqual(k["gross"], 19_643_861.64, places=1)
        self.assertAlmostEqual(k["returns"], 716_462.57, places=1)
        self.assertAlmostEqual(k["net"], 18_927_399.07, places=1)
        self.assertEqual(k["orders"], 39_516)
        self.assertEqual(k["customers"], 5_852)

    def test_pandas_matches_sql(self):
        conn = sqlite3.connect(DB_FILE)
        total = conn.execute(
            "SELECT SUM(l.revenue) FROM invoice_lines l "
            "JOIN invoices i ON i.invoice = l.invoice "
            "WHERE i.country = 'France'").fetchone()[0]
        conn.close()
        data = filter_data(self.df, "2009-12-01", "2011-12-09",
                           "France", "All products")
        self.assertAlmostEqual(data["revenue"].sum(), total, places=1)

    def test_forecast(self):
        future = forecast(self.series)
        self.assertEqual(HORIZON, 12)
        self.assertEqual(len(future), 12)
        self.assertEqual(f"{future.index[0]:%Y-%m}", "2011-12")
        self.assertAlmostEqual(future.iloc[0], 758_090.50, places=1)
        # Seasonal naive must repeat the last 12 months exactly
        self.assertEqual(list(future), list(self.series.iloc[-12:]))

    def test_forecast_error(self):
        result = evaluate(self.series)
        self.assertAlmostEqual(result["mae"], 65_638.04, places=1)
        self.assertAlmostEqual(result["mape"], 9.49, places=2)

    def test_short_history_is_rejected(self):
        self.assertFalse(has_enough_history(self.series * 0))


class AppTests(unittest.TestCase):
    def test_every_page_and_filter(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
        app.run()
        for page in ("overview", "performance", "forecast"):
            app.switch_page(f"views/{page}.py").run()
            for country in ("All countries", "France", "Bahrain"):
                with self.subTest(page=page, country=country):
                    app.selectbox(key="country").set_value(country).run()
                    self.assertEqual(len(app.exception), 0)


if __name__ == "__main__":
    unittest.main()