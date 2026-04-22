import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


def get_statistics(df):
    if df.empty or "price" not in df.columns:
        return {}
    prices = df["price"].dropna()
    return {
        "count":  int(len(prices)),
        "mean":   round(float(prices.mean()), 0),
        "median": round(float(prices.median()), 0),
        "min":    round(float(prices.min()), 0),
        "max":    round(float(prices.max()), 0),
        "std":    round(float(prices.std()), 0),
        "brands": int(df["brand"].nunique()) if "brand" in df.columns else 0,
    }


def get_top_bottom(df, n=5):
    if df.empty or "price" not in df.columns:
        return {"top": [], "bottom": []}
    sorted_df = df.dropna(subset=["price"]).sort_values("price", ascending=False)
    cols = [c for c in ["title", "brand", "model", "price", "fuel", "promo"] if c in sorted_df.columns]
    top    = sorted_df.head(n)[cols].to_dict("records")
    bottom = sorted_df.tail(n)[cols].to_dict("records")
    return {"top": top, "bottom": bottom}


def price_by_brand(df):
    if df.empty or "brand" not in df.columns:
        return {}
    return df.groupby("brand")["price"].mean().round(0).sort_values(ascending=False).to_dict()


def count_by_fuel(df):
    if df.empty or "fuel" not in df.columns:
        return {}
    return df["fuel"].value_counts().to_dict()


def count_by_brand(df):
    if df.empty or "brand" not in df.columns:
        return {}
    return df["brand"].value_counts().head(12).to_dict()


def price_distribution(df, bins=10):
    if df.empty or "price" not in df.columns:
        return {"labels": [], "values": []}
    prices = df["price"].dropna()
    counts, edges = np.histogram(prices, bins=bins)
    labels = [f"{int(edges[i]/1000)}k–{int(edges[i+1]/1000)}k" for i in range(len(counts))]
    return {"labels": labels, "values": counts.tolist()}


def avg_price_by_brand(df):
    """Bar chart: average price per brand sorted ascending (alternative to year trend)"""
    if df.empty or "brand" not in df.columns:
        return {}
    return df.groupby("brand")["price"].mean().round(0).sort_values().to_dict()


def apply_filters(df, brand=None, fuel=None, price_min=None, price_max=None):
    filtered = df.copy()
    if brand and brand != "Tous" and "brand" in filtered.columns:
        filtered = filtered[filtered["brand"] == brand]
    if fuel and fuel != "Tous" and "fuel" in filtered.columns:
        filtered = filtered[filtered["fuel"] == fuel]
    if price_min is not None and "price" in filtered.columns:
        filtered = filtered[filtered["price"] >= price_min]
    if price_max is not None and "price" in filtered.columns:
        filtered = filtered[filtered["price"] <= price_max]
    return filtered


def get_filter_options(df):
    if df.empty:
        return {"brands": [], "fuels": []}
    brands = sorted(df["brand"].dropna().unique().tolist()) if "brand" in df.columns else []
    fuels  = sorted(df["fuel"].dropna().unique().tolist())  if "fuel"  in df.columns else []
    return {"brands": brands, "fuels": fuels}


def get_all_chart_data(df):
    return {
        "price_by_brand":    price_by_brand(df),
        "count_by_fuel":     count_by_fuel(df),
        "count_by_brand":    count_by_brand(df),
        "price_distribution": price_distribution(df),
        "avg_price_by_brand": avg_price_by_brand(df),
    }
