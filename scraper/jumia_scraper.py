import time
import logging
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import re
import random
from playwright.sync_api import sync_playwright
from sqlalchemy.orm import Session
from config.settings import JUMIA_BASE_URL, HEADERS, REQUEST_DELAY, REQUEST_TIMEOUT, MAX_RETRIES, RETRY_DELAY, EXCLUDE_KEYWORDS, LOG_FILE, LOG_FORMAT
from scraper.models import Product, PriceHistory, RatingHistory

logger = logging.getLogger("jumia_scraper")
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()])

class JumiaScraper:
    def __init__(self):
        self.base_url = "https://www.jumia.ci/smartphones/"
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=True)
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        self.context = self.browser.new_context(
            user_agent=random.choice(user_agents),
            extra_http_headers={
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
                "Referer": "https://www.jumia.ci",
            }
        )
        self.page = self.context.new_page()

    def fetch_page(self, page_number: int):
        url = f"{self.base_url}?page={page_number}"
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                time.sleep(REQUEST_DELAY)
                self.page.goto(url, timeout=REQUEST_TIMEOUT * 1000)
                return self.page.content()
            except Exception as e:
                logger.warning(f"fetch_page error attempt={attempt} url={url} err={e}")
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY * attempt)
                else:
                    return None

    def parse_products(self, html: str):
        if not html:
            return []
        soup = BeautifulSoup(html, "html.parser")
        articles = soup.find_all("article", class_="prd")
        out = []
        for article in articles:
            d = self._extract_product_data(article)
            if d and self._is_valid_phone(d):
                out.append(d)
        return out

    def _extract_product_data(self, article):
        # Try multiple selectors to robustly find the product title
        title = ""
        sel = article.select_one("h2.oms-product-title a, h3.name, h3.name a, a.product-title, a.product-name, a")
        if sel:
            title = sel.get_text(strip=True) or ""
        # Fallback: try common attributes
        if not title:
            title = article.get('data-name', '') or article.get('aria-label', '') or ''

        words = title.split() if title else []

        price_tag = article.find("div", class_="prc")
        raw_price = price_tag.text.strip() if price_tag else ""
        price = self._clean_price(raw_price)

        # Sanity check: if price is unrealistically high, set to 0
        if price > 10000000:
            price = 0.0

        old_price_tag = article.find("div", class_="old")
        old_price = None
        if old_price_tag:
            raw_old = old_price_tag.text.strip()
            old_price = self._clean_price(raw_old)
            if old_price == 0 or old_price > 10000000:
                old_price = None

        discount_percent = None
        if old_price and old_price > 0 and price and price > 0 and old_price >= price:
            discount_percent = ((old_price - price) / old_price) * 100.0

        link_tag = article.find("a", href=True)
        href = link_tag.get("href", "") if link_tag else ""
        if href and not href.startswith("http"):
            product_url = JUMIA_BASE_URL + href
        else:
            product_url = href

        jumia_product_id = self._extract_jumia_id(product_url, title)
        brand = self._extract_brand(words, link_tag, product_url)

        img_tag = article.find("img")
        image_url = img_tag.get("data-src") or img_tag.get("src") if img_tag else ""

        if words and words[0].lower() == "renewed":
            title = " ".join(words[1:])

        return {
            "jumia_product_id": jumia_product_id,
            "title": title,
            "brand": brand,
            "product_url": product_url,
            "image_url": image_url,
            "price": price,
            "old_price": old_price,
            "discount_percent": discount_percent,
            "rating": 0.0,
            "review_count": 0,
            "specs": "",
            "in_stock": True
        }

    def _extract_jumia_id(self, product_url, title):
        if product_url and product_url != "":
            parts = product_url.strip("/").split("/")
            if len(parts) >= 1:
                return parts[-1]
        return (title.lower().strip().replace(" ", "-"))[:255] or "unknown"

    def _clean_price(self, text):
        if not text:
            return 0.0
        digits = "".join(ch for ch in text if ch.isdigit())
        if not digits:
            return 0.0
        try:
            return float(digits)
        except Exception:
            return 0.0

    def _extract_brand(self, words, link_tag, product_url):
        """Extract brand with mapping for resellers/shops"""
        
        # Mapping des revendeurs/magasins vers vraies marques
        BRAND_MAPPING = {
            
            # Revendeurs Apple
            "revvo": "Apple",
            "apple store": "Apple",
            "iphone": "Apple",
            "ipad": "Apple",
            "apple": "Apple",
            
            # Marques africaines
            "itel": "itel",
            "infinix": "Infinix",
            "tecno": "Tecno",
            
            # Marques populaires
            "samsung": "Samsung",
            "galaxy": "Samsung",
            "s22": "Samsung",
            "s23": "Samsung",
            "s24": "Samsung",
            "note": "Samsung",
            "fold": "Samsung",
            "flip": "Samsung",
            
            "xiaomi": "Xiaomi",
            "poco": "Poco",
            "redmi": "Redmi",
            "realme": "Realme",
            "oppo": "Oppo",
            "vivo": "Vivo",
            "oneplus": "OnePlus",
            "honor": "Honor",
            "nokia": "Nokia",
            "motorola": "Motorola",
            "huawei": "Huawei",
            "sony": "Sony",
            "lg": "LG",
            "google": "Google",
            "pixel": "Google",
            
            # Autres revendeurs/shops
            "shop": None,  # Ignorer si seulement "shop"
            "store": None,
        }
        
        # Essayer d'abord le data attribute
        brand = link_tag.get("data-ga4-item_brand") if link_tag else None
        
        # Si "renewed" au début, prendre le 2e mot
        if words and words[0].lower() == "renewed":
            if not brand or brand.lower() == "renewed":
                brand = words[1] if len(words) > 1 else "N/A"
        
        # Si toujours pas de marque, chercher dans l'URL
        if not brand or (isinstance(brand, str) and brand.lower() == "renewed"):
            match = re.search(r"renewed-([a-zA-Z0-9]+)", product_url.lower())
            if match:
                brand = match.group(1).capitalize()
        
        # Si toujours rien, prendre le premier mot du titre
        if not brand or (isinstance(brand, str) and brand.strip() == ""):
            brand = words[0] if words else "N/A"
        
        # Nettoyer et normaliser la marque
        brand = brand.strip() if brand else "N/A"
        brand_lower = brand.lower()
        
        # Appliquer le mapping
        for key, mapped_brand in BRAND_MAPPING.items():
            if key in brand_lower:
                return mapped_brand
        
        return brand

    def _is_valid_phone(self, product_data):
        """Only check if it's an accessory (reject only those)"""
        tl = product_data.get("title", "").lower()
        
        # Reject ONLY accessories
        for kw in EXCLUDE_KEYWORDS:
            if kw in tl:
                logger.info(f"Excluded (accessory): {product_data.get('title')} (keyword: {kw})")
                return False
        
        # ✅ Accept ALL phones from ANY brand
        return True

    def save_to_db(self, products: list, db: Session):
        saved = 0
        now = datetime.utcnow()
        for d in products:
            try:
                p = db.query(Product).filter(Product.jumia_product_id == d["jumia_product_id"]).first()
                if not p:
                    p = Product(
                        jumia_product_id=d["jumia_product_id"],
                        title=d["title"] or "N/A",
                        brand=d["brand"],
                        product_url=d["product_url"],
                        image_url=d["image_url"],
                        specs=d.get("specs", ""),
                        review_count=d.get("review_count", 0),
                        rating=d.get("rating", 0.0)
                    )
                    db.add(p)
                    db.flush()
                else:
                    p.title = d["title"] or p.title
                    p.brand = d["brand"]
                    p.product_url = d["product_url"]
                    p.image_url = d["image_url"]
                    p.review_count = d.get("review_count", p.review_count)
                    p.rating = d.get("rating", p.rating)
                    p.updated_at = now

                ph = PriceHistory(
                    product_id=p.id,
                    current_price=d.get("price", 0.0),
                    old_price=d.get("old_price"),
                    discount_percent=d.get("discount_percent"),
                    in_stock=d.get("in_stock", True),
                    snapshot_time=now
                )
                db.add(ph)

                rh = RatingHistory(
                    product_id=p.id,
                    rating=d.get("rating", 0.0),
                    review_count=d.get("review_count", 0),
                    snapshot_time=now
                )
                db.add(rh)

                saved += 1
            except Exception as e:
                logger.error(f"save_to_db error id={d.get('jumia_product_id')} err={e}")
        
        try:
            db.commit()
            logger.info(f"Saved {saved} products to database")
        except Exception as e:
            db.rollback()
            logger.error(f"db commit failed err={e}")
        
        return saved

    def scrape(self, num_pages: int, db: Session):
        total = 0
        for page in range(1, num_pages + 1):
            logger.info(f"Scraping page {page}/{num_pages}...")
            html = self.fetch_page(page)
            if not html:
                logger.warning(f"Skip page {page} (no html)")
                continue
            
            products = self.parse_products(html)
            logger.info(f"Page {page}: extracted {len(products)} phones")
            
            saved = self.save_to_db(products, db)
            total += saved
            logger.info(f"Page {page}: saved {saved} (total: {total})")
        
        logger.info(f"Scraping complete! Total phones saved: {total}")
        return total
