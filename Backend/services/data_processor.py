import pandas as pd
import json
import os
from typing import Dict, List
from app.config import settings
from services.feature_extractor import FeatureExtractor

class DataProcessor:
    def __init__(self):
        self.feature_extractor = FeatureExtractor()
    
    def load_dataset(self, csv_path: str) -> pd.DataFrame:
        """Load and validate the fashion dataset"""
        try:
            df = pd.read_csv(csv_path)
            
            # Validate required columns
            required_cols = ['id', 'gender', 'masterCategory', 'subCategory', 
                           'articleType', 'baseColour', 'season', 'year', 
                           'usage', 'productDisplayName']
            
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                raise ValueError(f"Missing required columns: {missing_cols}")
            
            return df
            
        except Exception as e:
            raise ValueError(f"Error loading dataset: {e}")
    
    def process_and_store_features(self, products_df: pd.DataFrame) -> pd.DataFrame:
        """Process and extract features for all products"""
        processed_products = products_df.copy()
        
        # Initialize feature columns
        processed_products['color_features'] = None
        processed_products['style_features'] = None
        
        for idx, product in products_df.iterrows():
            print(f"Processing product {product['id']} ({idx+1}/{len(products_df)})")
            
            # Extract features
            product_dict = product.to_dict()
            features = self.feature_extractor.process_product_features(
                product['id'], product_dict
            )
            
            # Store as JSON strings
            processed_products.at[idx, 'color_features'] = json.dumps(
                features['color_features']
            )
            processed_products.at[idx, 'style_features'] = json.dumps(
                features['style_features']
            )
        
        return processed_products
    
    def create_sample_ratings(self, products_df: pd.DataFrame, num_users: int = 50, 
                            ratings_per_user: int = 30) -> pd.DataFrame:
        """Create sample user ratings for testing (remove this in production)"""
        import random
        
        ratings_data = []
        
        for user_id in range(1, num_users + 1):
            # Sample random products for this user
            sampled_products = products_df.sample(n=min(ratings_per_user, len(products_df)))
            
            for _, product in sampled_products.iterrows():
                # Create somewhat realistic ratings based on product characteristics
                base_rating = random.uniform(0.3, 0.8)
                
                # Adjust based on gender preference (simulate user preferences)
                if user_id % 2 == 0:  # Even users prefer women's items
                    if product['gender'] == 'Women':
                        base_rating += 0.2
                else:  # Odd users prefer men's items
                    if product['gender'] == 'Men':
                        base_rating += 0.2
                
                # Clip to valid range
                rating = max(0.0, min(1.0, base_rating))
                
                ratings_data.append({
                    'user_id': user_id,
                    'product_id': product['id'],
                    'rating': rating
                })
        
        return pd.DataFrame(ratings_data)
    
    def validate_images(self, products_df: pd.DataFrame) -> Dict:
        """Validate that images exist for products"""
        missing_images = []
        existing_images = []
        
        for product_id in products_df['id']:
            image_path = os.path.join(settings.IMAGES_PATH, f"{product_id}.jpg")
            if os.path.exists(image_path):
                existing_images.append(product_id)
            else:
                missing_images.append(product_id)
        
        return {
            'total_products': len(products_df),
            'existing_images': len(existing_images),
            'missing_images': len(missing_images),
            'missing_image_ids': missing_images[:10]  # First 10 for debugging
        }