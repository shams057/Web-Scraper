import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time
import random
import logging
from datetime import datetime
import os

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL  = "https://www.automobile.tn"
PAGE_URLS = [f"https://www.automobile.tn/fr/neuf/recherche/s=sort%21price?sort=price&page={i}" for i in range(1, 15)]


# ── Cleaners ──────────────────────────────────────────────────────────────────

def clean_price(raw):
    """Extract numeric price from strings like '66 980 DT' or '66.980 DT'"""
    try:
        digits = re.sub(r"[^\d]", "", str(raw))
        return int(digits) if digits else None
    except Exception:
        return None


def clean_text(raw):
    return re.sub(r"\s+", " ", str(raw)).strip()


def extract_brand_model(title):
    parts = title.strip().split(" ", 1)
    brand = parts[0] if parts else title
    model = parts[1] if len(parts) > 1 else ""
    return brand, model


# ── Anti-bot check ────────────────────────────────────────────────────────────

def check_antibot(soup, resp, page):
    page_text = soup.get_text().lower()
    signals = {
        "captcha":     any(k in page_text for k in ["captcha", "recaptcha", "hcaptcha"]),
        "cloudflare":  any(k in page_text for k in ["cloudflare", "cf-browser-verification", "checking your browser"]),
        "blocked":     any(k in page_text for k in ["access denied", "403 forbidden", "vous avez ete bloque"]),
        "rate_limit":  resp.status_code == 429,
        "robot_check": any(k in page_text for k in ["bot detected", "are you human", "automated"]),
    }
    active = [name for name, hit in signals.items() if hit]
    if active:
        logger.warning(f"🚨 ANTI-BOT DETECTED on page {page}: {', '.join(s.upper() for s in active)}")
        logger.warning(f"   HTTP {resp.status_code} | URL: {resp.url}")
        logger.warning(f"   Page title: {soup.title.string.strip() if soup.title else 'N/A'}")
        logger.warning(f"   ⏳ Sleeping 5s before retry...")
        time.sleep(5)
        return True
    else:
        logger.info(f"✅ Anti-bot check passed on page {page} (HTTP {resp.status_code})")
        return False


# ── Page scraper ──────────────────────────────────────────────────────────────

def scrape_page(url, page_num):
    """
    Scrape one search-results page from automobile.tn/fr/neuf.
    Cards are <a href="/fr/neuf/brand/model"> containing <h2> and price text.
    """
    cars = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        if check_antibot(soup, resp, page_num):
            return cars

        listing_links = soup.select("a[href*='/fr/neuf/']")

        seen = set()
        for a in listing_links:
            href = a.get("href", "")
            parts = [p for p in href.split("/") if p]
            if len(parts) < 4:
                continue
            if href in seen:
                continue
            seen.add(href)

            try:
                h = a.select_one("h2, h3")
                if not h:
                    continue
                title = clean_text(h.get_text())
                if not title:
                    continue

                brand, model = extract_brand_model(title)
                card_text = a.get_text(" ", strip=True)

                # Real price after "à partir de"
                price_match = re.search(r"partir de\s+([\d\s\.]+)\s*DT", card_text)
                if price_match:
                    price = clean_price(price_match.group(1))
                else:
                    price_match2 = re.search(r"([\d][\d\s\.]{2,})\s*DT", card_text)
                    price = clean_price(price_match2.group(1)) if price_match2 else None

                if not price or price < 5000:
                    continue

                promo = "Promo" in card_text or "remise" in card_text.lower()

                fuel = "Inconnu"
                fuel_map = {
                    "electrique": "Électrique", "electric": "Électrique",
                    "hybride": "Hybride", "hybrid": "Hybride",
                    "diesel": "Diesel", "essence": "Essence", "gpl": "GPL",
                }
                combined = (href + " " + card_text).lower()
                for key, label in fuel_map.items():
                    if key in combined:
                        fuel = label
                        break

                if "automatique" in combined:
                    transmission = "Automatique"
                elif "manuelle" in combined:
                    transmission = "Manuelle"
                else:
                    transmission = "Inconnu"

                full_url = BASE_URL + href if href.startswith("/") else href

                cars.append({
                    "title":        title,
                    "brand":        brand,
                    "model":        model,
                    "price":        price,
                    "fuel":         fuel,
                    "transmission": transmission,
                    "promo":        promo,
                    "url":          full_url,
                    "scraped_at":   datetime.now().strftime("%Y-%m-%d"),
                })

            except Exception as e:
                logger.debug(f"Error parsing card: {e}")
                continue

        logger.info(f"Page {page_num}: scraped {len(cars)} cars")

    except requests.exceptions.RequestException as e:
        logger.error(f"Request error on page {page_num}: {e}")
    except Exception as e:
        logger.error(f"Unexpected error on page {page_num}: {e}")

    return cars


# ── Main scraper ──────────────────────────────────────────────────────────────

def scrape_all():
    """Scrape pages 1-13. On anti-bot detection, sleeps 5s and retries same page once."""
    all_cars = []
    for page_num, url in enumerate(PAGE_URLS, start=1):
        cars = scrape_page(url, page_num)

        # If empty, might be anti-bot or just the last page — sleep 5s and retry once
        if not cars:
            logger.warning(f"Page {page_num} returned 0 results — sleeping 5s and retrying...")
            time.sleep(5)
            cars = scrape_page(url, page_num)
            if not cars:
                logger.info(f"Page {page_num} confirmed empty after retry, continuing to next page...")
                time.sleep(random.uniform(1.2, 2.5))
                continue  # don't stop, try the next page

        all_cars.extend(cars)
        time.sleep(random.uniform(1.2, 2.5))

    if not all_cars:
        raise RuntimeError(
            "Scraping returned 0 results. "
            "Check your internet connection or whether automobile.tn is blocking requests."
        )

    df = pd.DataFrame(all_cars)
    df = df.drop_duplicates(subset=["title", "price"])
    df = df.reset_index(drop=True)
    logger.info(f"Total cars collected: {len(df)}")
    return df


# ── Storage ───────────────────────────────────────────────────────────────────

def save_data(df, path="data/cars.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    logger.info(f"Data saved to {path} ({len(df)} rows)")


def load_data(path="data/cars.csv"):
    if os.path.exists(path):
        try:
            df = pd.read_csv(path, encoding="utf-8-sig")
            logger.info(f"Loaded {len(df)} rows from {path}")
            return df
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
    return pd.DataFrame()


if __name__ == "__main__":
    df = scrape_all()
    save_data(df)
    print(df[["brand", "model", "price", "fuel", "promo"]].to_string())
