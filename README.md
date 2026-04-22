# 🚗 AutoMarché TN — Web Scraper & Dashboard

Analyse automatique du marché automobile tunisien via **automobile.tn**.

## Structure du projet

```
automobile_scraper/
├── app.py              # Application Flask (routes + API)
├── scraper.py          # Collecte HTTP, parsing HTML, nettoyage
├── analysis.py         # Statistiques, top/bottom, données graphiques
├── prediction.py       # Prédiction IA (régression linéaire + MA)
├── requirements.txt    # Dépendances Python
├── data/
│   └── cars.csv        # Données scrappées (généré automatiquement)
└── templates/
    ├── base.html        # Layout + navigation
    ├── index.html       # Page Accueil
    ├── resultats.html   # Page Résultats + graphiques + filtres
    └── prediction.html  # Page Prédiction IA
```

## Installation

```bash
cd automobile_scraper
pip install -r requirements.txt
python app.py
```

Ouvrir : **http://localhost:5000**

## Fonctionnalités

### 1. Scraping (scraper.py)
- Collecte les annonces sur automobile.tn (plusieurs pages)
- Parse le HTML avec BeautifulSoup
- Nettoie prix, kilométrage, année, marque, carburant
- Génère des données de démonstration si le site est inaccessible
- Gestion complète des erreurs (try/except)

### 2. Analyse (analysis.py)
- Statistiques : min, max, moyenne, médiane, écart-type
- Top 5 et Bottom 5 par prix
- Données pour 5 graphiques : prix/marque, répartition carburant, distribution prix, annonces/ville, évolution par année

### 3. Dashboard Flask (app.py + templates)
- Page **Accueil** : KPIs + top/bottom 5
- Page **Résultats** : 5 graphiques Chart.js + filtres (marque, carburant, ville, prix, année)
- Page **Prédiction IA** : prévisions par carburant et par marque
- Bouton **Mettre à jour** : lance le scraping en arrière-plan

### 4. Prédiction IA (prediction.py)
- Variable prédite : **nombre d'annonces publiées par jour**
- Groupement : par type de carburant et par marque
- Algorithme : blend 60% régression linéaire + 40% moyenne mobile glissante
- Horizon : 7 jours
- Indicateur de tendance : hausse 📈 / stable ➡️ / baisse 📉

## Technologies

| Couche | Technologie |
|--------|-------------|
| Collecte | requests + BeautifulSoup4 |
| Nettoyage | Python (re, pandas) |
| Stockage | CSV (pandas) |
| Prédiction | NumPy (régression linéaire custom) |
| Web | Flask + Jinja2 |
| Graphiques | Chart.js 4 |
| Style | CSS custom (dark theme) |
