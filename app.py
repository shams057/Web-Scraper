from flask import Flask, render_template, request, jsonify
import pandas as pd
import os
import json
import logging
import threading

from scraper import scrape_all, save_data, load_data
from analysis import (
    get_statistics, get_top_bottom, get_all_chart_data,
    apply_filters, get_filter_options
)
from prediction import fuel_demand_prediction, brand_demand_prediction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

DATA_PATH = "data/cars.csv"
_scraping_status = {"running": False, "message": "Inactif", "progress": 0}


def get_df():
    return load_data(DATA_PATH)


@app.route("/")
def index():
    df = get_df()
    stats = get_statistics(df)
    top_bottom = get_top_bottom(df, n=5)
    return render_template("index.html", stats=stats, top=top_bottom["top"], bottom=top_bottom["bottom"])


@app.route("/resultats")
def resultats():
    df = get_df()

    brand     = request.args.get("brand", "Tous")
    fuel      = request.args.get("fuel", "Tous")
    price_min = request.args.get("price_min", type=int)
    price_max = request.args.get("price_max", type=int)

    filtered_df = apply_filters(df, brand=brand, fuel=fuel,
                                price_min=price_min, price_max=price_max)

    stats          = get_statistics(filtered_df)
    chart_data     = get_all_chart_data(filtered_df)
    filter_options = get_filter_options(df)
    top_bottom     = get_top_bottom(filtered_df, n=5)

    active_filters = {
        "brand":     brand,
        "fuel":      fuel,
        "price_min": price_min or "",
        "price_max": price_max or "",
    }

    return render_template(
        "resultats.html",
        stats=stats,
        chart_data=json.dumps(chart_data, ensure_ascii=False),
        filter_options=filter_options,
        active_filters=active_filters,
        top=top_bottom["top"],
        bottom=top_bottom["bottom"],
        total=len(filtered_df),
    )


@app.route("/prediction")
def prediction_page():
    df = get_df()
    fuel_preds  = fuel_demand_prediction(df, horizon=7)
    brand_preds = brand_demand_prediction(df, horizon=7)
    return render_template(
        "prediction.html",
        fuel_preds=json.dumps(fuel_preds, ensure_ascii=False),
        brand_preds=json.dumps(brand_preds, ensure_ascii=False),
    )


@app.route("/api/scrape", methods=["POST"])
def api_scrape():
    global _scraping_status
    if _scraping_status["running"]:
        return jsonify({"status": "already_running", "message": "Scraping déjà en cours..."})

    def run_scrape():
        global _scraping_status
        _scraping_status = {"running": True, "message": "Scraping en cours...", "progress": 10}
        try:
            df = scrape_all()
            _scraping_status["progress"] = 80
            save_data(df, DATA_PATH)
            _scraping_status = {"running": False, "message": f"Terminé — {len(df)} annonces collectées", "progress": 100}
        except Exception as e:
            _scraping_status = {"running": False, "message": f"Erreur: {str(e)}", "progress": 0}

    threading.Thread(target=run_scrape, daemon=True).start()
    return jsonify({"status": "started", "message": "Scraping lancé!"})


@app.route("/api/scrape-status")
def api_scrape_status():
    return jsonify(_scraping_status)


@app.route("/api/data")
def api_data():
    df = get_df()
    page     = request.args.get("page", 1, type=int)
    per_page = 20
    start    = (page - 1) * per_page
    subset   = df.iloc[start:start + per_page].fillna("").to_dict("records")
    return jsonify({"total": len(df), "page": page, "data": subset})


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    app.run(debug=True, port=5000)
