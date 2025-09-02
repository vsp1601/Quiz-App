import pandas as pd
from sqlalchemy.orm import Session
from models.database_models import Product, UserRating
from models.recommendation_engine import RecommendationEngine
from services.data_processor import DataProcessor
import logging

logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self):
        self.rec_engine = RecommendationEngine()
        self.data_processor = DataProcessor()
    
    def retrain_model(self, db: Session):
        """Retrain the recommendation model with latest data"""
        try:
            logger.info("Starting model retraining...")
            
            # Load products data
            products = db.query(Product).all()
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
            
            # Load ratings data
            ratings = db.query(UserRating).all()
            ratings_df = pd.DataFrame([
                {
                    'user_id': r.user_id,
                    'product_id': r.product_id,
                    'rating': r.rating
                }
                for r in ratings
            ])
            
            # Train model
            training_result = self.rec_engine.train_model(products_df, ratings_df)
            
            if 'error' in training_result:
                logger.error(f"Model training failed: {training_result['error']}")
            else:
                logger.info(f"Model trained successfully. Accuracy: {training_result['accuracy']:.3f}")
            
            return training_result
            
        except Exception as e:
            logger.error(f"Error during model retraining: {e}")
            return {"error": str(e)}