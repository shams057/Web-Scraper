import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def prepare_time_series(df, group_col="fuel"):
    """
    Build a time series: count of listings per (date, group_col).
    Returns a dict keyed by group value, each with lists of dates + counts.
    """
    if df.empty or "scraped_at" not in df.columns:
        return {}

    df = df.copy()
    df["scraped_at"] = pd.to_datetime(df["scraped_at"], errors="coerce")
    df = df.dropna(subset=["scraped_at"])

    series = {}
    for group_val, gdf in df.groupby(group_col):
        daily = gdf.groupby("scraped_at").size().reset_index(name="count")
        daily = daily.sort_values("scraped_at")
        series[str(group_val)] = {
            "dates": daily["scraped_at"].dt.strftime("%Y-%m-%d").tolist(),
            "counts": daily["count"].tolist(),
        }
    return series


def linear_trend(counts):
    """Fit y = a*x + b and return (a, b)"""
    n = len(counts)
    if n < 2:
        return 0, counts[0] if counts else 0
    x = np.arange(n, dtype=float)
    y = np.array(counts, dtype=float)
    a = (n * np.dot(x, y) - x.sum() * y.sum()) / (n * np.dot(x, x) - x.sum() ** 2 + 1e-9)
    b = (y.sum() - a * x.sum()) / n
    return float(a), float(b)


def moving_average(counts, window=3):
    """Simple moving average"""
    if len(counts) < window:
        return counts[-1] if counts else 0
    return float(np.mean(counts[-window:]))


def predict_demand(df, group_col="fuel", horizon=7):
    """
    Predict future demand (listing counts) per category using linear regression
    + moving average blend.

    Returns list of prediction objects suitable for JSON serialisation.
    """
    predictions = []

    if df.empty or "scraped_at" not in df.columns:
        return predictions

    df = df.copy()
    df["scraped_at"] = pd.to_datetime(df["scraped_at"], errors="coerce")
    df = df.dropna(subset=["scraped_at"])

    today = datetime.now().date()
    future_dates = [(today + timedelta(days=i + 1)).strftime("%Y-%m-%d") for i in range(horizon)]

    for group_val, gdf in df.groupby(group_col):
        daily = (
            gdf.groupby(df.loc[gdf.index, "scraped_at"].dt.date)
            .size()
            .reset_index(name="count")
        )
        daily.columns = ["date", "count"]
        daily = daily.sort_values("date")
        counts = daily["count"].tolist()

        if len(counts) < 2:
            # not enough history — flat forecast
            forecast = [int(counts[-1]) if counts else 1] * horizon
        else:
            a, b = linear_trend(counts)
            ma_val = moving_average(counts, window=min(5, len(counts)))
            # Blend: 60% linear trend, 40% moving average
            n = len(counts)
            forecast = []
            for i in range(1, horizon + 1):
                trend_val = a * (n + i) + b
                blended = 0.6 * trend_val + 0.4 * ma_val
                forecast.append(max(0, round(blended, 1)))

        # Trend label
        if len(counts) >= 3:
            recent_slope, _ = linear_trend(counts[-min(7, len(counts)):])
            if recent_slope > 0.05:
                trend_label = "hausse"
                trend_icon = "📈"
            elif recent_slope < -0.05:
                trend_label = "baisse"
                trend_icon = "📉"
            else:
                trend_label = "stable"
                trend_icon = "➡️"
        else:
            trend_label = "stable"
            trend_icon = "➡️"

        predictions.append({
            "category": str(group_val),
            "historical_dates": daily["date"].astype(str).tolist(),
            "historical_counts": counts,
            "future_dates": future_dates,
            "forecast": forecast,
            "trend": trend_label,
            "trend_icon": trend_icon,
            "current_avg": round(float(np.mean(counts[-7:])) if len(counts) >= 7 else float(np.mean(counts)), 2),
            "predicted_avg": round(float(np.mean(forecast)), 2),
        })

    predictions.sort(key=lambda x: x["predicted_avg"], reverse=True)
    return predictions


def brand_demand_prediction(df, horizon=7):
    """Predict demand by brand"""
    return predict_demand(df, group_col="brand", horizon=horizon)


def fuel_demand_prediction(df, horizon=7):
    """Predict demand by fuel type"""
    return predict_demand(df, group_col="fuel", horizon=horizon)


if __name__ == "__main__":
    from scraper import load_data, generate_demo_data
    import json

    df = load_data()
    if df.empty:
        from scraper import pd
        df = pd.DataFrame(generate_demo_data())

    preds = fuel_demand_prediction(df)
    print(json.dumps(preds, indent=2, ensure_ascii=False))
