from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from config.settings import DATABASE_URL
from scraper.models import Product, PriceHistory

engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
s = Session()

subq = s.query(
    PriceHistory.product_id,
    func.max(PriceHistory.snapshot_time).label('latest')
).group_by(PriceHistory.product_id).subquery()

q = s.query(
    Product.brand,
    func.avg(PriceHistory.current_price).label('avg_price'),
    func.count(Product.id).label('count')
).join(PriceHistory, PriceHistory.product_id==Product.id).join(
    subq, (PriceHistory.product_id==subq.c.product_id) & (PriceHistory.snapshot_time==subq.c.latest)
).group_by(Product.brand).order_by(func.avg(PriceHistory.current_price).desc()).limit(20)

print('Top brands by avg price:')
for b in q:
    print(repr(b.brand), int(b.avg_price), 'count=', b.count)

q2 = s.query(Product.brand, func.count(Product.id).label('cnt')).group_by(Product.brand).order_by(func.count(Product.id).desc()).limit(20)
print('\nTop brands by count:')
for b in q2:
    print(repr(b.brand), 'count=', b.cnt)

s.close()
