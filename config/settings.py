from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

DB_PATH = BASE_DIR / "jumia_phones.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

JUMIA_BASE_URL = "https://www.jumia.ci"
JUMIA_PHONES_URL = f"{JUMIA_BASE_URL}/telephone-tablette/"
REQUEST_DELAY = 3

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
    "Referer": JUMIA_BASE_URL,
}

PAGES_TO_SCRAPE = 50
REQUEST_DELAY = 2
REQUEST_TIMEOUT = 15
MAX_RETRIES = 3
RETRY_DELAY = 2

LOG_FILE = LOGS_DIR / "scraper.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

CSS_SELECTORS = {
    "product_container": "article.oms-product-item",
    "title": "h2.oms-product-title a",
    "price": "div.oms-price-tag span.oms-price",
    "old_price": "span.oms-price-tag-strikethrough",
    "discount": "span.oms-product-discount",
    "product_link": "h2.oms-product-title a",
    "review_count": "span.oms-review-item-count",
}

# ✅ EXCLUSIONS = UNIQUEMENT ACCESSOIRES (pas les marques!)
EXCLUDE_KEYWORDS = [
    "coque",
    "chargeur",
    "cable",
    "câble",
    "verre trempe",
    "verre trempé",
    "film protecteur",
    "housse",
    "etui",
    "étui",
    "accessoire",
    "batterie externe",
    "adaptateur",
    "protecteur",
    "stand",
    "support",
]

# ⚠️ REMOVED: KNOWN_BRANDS - on scrappe TOUTES les marques maintenant!
