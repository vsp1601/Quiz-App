from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import pandas as pd
from app.database import get_db, get_current_user
from models.database_models import User, Product, UserRating, RecommendationLog
from models.recommendation_engine import RecommendationEngine
from services.model_trainer import ModelTrainer

router = APIRouter()

@router.get("/recommendations")
async def get_recommendations(
    count: int = 20,
    gender: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get personalized recommendations for current user"""
    
    # Initialize recommendation engine
    rec_engine = RecommendationEngine()
    
    # Load products data
    products_query = db.query(Product)
    if gender:
        products_query = products_query.filter(Product.gender == gender)
    if category:
        products_query = products_query.filter(Product.master_category == category)
    
    products = products_query.all()
    products_df = pd.DataFrame([
        {
            'id': p.id,
            'gender': p.gender,
            'masterCategory': p.master_category,
            'subCategory': p.sub_category,
            'articleType': p.article_type,
            'baseColour': p.base_colour,
            'season': p.season,
            'year': p.year,
            'usage': p.usage,
            'productDisplayName': p.product_display_name,
            'color_features': p.color_features,
            'style_features': p.style_features
        }
        for p in products
    ])
    
    # Load user ratings
    ratings = db.query(UserRating).all()
    ratings_df = pd.DataFrame([
        {
            'user_id': r.user_id,
            'product_id': r.product_id,
            'rating': r.rating
        }
        for r in ratings
    ])
    
    # Check if user has enough ratings
    user_rating_count = len(ratings_df[ratings_df['user_id'] == current_user.id])
    if user_rating_count < 5:
        # Return popular items for new users
        return await get_popular_recommendations(count, gender, category, db)
    
    try:
        # Get personalized recommendations
        recommendations = rec_engine.get_recommendations(
            current_user.id, products_df, ratings_df, count
        )
        
        # Log recommendations
        for rec in recommendations:
            log_entry = RecommendationLog(
                user_id=current_user.id,
                product_id=rec['product_id'],
                score=rec['score'],
                reason=rec['explanation']
            )
            db.add(log_entry)
        
        db.commit()
        
        return {
            "recommendations": recommendations,
            "user_rating_count": user_rating_count,
            "recommendation_type": "personalized"
        }
        
    except ValueError as e:
        # Fallback to popular recommendations if model not available
        return await get_popular_recommendations(count, gender, category, db)

async def get_popular_recommendations(
    count: int,
    gender: Optional[str],
    category: Optional[str],
    db: Session
):
    """Get popular items based on average ratings"""
    
    # Get products with their average ratings
    query = """
    SELECT p.*, COALESCE(AVG(ur.rating), 0) as avg_rating, COUNT(ur.rating) as rating_count
    FROM products p
    LEFT JOIN user_ratings ur ON p.id = ur.product_id
    """
    
    conditions = []
    if gender:
        conditions.append(f"p.gender = '{gender}'")
    if category:
        conditions.append(f"p.master_category = '{category}'")
    
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    
    query += """
    GROUP BY p.id
    ORDER BY avg_rating DESC, rating_count DESC
    LIMIT {}
    """.format(count)
    
    result = db.execute(query).fetchall()
    
    recommendations = [
        {
            'product_id': row.id,
            'score': row.avg_rating,
            'explanation': f"Popular item with {row.rating_count} ratings",
            'product_name': row.product_display_name,
            'image_path': f"{row.id}.jpg"
        }
        for row in result
    ]
    
    return {
        "recommendations": recommendations,
        "recommendation_type": "popular"
    }

@router.post("/retrain-model")
async def retrain_model(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Trigger model retraining (admin only)"""
    # Add admin check here if needed
    
    background_tasks.add_task(train_model_task, db)
    return {"message": "Model retraining started"}

def train_model_task(db: Session):
    """Background task to retrain the model"""
    trainer = ModelTrainer()
    trainer.retrain_model(db)