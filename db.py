"""
Database module for Burger King Clean Bulk & Kingdom Optimizer (Store K0702).
Manages SQLite storage for:
- catalog_optimized: Full K0702 restaurant menu products with EUR pricing, nutrition, and Clean Bulk scores
- rewards_optimized: Loyalty Kingdom rewards with K0702 pricing, corrected ROI, and Clean Bulk scores
"""

import json
import sqlite3
from typing import Dict, List, Any

DB_FILE = "bk_optimizer.db"


def get_connection(db_path: str = DB_FILE) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_FILE) -> None:
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS catalog_optimized")
    cur.execute("""
    CREATE TABLE catalog_optimized (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        clean_name TEXT,
        route_id TEXT,
        plu TEXT,
        category TEXT,
        bk_categories TEXT,
        protein_source TEXT,
        cooking_method TEXT,
        is_fried INTEGER,
        image_url TEXT,
        price_alone REAL,
        price_menu REAL,
        price_menu_ks REAL,
        student_combo_price REAL,
        kcal REAL,
        protein_g REAL,
        fat_g REAL,
        saturated_fats_g REAL,
        carbs_g REAL,
        sugars_g REAL,
        salt_g REAL,
        fiber_g REAL,
        fiber_estimated INTEGER,
        unsaturated_fats_g REAL,
        complex_carbs_g REAL,
        protein_per_euro REAL,
        kcal_per_euro REAL,
        fiber_per_euro REAL,
        protein_caloric_density REAL,
        fat_to_protein_ratio REAL,
        health_ratio REAL,
        nutri_grade TEXT,
        high_sat INTEGER,
        high_salt INTEGER,
        high_sugar INTEGER,
        good_fiber INTEGER,
        sub_prot_cost REAL,
        sub_prot_quality REAL,
        sub_fiber REAL,
        sub_clean_macro REAL,
        cooking_bonus REAL,
        score_clean_bulk REAL,
        score_protein REAL,
        score_financial REAL,
        description TEXT,
        ingredients TEXT,
        allergens TEXT,
        steak_count INTEGER,
        has_fresh_veggies INTEGER,
        has_heavy_sauce INTEGER,
        qualitative_tip TEXT
    )
    """)

    cur.execute("DROP TABLE IF EXISTS rewards_optimized")
    cur.execute("""
    CREATE TABLE rewards_optimized (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        clean_name TEXT,
        tier INTEGER NOT NULL,
        tier_category TEXT,
        type TEXT,
        route_id TEXT,
        category TEXT,
        protein_source TEXT,
        cooking_method TEXT,
        is_fried INTEGER,
        image_url TEXT,
        price_alone REAL,
        price_menu REAL,
        price_menu_ks REAL,
        effective_price REAL,
        student_real_saving REAL,
        student_effective_ct_per_crown REAL,
        kcal REAL,
        protein_g REAL,
        fat_g REAL,
        saturated_fats_g REAL,
        carbs_g REAL,
        sugars_g REAL,
        salt_g REAL,
        fiber_g REAL,
        fiber_estimated INTEGER,
        unsaturated_fats_g REAL,
        complex_carbs_g REAL,
        saturates_per_crown REAL,
        salt_per_crown REAL,
        sugars_per_crown REAL,
        fiber_per_crown REAL,
        protein_caloric_density REAL,
        fat_to_protein_ratio REAL,
        health_ratio REAL,
        nutri_grade TEXT,
        high_sat INTEGER,
        high_salt INTEGER,
        high_sugar INTEGER,
        good_fiber INTEGER,
        euro_per_crown_alone REAL,
        euro_per_crown_menu REAL,
        euro_per_crown_menu_ks REAL,
        effective_euro_per_crown REAL,
        crowns_per_euro REAL,
        kcal_per_crown REAL,
        kcal_per_euro REAL,
        protein_per_crown REAL,
        protein_per_euro REAL,
        score_fiber REAL,
        sub_clean_macro REAL,
        sub_fiber REAL,
        sub_prot_cost REAL,
        sub_prot_quality REAL,
        cooking_bonus REAL,
        score_clean_bulk REAL,
        score_financial REAL,
        score_protein REAL,
        score_energy REAL,
        score_health REAL,
        score_composite REAL,
        description TEXT,
        ingredients TEXT,
        allergens TEXT,
        steak_count INTEGER,
        has_fresh_veggies INTEGER,
        has_heavy_sauce INTEGER,
        qualitative_tip TEXT
    )
    """)

    conn.commit()
    conn.close()


def _serialize_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    serialized = []
    for rec in records:
        copy = dict(rec)
        for k in ("ingredients", "allergens"):
            if isinstance(copy.get(k), list):
                copy[k] = json.dumps(copy[k], ensure_ascii=False)
        serialized.append(copy)
    return serialized


def insert_catalog(records: List[Dict[str, Any]], db_path: str = DB_FILE) -> None:
    if not records:
        return
    rows = _serialize_records(records)
    conn = get_connection(db_path)
    cur = conn.cursor()
    cols = list(rows[0].keys())
    placeholders = ", ".join(f":{c}" for c in cols)
    col_names = ", ".join(cols)
    cur.executemany(
        f"INSERT INTO catalog_optimized ({col_names}) VALUES ({placeholders})",
        rows,
    )
    conn.commit()
    conn.close()


def insert_rewards(records: List[Dict[str, Any]], db_path: str = DB_FILE) -> None:
    if not records:
        return
    rows = _serialize_records(records)
    conn = get_connection(db_path)
    cur = conn.cursor()
    cols = list(rows[0].keys())
    placeholders = ", ".join(f":{c}" for c in cols)
    col_names = ", ".join(cols)
    cur.executemany(
        f"INSERT INTO rewards_optimized ({col_names}) VALUES ({placeholders})",
        rows,
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database schema initialized successfully.")
