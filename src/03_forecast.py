"""Section 3.1: compare forecasting models and forecast monthly net revenue."""
import sqlite3
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.holtwinters import ExponentialSmoothing

ROOT = Path(__file__).resolve().parents[1]
DB_FILE = ROOT / "data" / "retail.db"
LAST_FULL_MONTH = "2011-11"   # December 2011 only has 9 days
TEST_MONTHS = 3       # months held out to compare the models
HORIZON = 3           # backtest window
FORECAST_MONTHS = 12  # months to forecast


def load_series(conn):
    df = pd.read_sql("SELECT year_month, net_revenue FROM monthly_sales "
                     "WHERE year_month <= ? ORDER BY year_month",
                     conn, params=(LAST_FULL_MONTH,))
    index = pd.PeriodIndex(df["year_month"], freq="M").to_timestamp()
    return pd.Series(df["net_revenue"].to_numpy(), index=index).asfreq("MS")


# Each model takes the training data and returns forecasts for h months
def naive(train, h):
    return np.repeat(train.iloc[-1], h)


def seasonal_naive(train, h):
    return train.iloc[-12:].to_numpy()[:h]


def holt_trend(train, h):
    fit = ExponentialSmoothing(train, trend="add",
                               initialization_method="estimated").fit()
    return fit.forecast(h).to_numpy()


def seasonal_smoothing(train, h):
    """Seasonal exponential smoothing without trend."""
    fit = ExponentialSmoothing(train, seasonal="add", seasonal_periods=12,
                               initialization_method="legacy-heuristic").fit()
    return fit.forecast(h).to_numpy()


def moving_average(train, h):
    """Average of the last 3 months."""
    return np.repeat(train.iloc[-3:].mean(), h)


def simple_smoothing(train, h):
    """Simple exponential smoothing: recent months get more weight."""
    fit = ExponentialSmoothing(train, initialization_method="estimated").fit()
    return fit.forecast(h).to_numpy()


MODELS = {"Naive": naive,
          "Seasonal naive": seasonal_naive,
          "Holt linear trend": holt_trend,
          "Seasonal smoothing": seasonal_smoothing,
          "Moving average": moving_average,
          "Simple smoothing": simple_smoothing}


def errors(actual, predicted):
    diff = np.abs(actual - predicted)
    return diff.mean(), (diff / actual).mean() * 100


def backtest(series, model, first_train=13):
    """Repeat the 3-month test from several starting points."""
    mapes = []
    for end in range(first_train, len(series) - HORIZON + 1):
        actual = series[end:end + HORIZON].to_numpy()
        mapes.append(errors(actual, model(series[:end], HORIZON))[1])
    return np.mean(mapes), len(mapes)


def main():
    warnings.simplefilter("ignore", ConvergenceWarning)
    conn = sqlite3.connect(DB_FILE)
    try:
        series = load_series(conn)
        train, test = series[:-TEST_MONTHS], series[-TEST_MONTHS:]
        print(f"Months: {len(series)}  train: {len(train)}  test: {len(test)}")

        results, test_forecasts = [], pd.DataFrame({"actual": test})
        for name, model in MODELS.items():
            pred = model(train, TEST_MONTHS)
            mae, mape = errors(test.to_numpy(), pred)
            results.append({"model": name, "MAE": round(mae, 2),
                            "MAPE": round(mape, 2)})
            test_forecasts[name] = pred.round(2)

        results = pd.DataFrame(results).sort_values("MAE")
        print("\nTest period forecasts (GBP):")
        print(test_forecasts.to_string())
        print("\nModel evaluation:")
        print(results.to_string(index=False))

        print("\nBacktest (average MAPE over several 3-month periods):")
        backtests = {}
        for name, model in MODELS.items():
            backtests[name], windows = backtest(series, model)
            print(f"{name:<20}{backtests[name]:6.2f}%  ({windows} periods)")
        results["backtest_MAPE"] = results["model"].map(backtests).round(2)

        best = results.iloc[0]["model"]
        future = MODELS[best](series, FORECAST_MONTHS)
        months = pd.date_range(series.index[-1], periods=FORECAST_MONTHS + 1,
                               freq="MS")[1:]
        forecast = pd.DataFrame({"year_month": months.strftime("%Y-%m"),
                                 "forecast": future.round(2),
                                 "model": best})
        print(f"\nBest model: {best}")
        print(forecast.to_string(index=False))
        print(f"Total {FORECAST_MONTHS} months: GBP {future.sum():,.2f}")

        results.to_sql("model_results", conn, if_exists="replace", index=False)
        forecast.to_sql("forecast", conn, if_exists="replace", index=False)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()