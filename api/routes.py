from fastapi import APIRouter,HTTPException,Query,BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func,desc
from scraper.db_init import init_db,get_db_session
from scraper.models import Product,PriceHistory,RatingHistory
from scraper.jumia_scraper import JumiaScraper
from config.settings import PAGES_TO_SCRAPE
import logging
from datetime import datetime


logger=logging.getLogger("routes")
router=APIRouter(prefix="/api",tags=["products"])

engine=init_db()


# ============================================
# SCHEMAS
# ============================================

class ProductResponse(BaseModel):
    id:int
    title:str
    brand:str
    review_count:int
    rating:float
    class Config:
        from_attributes=True


class PriceHistoryResponse(BaseModel):
    current_price:float
    old_price:float
    discount_percent:float
    in_stock:bool
    snapshot_time:datetime
    class Config:
        from_attributes=True


class TrendingProductResponse(BaseModel):
    id:int
    title:str
    brand:str
    rating:float
    review_count:int
    current_price:float
    class Config:
        from_attributes=True


# ============================================
# HELPER FUNCTIONS
# ============================================

def get_latest_price(db,product_id:int):
    """Get the latest price snapshot for a product"""
    return (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id==product_id)
        .order_by(PriceHistory.snapshot_time.desc())
        .first()
    )


# ============================================
# ENDPOINTS
# ============================================

@router.get("/products",response_model=list[ProductResponse])
def get_products(limit:int=20,offset:int=0):
    """Get all products with pagination"""
    db=get_db_session(engine)
    try:
        products=db.query(Product).limit(limit).offset(offset).all()
        return products
    finally:
        db.close()


@router.get("/products/{product_id}",response_model=ProductResponse)
def get_product(product_id:int):
    """Get a specific product by ID"""
    db=get_db_session(engine)
    try:
        product=db.query(Product).filter(Product.id==product_id).first()
        if not product:
            raise HTTPException(status_code=404,detail="Product not found")
        return product
    finally:
        db.close()


@router.get("/products/trending",response_model=list[TrendingProductResponse])
def get_trending_products(limit:int=Query(10,le=50)):
    """Get trending products by review count"""
    db=get_db_session(engine)
    try:
        products=(
            db.query(Product)
            .order_by(Product.review_count.desc())
            .limit(limit)
            .all()
        )
        out=[]
        for p in products:
            latest=get_latest_price(db,p.id)
            out.append({
                "id":p.id,
                "title":p.title,
                "brand":p.brand,
                "rating":p.rating,
                "review_count":p.review_count,
                "current_price":latest.current_price if latest else 0.0,
            })
        return out
    finally:
        db.close()


@router.get("/products/deals",response_model=list[TrendingProductResponse])
def get_best_deals(limit:int=Query(10,le=50)):
    """Get products with best discounts"""
    db=get_db_session(engine)
    try:
        products=db.query(Product).all()
        scored=[]
        for p in products:
            latest=get_latest_price(db,p.id)
            if not latest:
                continue
            if latest.discount_percent and latest.discount_percent>0:
                scored.append((latest.discount_percent,p,latest))
        scored.sort(key=lambda x:x[0],reverse=True)
        scored=scored[:limit]
        return [
            {
                "id":p.id,
                "title":p.title,
                "brand":p.brand,
                "rating":p.rating,
                "review_count":p.review_count,
                "current_price":latest.current_price,
            }
            for (_,p,latest) in scored
        ]
    finally:
        db.close()


@router.get("/search",response_model=list[ProductResponse])
def search_products(q:str=Query(...,min_length=2),brand:str|None=None,limit:int=Query(20,le=100)):
    """Search products by title and/or brand"""
    db=get_db_session(engine)
    try:
        query=db.query(Product).filter(Product.title.ilike(f"%{q}%"))
        if brand:
            query=query.filter(Product.brand.ilike(f"%{brand}%"))
        return query.limit(limit).all()
    finally:
        db.close()


@router.get("/price-history/{product_id}",response_model=list[PriceHistoryResponse])
def get_price_history(product_id:int,limit:int=Query(50,le=300)):
    """Get price history for a specific product"""
    db=get_db_session(engine)
    try:
        history=(
            db.query(PriceHistory)
            .filter(PriceHistory.product_id==product_id)
            .order_by(PriceHistory.snapshot_time.desc())
            .limit(limit)
            .all()
        )
        if not history:
            raise HTTPException(status_code=404,detail="Price history not found")
        return history
    finally:
        db.close()


@router.get("/stats")
def get_stats():
    """Get overall statistics"""
    db=get_db_session(engine)
    try:
        from datetime import datetime,timedelta
        
        total_products=db.query(func.count(Product.id)).scalar()
        avg_rating=db.query(func.avg(Product.rating)).scalar()
        brands=db.query(func.count(func.distinct(Product.brand))).scalar()
        
        # Prix moyen = moyenne du dernier snapshot de chaque produit
        subquery=db.query(
            PriceHistory.product_id,
            func.max(PriceHistory.snapshot_time).label("latest")
        ).group_by(PriceHistory.product_id).subquery()
        
        avg_price=db.query(func.avg(PriceHistory.current_price)).join(
            subquery,
            (PriceHistory.product_id==subquery.c.product_id) & 
            (PriceHistory.snapshot_time==subquery.c.latest)
        ).scalar()
        
        return {
            "total_products":total_products or 0,
            "unique_brands":brands or 0,
            "avg_rating":float(avg_rating) if avg_rating else 0.0,
            "avg_price":float(avg_price) if avg_price else 0.0
        }
    finally:
        db.close()


@router.get("/brands",response_model=list[dict])
def get_brands():
    """Get all brands with statistics"""
    db=get_db_session(engine)
    try:
        brands=db.query(
            Product.brand,
            func.count(Product.id).label("count"),
            func.avg(Product.rating).label("avg_rating")
        ).group_by(Product.brand).order_by(func.count(Product.id).desc()).all()
        return [
            {
                "brand":b[0],
                "count":b[1],
                "avg_rating":float(b[2]) if b[2] else 0.0
            }
            for b in brands
        ]
    finally:
        db.close()


@router.get("/price-history-daily")
def get_price_history_daily():
    """Get daily average price history"""
    db=get_db_session(engine)
    try:
        query=db.query(
            func.date(PriceHistory.snapshot_time).label("date"),
            func.avg(PriceHistory.current_price).label("avg_price"),
            func.count(PriceHistory.id).label("count")
        ).group_by(func.date(PriceHistory.snapshot_time)).order_by(func.date(PriceHistory.snapshot_time)).all()
        
        return [
            {
                "date":str(row[0]),
                "avg_price":float(row[1]) if row[1] else 0.0,
                "count":row[2]
            }
            for row in query
        ]
    finally:
        db.close()


@router.get("/price-stats-by-brand")
def get_price_stats_by_brand():
    """Get price statistics grouped by brand"""
    db=get_db_session(engine)
    try:
        query=db.query(
            Product.brand,
            func.avg(PriceHistory.current_price).label("avg_price"),
            func.min(PriceHistory.current_price).label("min_price"),
            func.max(PriceHistory.current_price).label("max_price"),
            func.count(Product.id).label("count")
        ).join(PriceHistory).group_by(Product.brand).order_by(func.count(Product.id).desc()).all()
        
        return [
            {
                "brand":row[0],
                "avg_price":float(row[1]) if row[1] else 0.0,
                "min_price":float(row[2]) if row[2] else 0.0,
                "max_price":float(row[3]) if row[3] else 0.0,
                "count":row[4]
            }
            for row in query
        ]
    finally:
        db.close()


@router.get("/deals-count")
def get_deals_count():
    """Count unique products with discounts"""
    db=get_db_session(engine)
    try:
        count=db.query(func.count(func.distinct(PriceHistory.product_id))).filter(PriceHistory.discount_percent>0).scalar()
        return {"deals_count":count or 0}
    finally:
        db.close()


@router.get("/products-with-prices")
def get_products_with_prices(limit:int=Query(200,le=500)):
    """Get products with their latest prices"""
    db=get_db_session(engine)
    try:
        products=db.query(Product).limit(limit).all()
        result=[]
        for p in products:
            latest=get_latest_price(db,p.id)
            result.append({
                "id": p.id,
                "title": p.title,
                "brand": p.brand,
                "product_url": p.product_url,
                "image_url": p.image_url,
                "review_count": p.review_count,
                "rating": p.rating,
                "current_price": latest.current_price if latest else 0.0,
                "old_price": latest.old_price if latest else None,
                "discount_percent": latest.discount_percent if latest else None,
                "in_stock": latest.in_stock if latest else True,
            })
        return result
    finally:
        db.close()


@router.get("/top-expensive")
def get_top_expensive_v1(limit:int=Query(5,le=20)):
    """Get the most expensive products (deprecated duplicate)"""
    db=get_db_session(engine)
    try:
        subquery=db.query(
            PriceHistory.product_id,
            func.max(PriceHistory.snapshot_time).label("latest")
        ).group_by(PriceHistory.product_id).subquery()
        
        products=db.query(
            Product.id,
            Product.title,
            Product.brand,
            Product.product_url,
            PriceHistory.current_price
        ).join(
            subquery,
            (PriceHistory.product_id==subquery.c.product_id) & 
            (PriceHistory.snapshot_time==subquery.c.latest)
        ).join(Product).order_by(PriceHistory.current_price.desc()).limit(limit).all()
        
        return [
            {
                "id":p[0],
                "title":p[1],
                "brand":p[2],
                "product_url":p[3],
                "price":float(p[4]) if p[4] else 0.0
            }
            for p in products
        ]
    finally:
        db.close()


@router.post("/scrape-now")
def trigger_scrape_now(background_tasks:BackgroundTasks):
    """Trigger a manual scrape job"""
    logger.info("Manual scrape triggered via API")
    def run_scrape():
        db=None
        try:
            db=get_db_session(engine)
            scraper=JumiaScraper()
            total=scraper.scrape(num_pages=PAGES_TO_SCRAPE,db=db)
            logger.info(f"Manual scrape completed: {total} products")
        except Exception as e:
            logger.error(f"Manual scrape failed: {e}")
        finally:
            if db:
                db.close()
    background_tasks.add_task(run_scrape)
    return {"status":"scraping","message":"Scrape job started in background"}
@router.get("/price-range-today")
def get_price_range_today():
    """Get min and max prices for today (excluding 0 prices)"""
    db=get_db_session(engine)
    try:
        # Prix min et max du dernier snapshot de chaque produit (prix > 0 seulement)
        subquery=db.query(
            PriceHistory.product_id,
            func.max(PriceHistory.snapshot_time).label("latest")
        ).group_by(PriceHistory.product_id).subquery()
        
        # Filter: current_price > 0
        min_price=db.query(func.min(PriceHistory.current_price)).join(
            subquery,
            (PriceHistory.product_id==subquery.c.product_id) & 
            (PriceHistory.snapshot_time==subquery.c.latest)
        ).filter(PriceHistory.current_price > 0).scalar()
        
        max_price=db.query(func.max(PriceHistory.current_price)).join(
            subquery,
            (PriceHistory.product_id==subquery.c.product_id) & 
            (PriceHistory.snapshot_time==subquery.c.latest)
        ).filter(PriceHistory.current_price > 0).scalar()
        
        return {
            "min_price":float(min_price) if min_price else 0.0,
            "max_price":float(max_price) if max_price else 0.0
        }
    finally:
        db.close()


def _extract_title_from_url(url: str) -> str:
    """Extract product name from Jumia URL"""
    import re
    if not url or '/customer/account/login' in url:
        return None
    try:
        # Get last segment before .html
        slug = url.split('/')[-1].split('.html')[0]
        # Remove trailing product ID (numbers at end)
        slug = re.sub(r'-\d{6,}$', '', slug)
        # Replace dashes with spaces
        name = slug.replace('-', ' ')
        # Capitalize words
        name = ' '.join(word.capitalize() for word in name.split())
        return name if name else None
    except:
        return None


@router.get("/top-expensive")
def get_top_expensive(limit:int=Query(5,le=20)):
    """Get the most expensive products"""
    db=get_db_session(engine)
    try:
        # Top produits les plus chers (dernier snapshot)
        subquery=db.query(
            PriceHistory.product_id,
            func.max(PriceHistory.snapshot_time).label("latest")
        ).group_by(PriceHistory.product_id).subquery()
        
        products=db.query(
            Product.id,
            Product.title,
            Product.brand,
            Product.product_url,
            PriceHistory.current_price
        ).join(
            subquery,
            (PriceHistory.product_id==subquery.c.product_id) & 
            (PriceHistory.snapshot_time==subquery.c.latest)
        ).join(Product).order_by(PriceHistory.current_price.desc()).limit(limit).all()
        
        result = []
        for p in products:
            title = p[1]
            product_url = p[3]
            brand = p[2]
            # Si title est N/A ou vide, essayer d'extraire depuis l'URL
            if not title or title == 'N/A':
                extracted = _extract_title_from_url(product_url)
                title = extracted if extracted else f"{brand} Premium"
            result.append({
                "id": p[0],
                "title": title,
                "brand": brand,
                "product_url": product_url,
                "price": float(p[4]) if p[4] else 0.0
            })
        return result
    finally:
        db.close()

# ============ CHATBOT ENDPOINTS ============

from pydantic import BaseModel
from services.chatbot import get_chatbot

class ChatMessage(BaseModel):
    message: str

@router.post("/chat")
def chat(data: ChatMessage):
    """Endpoint pour le chatbot Groq"""
    try:
        if not data.message or len(data.message.strip()) == 0:
            raise HTTPException(status_code=400, detail="Message vide")
        
        chatbot = get_chatbot()
        response = chatbot.chat(data.message)
        
        return {
            "status": "success",
            "message": response
        }
    except Exception as e:
        logger.error(f"Erreur chat: {e}")
        return {
            "status": "error",
            "message": str(e)
        }

@router.post("/chat/clear")
def clear_chat():
    """Réinitialise la conversation"""
    try:
        chatbot = get_chatbot()
        chatbot.clear_history()
        return {
            "status": "success",
            "message": "Conversation réinitialisée"
        }
    except Exception as e:
        logger.error(f"Erreur clear chat: {e}")
        return {
            "status": "error",
            "message": str(e)
        }
# ============ DASHBOARD CONTEXT FOR CHATBOT ============

@router.get("/dashboard-context")
def get_dashboard_context():
    """Fournit le contexte du dashboard pour le chatbot"""
    db = get_db_session(engine)
    try:
        # Stats générales
        total_products = db.query(func.count(Product.id)).scalar() or 0
        avg_rating = db.query(func.avg(Product.rating)).scalar() or 0
        unique_brands = db.query(func.count(func.distinct(Product.brand))).scalar() or 0
        
        # Prix
        subquery = db.query(
            PriceHistory.product_id,
            func.max(PriceHistory.snapshot_time).label("latest")
        ).group_by(PriceHistory.product_id).subquery()
        
        avg_price = db.query(func.avg(PriceHistory.current_price)).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) & 
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).filter(PriceHistory.current_price > 0).scalar() or 0
        
        min_price = db.query(func.min(PriceHistory.current_price)).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) & 
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).filter(PriceHistory.current_price > 0).scalar() or 0
        
        max_price = db.query(func.max(PriceHistory.current_price)).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) & 
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).filter(PriceHistory.current_price > 0).scalar() or 0
        
        # Top 5 téléphones les plus chers
        top_expensive = db.query(
            Product.id,
            Product.title,
            Product.brand,
            Product.product_url,
            PriceHistory.current_price
        ).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) & 
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).join(Product).order_by(PriceHistory.current_price.desc()).limit(5).all()
        
        # Top marques
        top_brands = db.query(
            Product.brand,
            func.count(Product.id).label("count"),
            func.avg(Product.rating).label("avg_rating")
        ).group_by(Product.brand).order_by(func.count(Product.id).desc()).limit(5).all()
        
        # Meilleurs deals
        deals = db.query(
            Product.id,
            Product.title,
            Product.brand,
            PriceHistory.current_price,
            PriceHistory.discount_percent
        ).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) & 
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).join(Product).filter(PriceHistory.discount_percent > 10).order_by(
            PriceHistory.discount_percent.desc()
        ).limit(5).all()

        # --- Price distribution (bins) ---
        prices_q = db.query(PriceHistory.current_price).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) &
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).all()
        prices = [float(p[0]) for p in prices_q if p and p[0] is not None]
        price_bins = []
        if prices:
            bin_count = 10
            pmin = min(prices)
            pmax = max(prices)
            prange = max(1.0, pmax - pmin)
            bin_size = prange / bin_count
            counts = [0] * bin_count
            for p in prices:
                idx = int((p - pmin) // bin_size)
                if idx < 0:
                    idx = 0
                if idx >= bin_count:
                    idx = bin_count - 1
                counts[idx] += 1
            for i in range(bin_count):
                start = pmin + i * bin_size
                end = start + bin_size
                price_bins.append({
                    "start": float(round(start, 2)),
                    "end": float(round(end, 2)),
                    "count": counts[i]
                })

        # --- Price stats by brand (avg price) ---
        price_by_brand_q = db.query(
            Product.brand,
            func.avg(PriceHistory.current_price).label("avg_price")
        ).join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id) &
            (PriceHistory.snapshot_time == subquery.c.latest)
        ).join(Product).group_by(Product.brand).order_by(func.avg(PriceHistory.current_price).desc()).limit(8).all()
        price_by_brand = [
            {"brand": b[0], "avg_price": float(b[1]) if b[1] else 0.0}
            for b in price_by_brand_q
        ]
        
        # Build top_expensive with proper titles
        top_expensive_list = []
        for p in top_expensive:
            title = p[1]
            product_url = p[3]
            brand = p[2]
            if not title or title == 'N/A':
                extracted = _extract_title_from_url(product_url)
                title = extracted if extracted else f"{brand} Premium"
            top_expensive_list.append({
                "title": title,
                "brand": brand,
                "price": float(p[4]) if p[4] else 0.0
            })
        
        return {
            "total_products": total_products,
            "avg_rating": float(avg_rating),
            "unique_brands": unique_brands,
            "avg_price": float(avg_price),
            "min_price": float(min_price),
            "max_price": float(max_price),
            "price_bins": price_bins,
            "price_by_brand": price_by_brand,
            "top_brands": [
                {
                    "brand": b[0],
                    "count": b[1],
                    "avg_rating": float(b[2]) if b[2] else 0
                }
                for b in top_brands
            ],
            "best_deals": [
                {
                    "title": d[1],
                    "brand": d[2],
                    "price": float(d[3]),
                    "discount": float(d[4]) if d[4] else 0
                }
                for d in deals
            ],
            "top_expensive": top_expensive_list
        }
    finally:
        db.close()

