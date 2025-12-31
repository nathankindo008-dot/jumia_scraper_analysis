from datetime import datetime
from sqlalchemy import Column,Integer,String,Float,DateTime,Text,ForeignKey,Boolean
from sqlalchemy.orm import declarative_base,relationship

Base=declarative_base()

class Product(Base):
    __tablename__="products"
    id=Column(Integer,primary_key=True,index=True)
    jumia_product_id=Column(String(255),unique=True,index=True,nullable=False)
    title=Column(String(500),nullable=False)
    brand=Column(String(100),index=True,nullable=True)
    product_url=Column(String(500),nullable=True)
    image_url=Column(String(500),nullable=True)
    specs=Column(Text,nullable=True)
    review_count=Column(Integer,default=0)
    rating=Column(Float,default=0.0)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)
    price_histories=relationship("PriceHistory",back_populates="product",cascade="all,delete-orphan")
    rating_histories=relationship("RatingHistory",back_populates="product",cascade="all,delete-orphan")

class PriceHistory(Base):
    __tablename__="price_history"
    id=Column(Integer,primary_key=True,index=True)
    product_id=Column(Integer,ForeignKey("products.id"),index=True,nullable=False)
    current_price=Column(Float,nullable=False)
    old_price=Column(Float,nullable=True)
    discount_percent=Column(Float,nullable=True)
    in_stock=Column(Boolean,default=True)
    snapshot_time=Column(DateTime,default=datetime.utcnow,index=True)
    product=relationship("Product",back_populates="price_histories")

class RatingHistory(Base):
    __tablename__="rating_history"
    id=Column(Integer,primary_key=True,index=True)
    product_id=Column(Integer,ForeignKey("products.id"),index=True,nullable=False)
    rating=Column(Float,nullable=False,default=0.0)
    review_count=Column(Integer,default=0)
    snapshot_time=Column(DateTime,default=datetime.utcnow,index=True)
    product=relationship("Product",back_populates="rating_histories")
