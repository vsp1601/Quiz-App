#!/usr/bin/env python3
import os
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

# SQLite database (no PostgreSQL required)
DATABASE_URL = "sqlite:///./fashion_db.sqlite"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    gender = Column(String)
    master_category = Column(String)
    sub_category = Column(String)
    article_type = Column(String)
    base_colour = Column(String)
    season = Column(String)
    year = Column(Integer)
    usage = Column(String)
    product_display_name = Column(String)
    image_path = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

def main():
    print("Fashion Data Loader (SQLite)")
    print("=" * 40)
    
    # Find dataset
    dataset_paths = [
        "Dataset.xlsx", 
        "data/raw/Dataset.xlsx",
        "fashion_dataset.csv"
    ]
    
    dataset_path = None
    for path in dataset_paths:
        if os.path.exists(path):
            dataset_path = path
            break
    
    if not dataset_path:
        print("❌ Dataset not found!")
        print("Place your Dataset.xlsx file in one of these locations:")
        for path in dataset_paths:
            print(f"  - {path}")
        return
    
    print(f"✓ Found dataset: {dataset_path}")
    
    # Load dataset
    try:
        if dataset_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(dataset_path)
        else:
            df = pd.read_csv(dataset_path)
        print(f"✓ Loaded {len(df)} products")
        print(f"✓ Columns: {list(df.columns)}")
    except Exception as e:
        print(f"❌ Error loading dataset: {e}")
        return
    
    # Check images
    images_dir = "./images"
    if not os.path.exists(images_dir):
        print(f"❌ Images directory not found: {images_dir}")
        return
    
    image_files = [f for f in os.listdir(images_dir) if f.endswith('.jpg')]
    print(f"✓ Found {len(image_files)} image files")
    
    # Create database and tables
    try:
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables created")
    except Exception as e:
        print(f"❌ Database error: {e}")
        return
    
    # Load data
    db = SessionLocal()
    try:
        products_inserted = 0
        products_skipped = 0
        
        for _, row in df.iterrows():
            try:
                # Check if image exists
                image_path = f"./images/{row['id']}.jpg"
                if not os.path.exists(image_path):
                    products_skipped += 1
                    continue
                
                # Check if product already exists
                existing = db.query(Product).filter(Product.id == row['id']).first()
                if existing:
                    products_skipped += 1
                    continue
                
                # Create product
                product = Product(
                    id=int(row['id']),
                    gender=str(row['gender']) if pd.notna(row['gender']) else '',
                    master_category=str(row['masterCategory']) if pd.notna(row['masterCategory']) else '',
                    sub_category=str(row['subCategory']) if pd.notna(row['subCategory']) else '',
                    article_type=str(row['articleType']) if pd.notna(row['articleType']) else '',
                    base_colour=str(row['baseColour']) if pd.notna(row['baseColour']) else '',
                    season=str(row['season']) if pd.notna(row['season']) else '',
                    year=int(row['year']) if pd.notna(row['year']) else None,
                    usage=str(row['usage']) if pd.notna(row['usage']) else '',
                    product_display_name=str(row['productDisplayName']) if pd.notna(row['productDisplayName']) else '',
                    image_path=f"{row['id']}.jpg"
                )
                
                db.add(product)
                products_inserted += 1
                
                if products_inserted % 50 == 0:
                    db.commit()
                    print(f"  Processed {products_inserted} products...")
                    
            except Exception as e:
                print(f"  Error with product {row['id']}: {e}")
                continue
        
        # Final commit
        db.commit()
        
        print(f"\n✓ SUCCESS!")
        print(f"  Inserted: {products_inserted} products")
        print(f"  Skipped: {products_skipped} products")
        print(f"  Database: fashion_db.sqlite")
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()