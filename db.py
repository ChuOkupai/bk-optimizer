"""
Database module for Burger King Loyalty Rewards Optimizer.
Manages SQLite storage for:
- Loyalty rewards (crowns, name, category, tier)
- Nutritional data (calories, proteins, fats, saturated fats, carbs, sugars, salt, etc.)
- Pricing catalog (standalone price, regular menu price, king size / XL menu price)
- Computed optimization metrics and multi-profile scores.
"""

import sqlite3
from typing import Dict, List, Any, Optional

DB_FILE = "bk_optimizer.db"

def get_connection(db_path: str = DB_FILE) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: str = DB_FILE) -> None:
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Table: rewards
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS rewards (
        reward_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT,
        crowns INTEGER NOT NULL,
        product_id TEXT,
        plu TEXT,
        standalone_price REAL,
        menu_price REAL,
        menu_xl_price REAL,
        description TEXT,
        image_url TEXT
    )
    """)

    # Table: nutrition
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS nutrition (
        product_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        weight_g REAL,
        energy_kcal REAL,
        energy_kj REAL,
        proteins_g REAL,
        carbohydrates_g REAL,
        sugars_g REAL,
        fats_g REAL,
        saturated_fats_g REAL,
        salt_g REAL,
        sodium_mg REAL,
        fiber_g REAL,
        nutriscore TEXT
    )
    """)

    # Table: catalog_items (to store full restaurant menu prices)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS catalog_items (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT,
        item_type TEXT, -- 'PRODUCT' or 'MENU'
        price REAL,
        price_xl REAL,
        plu TEXT,
        image_url TEXT
    )
    """)

    # Table: computed_rankings
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS computed_rankings (
        reward_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT,
        crowns INTEGER NOT NULL,
        tier INTEGER NOT NULL,
        standalone_price REAL,
        menu_price REAL,
        menu_xl_price REAL,
        -- Nutrition
        energy_kcal REAL,
        proteins_g REAL,
        fats_g REAL,
        saturated_fats_g REAL,
        carbohydrates_g REAL,
        sugars_g REAL,
        salt_g REAL,
        -- Financial Ratios
        euro_per_crown_solo REAL,
        euro_per_crown_menu REAL,
        euro_per_crown_menu_xl REAL,
        crowns_per_euro_solo REAL,
        -- Calorie Ratios
        kcal_per_crown REAL,
        kcal_per_euro_solo REAL,
        -- Protein Ratios
        protein_per_crown REAL,
        protein_per_euro_solo REAL,
        protein_density_pct REAL, -- (protein_g * 4 / kcal) * 100
        -- Health & Penalty Metrics
        bad_nutrients_g REAL, -- sat_fat + sugar + salt
        bad_nutrients_per_crown REAL,
        health_ratio REAL, -- protein / (bad_nutrients + 0.1)
        -- Multi-profile Scores (0-100 normalized)
        score_financial REAL,
        score_energy REAL,
        score_muscle REAL,
        score_health REAL,
        score_composite REAL,
        FOREIGN KEY (reward_id) REFERENCES rewards(reward_id)
    )
    """)

    conn.commit()
    conn.close()

def save_reward(reward_data: Dict[str, Any], db_path: str = DB_FILE) -> None:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO rewards (
        reward_id, name, category, crowns, product_id, plu,
        standalone_price, menu_price, menu_xl_price, description, image_url
    ) VALUES (
        :reward_id, :name, :category, :crowns, :product_id, :plu,
        :standalone_price, :menu_price, :menu_xl_price, :description, :image_url
    )
    """, reward_data)
    conn.commit()
    conn.close()

def save_nutrition(nutrition_data: Dict[str, Any], db_path: str = DB_FILE) -> None:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO nutrition (
        product_id, name, weight_g, energy_kcal, energy_kj,
        proteins_g, carbohydrates_g, sugars_g, fats_g, saturated_fats_g,
        salt_g, sodium_mg, fiber_g, nutriscore
    ) VALUES (
        :product_id, :name, :weight_g, :energy_kcal, :energy_kj,
        :proteins_g, :carbohydrates_g, :sugars_g, :fats_g, :saturated_fats_g,
        :salt_g, :sodium_mg, :fiber_g, :nutriscore
    )
    """, nutrition_data)
    conn.commit()
    conn.close()

def save_catalog_items(items: List[Dict[str, Any]], db_path: str = DB_FILE) -> None:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    for item in items:
        cursor.execute("""
        INSERT OR REPLACE INTO catalog_items (
            id, name, category, item_type, price, price_xl, plu, image_url
        ) VALUES (
            :id, :name, :category, :item_type, :price, :price_xl, :plu, :image_url
        )
        """, item)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
