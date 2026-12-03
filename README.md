# 📱 Jumia Scraper CI — Smartphones Analytics Dashboard

🇫🇷 **Documentation complète en français ci-dessous** · 🇬🇧 **[English version](#-english)**


> Système complet de scraping + API + dashboard pour collecter et analyser les prix des smartphones sur Jumia Côte d'Ivoire en temps réel

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## 🎯 **Fonctionnalités**

### 📊 Dashboard Interactif
- **6 KPIs en temps réel** : Total produits | Prix moyen | Marques uniques | Min/Max | Promotions
- **4 graphiques interactifs** (Chart.js) :
  - 📈 Évolution historique des prix (courbe)
  - 📊 Top 8 marques (doughnut chart)
  - 💰 Distribution des prix par tranches (histogramme)
  - 💎 Top 8 marques les plus chères (barres horizontales)
- **Top 5 produits les plus chers** avec affichage visuel
- **Tableau complet** des 50 premiers produits
- **Interface responsive** (mobile-friendly) + Dark Mode

### 🤖 Assistant IA Conversationnel
- Chatbot contextuel avec personnalité humoristique
- Recommandations personnalisées selon budget/marque/usage
- Historique de conversation persistant
- Messages d'erreur sympas et blagues aléatoires

### 🕷️ Web Scraper Intelligent
- Scraping **Jumia CI** (catégorie smartphones)
- Détection et **nettoyage automatique** des marques
  - Ex: `Revvo` → `Apple`, `Shop` → nom réel, etc.
- **Filtrage accessoires** (cables, chargeurs, coques...)
- **Tracking historique** des prix quotidiens
- **Détection promotions** (calcul discount %)
- **Gestion retries** + délais entre requêtes
- **Logging détaillé** (fichier logs)

### 💾 Base de Données
- **Produits** (titre, brand, prix, images, specs)
- **Historique prix** (tracking quotidien)
- **Historique ratings** (notes/avis)
- Support SQLite (dev) ou PostgreSQL (prod)

---

## 🏗️ **Architecture**

```
jumia-scraper/
├── api/
│   ├── main.py              # FastAPI app + CORS setup
│   └── routes.py            # Tous les endpoints
├── scraper/
│   ├── jumia_scraper.py     # Logique scraping (new: brand mapping)
│   ├── models.py            # Modèles SQLAlchemy (Product, PriceHistory, RatingHistory)
│   └── database.py          # Configuration DB
├── config/
│   ├── settings.py          # Config centralisée (URLs, délais, keywords, etc.)
│   └── brand_mapping.py     # Mapping revendeurs → vraies marques (OPTIONAL)
├── frontend/
│   └── index.html           # Dashboard SPA (Tailwind + Chart.js + vanilla JS)
├── logs/
│   └── jumia_scraper.log    # Logs du scraper
├── requirements.txt         # Dépendances Python
├── start.py                 # Point d'entrée (python start.py)
├── .gitignore
├── LICENSE                  # MIT License
└── README.md               # Ce fichier
```

---

## 🚀 **Installation Rapide**

### 1️⃣ Cloner le repo
```bash
git clone https://github.com/<TON_USERNAME>/jumia-scraper.git
cd jumia-scraper
```

### 2️⃣ Créer un environnement virtuel
**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3️⃣ Installer les dépendances
```bash
pip install -r requirements.txt
```

**Dépendances principales:**
```
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
requests==2.31.0
beautifulsoup4==4.12.2
python-dotenv==1.0.0
```

### 4️⃣ Configurer la base de données
Édite `config/settings.py`:
```python
# Dev (SQLite)
DATABASE_URL = "sqlite:///./jumia.db"

# Prod (PostgreSQL)
# DATABASE_URL = "postgresql://user:password@localhost:5432/jumia"
```

### 5️⃣ Créer les tables
```bash
python -c "from scraper.database import Base, engine; Base.metadata.create_all(bind=engine)"
```

### 6️⃣ Lancer le serveur
```bash
python start.py
```

**➡️ Le serveur démarre sur:** `http://localhost:8000`

**Ouvrir le dashboard:** `http://localhost:8000/`

---

## 📡 **API Endpoints**

| Méthode | Route | Description |
|---------|-------|-------------|
| `GET` | `/api/stats` | Stats globales (total, moyenne, marques) |
| `GET` | `/api/brands` | Liste des marques + compteur |
| `GET` | `/api/products-with-prices?limit=100` | Produits avec prix actuels |
| `GET` | `/api/top-expensive?limit=5` | Top 5 produits les plus chers |
| `GET` | `/api/price-history-daily` | Historique prix journalier |
| `GET` | `/api/price-range-today` | Min/max prix du jour |
| `GET` | `/api/deals-count` | Nombre de promotions actives |
| `POST` | `/api/scrape-now` | Lancer un scrape manuel |
| `POST` | `/api/chat` | Chat IA (body: `{"message": "..."}`) |
| `POST` | `/api/chat/clear` | Réinitialiser conversation |

---

## 🛠️ **Configuration** (`config/settings.py`)

```python
# Jumia
JUMIA_BASE_URL = "https://www.jumia.ci"

# Scraping
REQUEST_DELAY = 2  # secondes entre requêtes
REQUEST_TIMEOUT = 10
MAX_RETRIES = 3
RETRY_DELAY = 1

# Logs
LOG_FILE = "logs/jumia_scraper.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Filtres (à rejeter)
EXCLUDE_KEYWORDS = [
    "cable", "chargeur", "écouteur", "airpod",
    "coque", "protecteur", "verre trempé", "powerbank",
    "adaptateur", "batterie externe"
]

# BD
DATABASE_URL = "sqlite:///./jumia.db"
```

---

## 🧠 **Assistant IA**

L'assistant analyze les messages pour :
1. **Extraire le budget** (ex: "150k max")
2. **Identifier marque préférée** (Samsung, Apple, Xiaomi...)
3. **Comprendre l'usage** (gaming, photo, batterie...)

Puis il recommande les **Top 3 matchs** de la base de données.

### Exemples:
```
👤 "J'ai 200k, je veux un bon appareil photo"
🤖 "Parfait! Voici 3 Samsung/Google Pixel pour toi..."

👤 "Le Samsung le moins cher?"
🤖 "Le Galaxy A05 à 89,900 FCFA! 📱"
```

---

## 🎨 **Technologies Frontend**

- **CSS Framework:** Tailwind CSS (CDN)
- **Charts:** Chart.js 4.x
- **Architecture:** SPA vanilla JavaScript
- **Design:** Mobile-first + Dark Mode
- **Responsive Breakpoints:** Mobile | Tablet | Desktop

---

## 🔧 **Commandes Utiles**

### Voir les logs
```bash
tail -f logs/jumia_scraper.log
```

### Nettoyer la base (dev)
```bash
rm jumia.db
python -c "from scraper.database import Base, engine; Base.metadata.create_all(bind=engine)"
```

### Format/Lint le code
```bash
# Optionnel: black, flake8, etc.
pip install black flake8
black .
```

---

## 🐛 **Dépannage**

### "SyntaxError: 'return' outside function"
Assure-toi que `_extract_brand()` est bien une **fonction Python complète** avec indentation correcte.

### API ne démarre pas
```bash
# Vérifier le port
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows
```

### Scraper bloqué
Augmente `REQUEST_DELAY` dans `settings.py` (ex: 3-5 secondes).

---

## 📈 **Roadmap**

- [ ] Notifications email baisse de prix
- [ ] Export CSV/Excel
- [ ] Comparateur side-by-side
- [ ] Scraping multi-sites (AliExpress, Amazon)
- [ ] PWA notifications
- [ ] Charts d'analyse avancée (volume, tendances)
- [ ] API authentifiée (JWT)

---

## 🤝 **Contribution**

1. Fork le projet
2. Crée ta branche (`git checkout -b feature/xyz`)
3. Commit tes changements (`git commit -m 'Add xyz'`)
4. Push (`git push origin feature/xyz`)
5. Ouvre une Pull Request

---

## 📄 **License**

MIT License - Libre d'utilisation et modification. Voir le fichier `LICENSE`.

---

## 👨‍💻 **Auteur**

**Nathan** - Développeur passionné par le scraping et l'analyse de données 🚀

---

## 🙏 **Credits**

- Jumia CI pour les données publiques
- FastAPI pour l'excellente doc
- Chart.js pour les visualisations
- Tailwind CSS pour le design system

---

**Fait avec ❤️ en Côte d'Ivoire 🇨🇮**

*Dernière mise à jour: 31 Décembre 2025*
---

## 🇬🇧 English

> Complete scraping + API + dashboard system that collects and analyses smartphone prices on
> **Jumia Côte d'Ivoire** in near real time.

### 🎯 What it does

Smartphone prices on Jumia CI shift daily, and the site gives no way to track that movement or compare
brands on price. This project builds the missing analytics layer: it scrapes the catalogue, keeps a
price history, and exposes everything through an API, a live dashboard and a conversational assistant.

### 🧩 Features

**📊 Interactive dashboard**
- **6 live KPIs**: total products · average price · unique brands · min/max · active deals
- **4 interactive charts** (Chart.js): price history over time, top 8 brands (doughnut),
  price distribution by bracket (histogram), top 8 most expensive brands (horizontal bars)
- Top 5 most expensive products, plus a full table of the first 50
- **Responsive** (mobile-friendly) with **dark mode**

**🤖 Conversational AI assistant**
The assistant parses each message to extract three things, then recommends the **top 3 matches**
from the database:

| It extracts | Example |
|---|---|
| **Budget** | "150k max" |
| **Preferred brand** | Samsung, Apple, Xiaomi… |
| **Intended use** | gaming, photography, battery life |

```
👤 "I've got 200k, I want a good camera"
🤖 "Here are 3 Samsung / Google Pixel options for you…"
```

**🕷️ Intelligent scraper**
- Scrapes the Jumia CI smartphone category
- **Automatic brand detection and normalisation** (e.g. reseller aliases mapped to the real brand)
- **Accessory filtering** — cables, chargers, cases, power banks and the like are rejected
  via `EXCLUDE_KEYWORDS`
- **Daily price tracking** and **deal detection** (discount % computed)
- **Retry handling** (3 attempts) and a **2-second delay** between requests
- Detailed file logging

**💾 Database**
Products (title, brand, price, images, specs), price history, rating history.
SQLite for development, PostgreSQL-ready for production.

### 📡 API endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/api/stats` | Global stats (total, average, brands) |
| `GET` | `/api/brands` | Brand list with counts |
| `GET` | `/api/products-with-prices?limit=100` | Products with current prices |
| `GET` | `/api/top-expensive?limit=5` | Most expensive products |
| `GET` | `/api/price-history-daily` | Daily price history |
| `GET` | `/api/price-range-today` | Today's min/max price |
| `GET` | `/api/deals-count` | Number of active deals |
| `POST` | `/api/scrape-now` | Trigger a manual scrape |
| `POST` | `/api/chat` | AI chat (body: `{"message": "..."}`) |
| `POST` | `/api/chat/clear` | Reset the conversation |

### 🚀 Quick start

```bash
git clone https://github.com/nathankindo008-dot/jumia_scraper_analysis.git
cd jumia_scraper_analysis

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # then fill in your configuration
python scraper/db_init.py       # create the tables
python start.py                 # launch the server
```

Then open the dashboard in your browser. `run_scraper.py` triggers a scrape from the command line.

### 🛠️ Tech stack

| Layer | Technologies |
|---|---|
| API | FastAPI 0.104+ |
| Database | SQLAlchemy, SQLite (dev) / PostgreSQL (prod) |
| Scraping | requests, BeautifulSoup |
| Frontend | Chart.js, Tailwind CSS |
| Scheduling | Custom scheduler (`services/scheduler.py`) |

### ⚖️ Scraping conduct

The scraper applies a **2-second delay** between requests, caps retries at 3, and collects only public
product data (title, brand, price, image, specs) — no personal data. Educational project.

> ℹ️ Code, API responses and the rest of this documentation are in **French**.

### 📄 Licence

MIT — free to use and modify. See the `LICENSE` file.
