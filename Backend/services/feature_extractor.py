import cv2
import numpy as np
from PIL import Image
import json
from typing import Dict, List, Tuple
import os
from app.config import settings

class FeatureExtractor:
    def __init__(self):
        self.color_ranges = {
            'red': ([0, 50, 50], [10, 255, 255]),
            'orange': ([11, 50, 50], [25, 255, 255]),
            'yellow': ([26, 50, 50], [35, 255, 255]),
            'green': ([36, 50, 50], [85, 255, 255]),
            'blue': ([86, 50, 50], [125, 255, 255]),
            'purple': ([126, 50, 50], [145, 255, 255]),
            'pink': ([146, 50, 50], [170, 255, 255]),
            'black': ([0, 0, 0], [180, 255, 30]),
            'white': ([0, 0, 200], [180, 30, 255]),
            'grey': ([0, 0, 50], [180, 30, 200])
        }
    
    def extract_color_features(self, image_path: str) -> Dict:
        """Extract color-based features from image"""
        try:
            image = cv2.imread(image_path)
            if image is None:
                return {}
            
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            color_percentages = {}
            total_pixels = image.shape[0] * image.shape[1]
            
            for color_name, (lower, upper) in self.color_ranges.items():
                lower = np.array(lower)
                upper = np.array(upper)
                mask = cv2.inRange(hsv, lower, upper)
                percentage = np.count_nonzero(mask) / total_pixels
                color_percentages[color_name] = round(percentage, 3)
            
            # Get dominant colors
            dominant_colors = sorted(color_percentages.items(), 
                                   key=lambda x: x[1], reverse=True)[:3]
            
            return {
                'color_percentages': color_percentages,
                'dominant_colors': [color[0] for color in dominant_colors],
                'dominant_color_percentages': [color[1] for color in dominant_colors]
            }
        except Exception as e:
            print(f"Error extracting color features: {e}")
            return {}
    
    def extract_style_features(self, product_data: Dict) -> Dict:
        """Extract style features from product metadata"""
        features = {}
        
        # Category-based features
        features['is_formal'] = 1 if 'formal' in product_data.get('usage', '').lower() else 0
        features['is_casual'] = 1 if 'casual' in product_data.get('usage', '').lower() else 0
        features['is_sports'] = 1 if any(word in product_data.get('usage', '').lower() 
                                        for word in ['sports', 'gym', 'running']) else 0
        
        # Season features
        season = product_data.get('season', '').lower()
        features['is_summer'] = 1 if season == 'summer' else 0
        features['is_winter'] = 1 if season == 'winter' else 0
        features['is_monsoon'] = 1 if season == 'monsoon' else 0
        
        # Category encoding
        master_cat = product_data.get('masterCategory', '').lower()
        features['is_apparel'] = 1 if master_cat == 'apparel' else 0
        features['is_accessories'] = 1 if master_cat == 'accessories' else 0
        features['is_footwear'] = 1 if master_cat == 'footwear' else 0
        
        return features
    
    def process_product_features(self, product_id: int, product_data: Dict) -> Dict:
        """Process and combine all features for a product"""
        image_path = os.path.join(settings.IMAGES_PATH, f"{product_id}.jpg")
        
        # Extract features
        color_features = self.extract_color_features(image_path)
        style_features = self.extract_style_features(product_data)
        
        return {
            'color_features': color_features,
            'style_features': style_features,
            'processed_at': datetime.utcnow().isoformat()
        }