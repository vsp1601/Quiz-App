from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from models.database_models import Product
import random

router = APIRouter()

@router.get("/products/random", response_model=List[dict])
async def get_random_products(
    count: int = 20,
    gender: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get random products for user rating"""
    query = db.query(Product)
    
    if gender:
        query = query.filter(Product.gender == gender)
    if category:
        query = query.filter(Product.master_category == category)
    
    products = query.all()
    
    if len(products) < count:
        selected_products = products
    else:
        selected_products = random.sample(products, count)
    
    return [
        {
            "id": product.id,
            "name": product.product_display_name,
            "gender": product.gender,
            "category": product.master_category,
            "subcategory": product.sub_category,
            "color": product.base_colour,
            "season": product.season,
            "usage": product.usage,
            "image_url": f"/images/{product.id}.jpg"
        }
        for product in selected_products
    ]

@router.get("/products/{product_id}")
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get specific product details"""
    product = db.query(Product).filter(Product.id == product_id).first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {
        "id": product.id,
        "name": product.product_display_name,
        "gender": product.gender,
        "category": product.master_category,
        "subcategory": product.sub_category,
        "article_type": product.article_type,
        "color": product.base_colour,
        "season": product.season,
        "year": product.year,
        "usage": product.usage,
        "image_url": f"/images/{product.id}.jpg"
    }

@router.get("/products/")
async def get_products(
    skip: int = 0,
    limit: int = 100,
    gender: Optional[str] = None,
    category: Optional[str] = None,
    color: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get products with filtering options"""
    query = db.query(Product)
    
    if gender:
        query = query.filter(Product.gender == gender)
    if category:
        query = query.filter(Product.master_category == category)
    if color:
        query = query.filter(Product.base_colour == color)
    
    products = query.offset(skip).limit(limit).all()
    
    return [
        {
            "id": product.id,
            "name": product.product_display_name,
            "gender": product.gender,
            "category": product.master_category,
            "color": product.base_colour,
            "image_url": f"/images/{product.id}.jpg"
        }
        for product in products
    ]
