"""
Data consolidation and Clean Bulk optimization engine for Burger King (Store K0702).
Processes:
1. Full K0702 storefront catalog (EUR prices, live nutrition, Clean Bulk scoring)
2. Loyalty Kingdom rewards across 7 tiers (K0702 prices, corrected menu ROI, Clean Bulk scoring)
3. Corrected Student Offer Arbitrage (Menu + 2.00 EUR extra burger)
4. SQLite persistence (bk_optimizer.db) & JSON exports to data/ and src/data/
"""

import json
import os
import re
import unicodedata
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from db import init_db, insert_catalog, insert_rewards

DB_FILE = "bk_optimizer.db"


def strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


def clean_str(s: str) -> str:
    if not s:
        return ""
    s = strip_accents(s.lower())
    for ch in ["®", "™", "©", "'"]:
        s = s.replace(ch, " ")
    s = re.sub(r"[^a-z0-9&+\-\s()]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def strip_menu_prefix(s: str) -> str:
    s = clean_str(s)
    s = re.sub(r"^(menu\s+king\s+size|menu\s+ks|menu)\s+", "", s).strip()
    return s


def token_set(s: str) -> set:
    stop = {"menu", "king", "size", "ks", "avec", "de", "au", "aux", "et", "le", "la", "les", "du", "un", "une"}
    toks = set(re.findall(r"[a-z0-9]+", strip_menu_prefix(s)))
    return {t for t in toks if t not in stop and len(t) > 1}


def parse_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", ".").replace("<", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


def clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def percentile(values: List[float], pct: float) -> float:
    pos = sorted(v for v in values if v > 0)
    if not pos:
        return 1.0
    idx = min(len(pos) - 1, max(0, int(round((pct / 100.0) * (len(pos) - 1)))))
    return pos[idx] or 1.0


def extract_nutrition_dict(cat_prod: Optional[Dict[str, Any]]) -> Dict[str, float]:
    res = {
        "kcal": 0.0,
        "protein": 0.0,
        "fat": 0.0,
        "saturates": 0.0,
        "carbs": 0.0,
        "sugars": 0.0,
        "salt": 0.0,
    }
    if not cat_prod or not cat_prod.get("nutrition"):
        return res
    for n_item in cat_prod["nutrition"]:
        code = n_item.get("item", "")
        val = parse_num(n_item.get("portion", 0))
        if "energy" in code:
            res["kcal"] = val
        elif "protein" in code:
            res["protein"] = val
        elif "saturates" in code:
            res["saturates"] = val
        elif "fat" in code:
            res["fat"] = val
        elif "sugars" in code:
            res["sugars"] = val
        elif "carbs" in code:
            res["carbs"] = val
        elif "salt" in code:
            res["salt"] = val
    return res


def classify_item(
    name: str,
    route_id: str,
    bk_cats: List[str],
    bk_filters: List[str],
    item_type: str = "PRODUCT",
) -> Tuple[str, str, bool, str]:
    """
    Returns (protein_source, cooking_method, is_fried, ui_category).
    """
    nl = clean_str(name)
    rl = (route_id or "").lower()
    cats_l = [clean_str(c) for c in bk_cats]
    flts_l = [clean_str(f) for f in bk_filters]

    # Non-food
    if "maillot" in nl or "maillot" in rl:
        return "other", "other", False, "Snacks & Sides"

    # Sauces
    if "sauce" in nl or any("sauce" in c for c in cats_l) or any("sauce" in f for f in flts_l):
        return "sauce", "other", False, "Snacks & Sides"

    # Drinks
    drink_keywords = [
        "coca", "sprite", "fanta", "fuze", "oasis", "vittel", "perrier",
        "red bull", "expresso", "cafe", "cappuccino", "the ", "boisson", "nectar", "chocolat"
    ]
    if (
        any("boissons" in f for f in flts_l)
        or any(k in nl for k in drink_keywords)
        or any(c in ["cafes", "thes", "vittel", "red bull"] for c in cats_l)
    ):
        return "drink", "other", False, "Desserts & Boissons"

    # Desserts & Ice creams
    dessert_keywords = [
        "sundae", "fusion", "ice burger", "donut", "muffin", "patisserie",
        "yaourt", "pom potes", "pommes a croquer", "crousty sucre", "cookie", "brownie"
    ]
    if (
        any(f in ["glaces", "patisseries", "autres desserts"] for f in flts_l)
        or any(k in nl for k in dessert_keywords)
    ):
        return "dessert", "baked" if "muffin" in nl or "donut" in nl else "fresh", False, "Desserts & Boissons"

    # Fried sides / Snacks (nuggets, tenders, fries, onion rings, chili cheese, kingbox)
    fried_side_keywords = [
        "nugget", "tender", "frite", "king fries", "onion ring", "chili cheese", "kingbox"
    ]
    if any(k in nl for k in fried_side_keywords):
        if "nugget" in nl or "tender" in nl:
            return "chicken_fried", "fried", True, "Snacks & Sides"
        return "snack_side", "fried", True, "Snacks & Sides"

    # Salads & Crudites
    if "petite salade" in nl or "king carotte" in nl:
        return "veggie", "fresh", False, "Veggie & Fish"

    if "caesar" in nl or "bowl" in nl:
        if "veggie" in nl or "veggie" in flts_l:
            return "veggie", "fresh", False, "Wraps & Bowls"
        # BK France Caesar Chicken Bowl uses crispy/breaded chicken strips
        return "chicken_fried", "fried", True, "Wraps & Bowls"

    # Wraps & Tortillas
    if "wrap" in nl or "tortilla" in nl:
        if "veggie" in nl or "veggie" in flts_l:
            return "veggie", "fried", True, "Wraps & Bowls"
        return "chicken_fried", "fried", True, "Wraps & Bowls"

    # Fish
    if "fish" in nl or "poisson" in flts_l:
        return "fish", "fried", True, "Veggie & Fish"

    # Veggie burgers
    if "veggie" in nl or "veggie" in flts_l:
        # Veggie patties at BK France (Rebelle/plant-based grilled vs Veggie Chicken fried)
        if "chicken" in nl or "louisiane" in nl:
            return "veggie", "fried", True, "Veggie & Fish"
        return "veggie", "grilled", False, "Veggie & Fish"

    # Chicken burgers (at BK France, chicken burgers like CBK, Smoky Chicken, Chicken Louisiane,
    # King Chicken Bacon, Master Poulet are crispy/breaded fried chicken fillets)
    if (
        "poulet" in nl
        or "chicken" in nl
        or "cbk" in nl
        or "poulet" in flts_l
    ):
        # Just in case a grilled chicken item appears in the future
        if "grille" in nl or "grilled" in nl:
            return "chicken_grilled", "grilled", False, "Burgers Poulet"
        return "chicken_fried", "fried", True, "Burgers Poulet"

    # Beef / Flame-grilled steak burgers
    beef_keywords = [
        "whopper", "steakhouse", "big king", "bbk", "double cheese",
        "cheeseburger", "hamburger", "king bacon", "master"
    ]
    if "b uf" in flts_l or "boeuf" in flts_l or "bœuf" in [f.lower() for f in bk_filters] or any(k in nl for k in beef_keywords):
        ui_cat = "Menus" if item_type == "MENU" else "Burgers Bœuf"
        return "beef", "grilled", False, ui_cat

    if item_type == "MENU":
        return "other", "other", False, "Menus"
    return "other", "other", False, "Snacks & Sides"


def estimate_fiber_g(name: str, protein_source: str, is_menu: bool, tier: int = 0) -> float:
    """
    Transparent heuristic fiber estimate (BK France API does not expose dietary fiber).
    """
    nl = clean_str(name)
    if "maillot" in nl or protein_source == "drink":
        return 0.0
    if protein_source == "sauce":
        return 0.2
    if "sundae" in nl or "yaourt" in nl:
        return 0.3
    if "pomme" in nl or "pom potes" in nl:
        return 2.0
    if "king carotte" in nl:
        return 2.4
    if "petite salade" in nl:
        return 1.8
    if "fusion" in nl:
        return 1.2
    if "ice burger" in nl:
        return 2.5
    if "muffin" in nl or "donut" in nl or "patisserie" in nl:
        return 2.4
    if "caesar" in nl or "bowl" in nl:
        base = 4.2
    elif "chili cheese (4)" in nl:
        base = 1.2
    elif "chili cheese (6)" in nl:
        base = 1.8
    elif "chili cheese" in nl:
        base = 2.6
    elif "onion rings (4)" in nl:
        base = 1.5
    elif "onion rings (6)" in nl:
        base = 2.2
    elif "onion rings" in nl:
        base = 3.3
    elif "nuggets (4)" in nl or "nuggets x4" in nl:
        base = 1.0
    elif "nuggets (7)" in nl or "nuggets x7" in nl:
        base = 1.7
    elif "nuggets" in nl:
        base = 2.3
    elif "tenders x2" in nl or "tenders (2)" in nl:
        base = 0.8
    elif "tenders x5" in nl or "tenders (5)" in nl:
        base = 2.0
    elif "tenders" in nl:
        base = 3.5
    elif "king fries" in nl:
        base = 4.5
    elif "grandes frites" in nl:
        base = 4.8
    elif "moyennes frites" in nl:
        base = 3.5
    elif "petites frites" in nl or "frite" in nl:
        base = 2.8
    elif "kingbox" in nl:
        base = 3.8
    elif "hamburger" in nl or "cheeseburger" in nl or "fishburger" in nl:
        base = 1.8
    elif "king bacon" in nl or "king fish" in nl or "king chicken" in nl:
        base = 2.1
    elif "double cheese bacon" in nl:
        base = 2.4
    elif "veggie whopper" in nl:
        base = 4.8
    elif "veggie steakhouse" in nl:
        base = 4.6
    elif "veggie" in nl:
        base = 4.2
    elif "whopper" in nl:
        base = 3.8
    elif "steakhouse" in nl or "bbk" in nl:
        base = 3.6
    elif "big king xxl" in nl:
        base = 3.8
    elif "big king" in nl:
        base = 2.6
    elif "master" in nl:
        base = 4.2
    elif "wrap" in nl or "tortilla" in nl:
        base = 3.2
    elif "smoky chicken" in nl or "cbk" in nl or "big fish" in nl:
        base = 2.8
    else:
        base = 2.0

    # Add side fries fiber for menu offers (except pure nugget menu if already small or non-meal)
    if is_menu:
        base += 4.8 if tier == 240 else 3.5
    return round(base, 1)


def compute_clean_bulk_components(
    protein_g: float,
    kcal: float,
    fat_g: float,
    sat_g: float,
    sugars_g: float,
    salt_g: float,
    fiber_g: float,
    prot_per_cost: float,
    p95_prot_cost: float,
    protein_source: str,
    cooking_method: str,
    is_fried: bool,
) -> Dict[str, Any]:
    """
    Computes exposed normalized sub-scores (0-100) and final Clean Bulk score + Nutri-Grade.
    """
    if kcal <= 0 or protein_source == "other":
        return {
            "sub_prot_cost": 0.0,
            "sub_prot_quality": 0.0,
            "sub_fiber": 0.0,
            "sub_clean_macro": 0.0,
            "cooking_bonus": 0.0,
            "score_clean_bulk": 0.0,
            "nutri_grade": "N/A",
            "health_ratio": 0.0,
        }

    # 1. Protein per cost (EUR or Crown), 95th-percentile normalized
    sub_prot_cost = clamp((prot_per_cost / (p95_prot_cost or 1.0)) * 100.0)

    # 2. Protein quality: 60% caloric density (capped at 35% of kcal from prot) + 40% absolute protein (ref 50g)
    prot_density = ((protein_g * 4.0) / kcal) * 100.0
    density_score = clamp((prot_density / 35.0) * 100.0)
    abs_prot_score = clamp((protein_g / 50.0) * 100.0)
    sub_prot_quality = 0.60 * density_score + 0.40 * abs_prot_score

    # 3. Fiber score (ref 6g = 100)
    sub_fiber = clamp((fiber_g / 6.0) * 100.0)

    # 4. Clean Macro quality (DOES NOT reward unsaturated frying oil!)
    # Rewards low fat-to-protein ratio, low simple sugars, moderate sat/salt tolerance for bulking
    fat_to_prot = fat_g / max(protein_g, 1.0)
    sat_to_prot = sat_g / max(protein_g, 1.0)
    raw_clean = (
        100.0
        - max(0.0, (fat_to_prot - 0.65) * 32.0)
        - min(40.0, sugars_g * 1.2)
        - max(0.0, (sat_to_prot - 0.35) * 20.0)
        - max(0.0, (salt_g - 3.5) * 4.0)
    )
    sub_clean_macro = clamp(raw_clean)

    # 5. Cooking / Source bonus or penalty
    if protein_source == "beef" and cooking_method == "grilled":
        cooking_bonus = 15.0
    elif protein_source == "chicken_grilled" or (protein_source == "veggie" and cooking_method == "fresh" and protein_g >= 10):
        cooking_bonus = 8.0
    elif is_fried:
        cooking_bonus = -25.0
    else:
        cooking_bonus = 0.0

    raw_score = (
        0.35 * sub_prot_cost
        + 0.25 * sub_prot_quality
        + 0.15 * sub_fiber
        + 0.25 * sub_clean_macro
        + cooking_bonus
    )

    # Cap non-protein items (sauces, drinks, desserts, low-protein snacks) at 25/100
    if protein_g < 8.0 or protein_source in ("sauce", "drink", "dessert"):
        raw_score = min(25.0, raw_score)

    score_clean_bulk = round(clamp(raw_score), 1)

    # Intrinsic nutritional quality (independent of price) for Nutri-Grade A-E
    intrinsic = (
        0.40 * sub_prot_quality
        + 0.25 * sub_fiber
        + 0.35 * sub_clean_macro
        + (8.0 if protein_source == "beef" and cooking_method == "grilled" else (-18.0 if is_fried else 0.0))
    )
    if protein_g < 8.0 or protein_source in ("sauce", "drink", "dessert"):
        intrinsic = min(32.0, intrinsic)

    if intrinsic >= 72.0:
        nutri_grade = "A"
    elif intrinsic >= 56.0:
        nutri_grade = "B"
    elif intrinsic >= 40.0:
        nutri_grade = "C"
    elif intrinsic >= 25.0:
        nutri_grade = "D"
    else:
        nutri_grade = "E"

    # Legacy-compatible health_ratio (bounded, clean, no oil bonus)
    health_ratio = round(clamp(intrinsic / 25.0, 0.0, 5.0), 2)

    return {
        "sub_prot_cost": round(sub_prot_cost, 1),
        "sub_prot_quality": round(sub_prot_quality, 1),
        "sub_fiber": round(sub_fiber, 1),
        "sub_clean_macro": round(sub_clean_macro, 1),
        "cooking_bonus": cooking_bonus,
        "score_clean_bulk": score_clean_bulk,
        "nutri_grade": nutri_grade,
        "health_ratio": health_ratio,
    }


def extract_ingredients_and_qualitative(
    raw_prod: Optional[Dict[str, Any]],
    store_ingredients: Dict[str, Any],
    allergens_by_id: Dict[str, str],
    protein_source: str,
    cooking_method: str,
    is_fried: bool,
    fat_g: float,
    protein_g: float,
    is_menu: bool = False,
) -> Dict[str, Any]:
    description = (raw_prod.get("description") or "").strip() if raw_prod else ""
    ingredients_out: List[str] = []
    seen_order: List[str] = []
    qty_map: Dict[str, int] = {}
    steak_count = 0
    has_fresh_veggies = False
    has_heavy_sauce = False

    if raw_prod and isinstance(raw_prod.get("ingredients"), list):
        for ing_entry in raw_prod["ingredients"]:
            if not isinstance(ing_entry, dict):
                continue
            qty = int(ing_entry.get("initialQty", 0) or 0)
            if qty <= 0:
                continue
            def_id = str(ing_entry.get("ingredientDefaultId") or "")
            ing_obj = store_ingredients.get(def_id)
            if not ing_obj:
                continue
            ing_name = (ing_obj.get("name") or "").strip()
            if not ing_name:
                continue
            ing_lower = clean_str(ing_name)
            if "pain" in ing_lower or "galette de ble" in ing_lower:
                # Avoid showing 2x bun for top/bottom bun
                if ing_name not in qty_map:
                    seen_order.append(ing_name)
                    qty_map[ing_name] = 1
            else:
                if ing_name not in qty_map:
                    seen_order.append(ing_name)
                    qty_map[ing_name] = qty
                else:
                    qty_map[ing_name] += qty

            if "viande grillee" in ing_lower or "hache" in ing_lower:
                steak_count += qty
            if any(v in ing_lower for v in ("salade", "roquette", "tomate", "oignons frais", "cornichon", "carotte")):
                has_fresh_veggies = True
            if any(s in ing_lower for s in ("sauce", "mayo", "cremeuse", "cheddar", "raclette", "brie")):
                if "sauce" in ing_lower or "mayo" in ing_lower or "cremeuse" in ing_lower:
                    has_heavy_sauce = True

    for nm in seen_order:
        q = qty_map[nm]
        ingredients_out.append(f"{q}× {nm}" if q > 1 else nm)

    if is_menu and ingredients_out:
        ingredients_out.append("Frites (accompagnement menu)")

    allergens_out: List[str] = []
    if raw_prod and isinstance(raw_prod.get("allergens"), list):
        for aid in raw_prod["allergens"]:
            label = allergens_by_id.get(str(aid))
            if label and label not in allergens_out:
                allergens_out.append(label)

    fat_to_prot = fat_g / max(protein_g, 1.0)
    if protein_source == "beef" and cooking_method == "grilled":
        base = f"{steak_count}× steak bœuf grillé à la flamme" if steak_count > 0 else "Steak bœuf grillé à la flamme"
        if has_fresh_veggies:
            base += " + légumes frais"
        if has_heavy_sauce and fat_g >= 40:
            tip = f"{base}. Astuce Clean Bulk : retirer la sauce/mayo allège ~100–140 kcal de lipides sans toucher aux protéines."
        elif fat_to_prot <= 1.0:
            tip = f"{base}. Excellent ratio protéines/lipides et cuisson sans friture, idéal en prise de masse."
        else:
            tip = f"{base}. Cuisson à la flamme sans panure ni huile de friture."
    elif is_fried:
        if protein_source == "chicken_fried":
            tip = "Poulet pané et frit : la panure absorbe de l'huile de friture (+lipides/glucides raffinés), ce qui pénalise le score Clean Bulk."
        elif protein_source == "fish":
            tip = "Poisson pané frit : apport protéique modéré alourdi par la panure et la friture."
        else:
            tip = "Produit frit riche en lipides et glucides rapides : faible intérêt nutritionnel en prise de masse."
    elif protein_source == "veggie":
        if has_fresh_veggies:
            tip = "Option végétale riche en légumes frais et fibres, utile en complément pour les micronutriments."
        else:
            tip = "Option végétarienne sans viande grillée, densité protéique modérée."
    elif protein_source == "sauce":
        tip = "Sauce calorique majoritairement lipidique/sucrée : aucun apport protéique utile."
    elif protein_source == "dessert":
        tip = "Dessert sucré/gras : calories rapides à limiter hors écart contrôlé."
    elif protein_source == "drink":
        tip = "Boisson : aucun apport protéique (privilégier eau ou versions zéro sucre)."
    else:
        tip = "Référence standard sans avantage protéique particulier."

    return {
        "description": description,
        "ingredients": ingredients_out,
        "allergens": allergens_out,
        "steak_count": steak_count,
        "has_fresh_veggies": has_fresh_veggies,
        "has_heavy_sauce": has_heavy_sauce,
        "qualitative_tip": tip,
    }


def match_catalog_nutrition(
    name: str,
    route_id: str,
    plu: str,
    oc_by_route: Dict[str, Any],
    oc_by_plu: Dict[str, Any],
    oc_by_name: Dict[str, Any],
    oc_items: List[Tuple[set, Dict[str, Any]]],
    alias_routes: Dict[str, str],
) -> Optional[Dict[str, Any]]:
    # 1. Exact route
    if route_id and route_id in oc_by_route:
        return oc_by_route[route_id]
    # 1b. Explicit alias route
    if route_id in alias_routes and alias_routes[route_id] in oc_by_route:
        return oc_by_route[alias_routes[route_id]]
    # 2. Exact PLU
    if plu and plu in oc_by_plu:
        return oc_by_plu[plu]
    # 3. Exact cleaned name (with and without menu prefix)
    cn = clean_str(name)
    cn_strip = strip_menu_prefix(name)
    if cn in oc_by_name:
        return oc_by_name[cn]
    if cn_strip in oc_by_name:
        return oc_by_name[cn_strip]
    # 4. Strict token set equality or exact superset only when all query tokens match
    q_toks = token_set(name)
    if q_toks:
        for t_set, cp in oc_items:
            if t_set == q_toks and cp.get("nutrition"):
                return cp
    return None


def build_menu_price_lookup(store_menus: Dict[str, Any]) -> Tuple[Dict[str, Tuple[float, float]], Dict[str, Tuple[float, float]]]:
    """
    Extracts regular Menu M and Menu King Size (L) prices from K0702 menus,
    ignoring promotional bundles like [KD BLASON], + Mug de Noël, 2 Whopper, etc.
    """
    by_route: Dict[str, Tuple[float, float]] = {}
    by_name: Dict[str, Tuple[float, float]] = {}

    for mid, m in store_menus.items():
        mname = m.get("name", "")
        nl = clean_str(mname)
        rl = str(m.get("routeId", "")).strip()
        if any(skip in nl for skip in ["kd blason", "mug de noel", "1 menu +", "2 whopper", "2 menus"]):
            continue
        sizes = m.get("sizes", {})
        pm = 0.0
        pks = 0.0
        for sz_info in sizes.values():
            sz = str(sz_info.get("size", "")).upper()
            pr = sz_info.get("price", 0) / 100.0
            if pr <= 0 or pr >= 999:
                continue
            if sz in ("M", "MEDIUM") and pm == 0.0:
                pm = pr
            elif sz in ("L", "KING_SIZE", "KINGSIZE") and pks == 0.0:
                pks = pr
        if pm > 0 and pks == 0:
            pks = round(pm + 0.95, 2)
        if pm > 0:
            if rl:
                by_route[rl] = (pm, pks)
            cn = strip_menu_prefix(mname)
            if cn and cn not in by_name:
                by_name[cn] = (pm, pks)

    return by_route, by_name


def build_dataset():
    print("Loading raw files for Store K0702...")
    with open("pick-up.K0702.V2.json", encoding="utf-8") as f:
        store_data = json.load(f)
    with open("order_catalog.json", encoding="utf-8") as f:
        catalog_data = json.load(f)
    with open("rewards_raw.network-response", encoding="utf-8") as f:
        rewards_data = json.load(f)
    with open("store_meta.json", encoding="utf-8") as f:
        store_meta = json.load(f)

    store_products = store_data.get("products", {})
    store_menus = store_data.get("menus", {})
    store_ingredients = store_data.get("ingredients", {})
    allergens_by_id = {str(a["id"]): a["name"] for a in store_data.get("allergens", []) if isinstance(a, dict)}
    cat_id_to_name = {c["id"]: c["name"] for c in store_data.get("categories", [])}
    flt_id_to_name = {fl["id"]: fl["name"] for fl in store_data.get("filters", [])}

    oc_products = catalog_data.get("products", {})
    oc_by_route: Dict[str, Any] = {}
    oc_by_plu: Dict[str, Any] = {}
    oc_by_name: Dict[str, Any] = {}
    oc_items: List[Tuple[set, Any]] = []

    for cp in oc_products.values():
        r = str(cp.get("routeId", "")).strip()
        plu = str(cp.get("plu", "")).strip()
        cn = clean_str(cp.get("name", ""))
        if r and (r not in oc_by_route or cp.get("nutrition")):
            oc_by_route[r] = cp
        if plu and (plu not in oc_by_plu or cp.get("nutrition")):
            oc_by_plu[plu] = cp
        if cn and (cn not in oc_by_name or cp.get("nutrition")):
            oc_by_name[cn] = cp
        ts = token_set(cp.get("name", ""))
        if ts:
            oc_items.append((ts, cp))

    menu_by_route, menu_by_name = build_menu_price_lookup(store_menus)

    # Alias routes for loyalty rewards that map to slightly renamed catalog items
    reward_alias_routes = {
        "kingdom-menu-7-king-nuggets": "king-nuggets-7",
        "kingdom-menu-10-king-nuggets": "king-nuggets-10",
        "veggie-chicken-louisiane-steakhouse-dpl-dpl": "veggie-chicken-louisiane-steakhouse",
        "king-fusion-peanut-m-m-s-9ef77962": "king-fusion-au-nutella",
        "chocolat-chaud-gourmand": "cafe-latte-gourmand-caramel",
        "kingdom-master-du-chef-poivre": "master-des-chefs",
    }

    # ------------------------------------------------------------------
    # PART 1: Build Store K0702 Full Catalog (EUR)
    # ------------------------------------------------------------------
    k0702_by_route: Dict[str, Any] = {}
    k0702_by_name: Dict[str, Any] = {}
    for p in store_products.values():
        r = str(p.get("routeId", "")).strip()
        cn = clean_str(p.get("name", ""))
        if r:
            k0702_by_route[r] = p
        if cn and p.get("categories"):
            k0702_by_name[cn] = p

    raw_catalog_items = []
    for pid, p in store_products.items():
        if not p.get("categories"):
            continue
        if p.get("noWeb") or not p.get("active", True):
            continue
        price_alone = p.get("prices", {}).get("alone", 0) / 100.0
        if price_alone <= 0 or price_alone >= 999:
            continue

        name = p.get("name", "").strip()
        route = str(p.get("routeId", "")).strip()
        plu = str(p.get("plu", "")).strip()
        bk_cats = [cat_id_to_name.get(c["id"], "") for c in p.get("categories", []) if cat_id_to_name.get(c["id"])]
        bk_flts = [flt_id_to_name.get(fid, "") for fid in p.get("filters", []) if flt_id_to_name.get(fid)]

        cp = match_catalog_nutrition(name, route, plu, oc_by_route, oc_by_plu, oc_by_name, oc_items, {})
        nutri = extract_nutrition_dict(cp)

        # Fix Perrier 33cl kJ-as-kcal typo if protein=0 and fat=0 and carbs=0 and kcal>100
        if "perrier" in clean_str(name) and nutri["kcal"] > 50 and nutri["protein"] == 0 and nutri["sugars"] == 0:
            nutri["kcal"] = 0.0

        prot_source, cook_method, is_fried, ui_cat = classify_item(name, route, bk_cats, bk_flts, "PRODUCT")
        fib_g = estimate_fiber_g(name, prot_source, is_menu=False)

        # Menu prices if applicable
        pm, pks = menu_by_route.get(route) or menu_by_name.get(strip_menu_prefix(name), (0.0, 0.0))

        # Student combo price if eligible burger (menu + 2€)
        student_combo_price = 2.0 if ui_cat in ("Burgers Bœuf", "Burgers Poulet", "Veggie & Fish") else 0.0

        kcal = nutri["kcal"]
        prot = nutri["protein"]
        fat = nutri["fat"]
        sat = nutri["saturates"]
        carbs = nutri["carbs"]
        sugars = nutri["sugars"]
        salt = nutri["salt"]
        unsat = round(max(0.0, fat - sat), 1)
        complex_carbs = round(max(0.0, carbs - sugars), 1)

        prot_per_eur = round(prot / price_alone, 2) if price_alone > 0 else 0.0
        kcal_per_eur = round(kcal / price_alone, 1) if price_alone > 0 else 0.0
        fib_per_eur = round(fib_g / price_alone, 2) if price_alone > 0 else 0.0
        prot_density = round((prot * 4.0 / kcal) * 100.0, 1) if kcal > 0 else 0.0
        fat_to_prot = round(fat / max(prot, 1.0), 2)

        qual_info = extract_ingredients_and_qualitative(
            raw_prod=p,
            store_ingredients=store_ingredients,
            allergens_by_id=allergens_by_id,
            protein_source=prot_source,
            cooking_method=cook_method,
            is_fried=is_fried,
            fat_g=fat,
            protein_g=prot,
            is_menu=False,
        )

        raw_catalog_items.append({
            "id": f"k0702_{plu or route}",
            "name": name,
            "clean_name": clean_str(name),
            "route_id": route,
            "plu": plu,
            "category": ui_cat,
            "bk_categories": ", ".join(bk_cats),
            "protein_source": prot_source,
            "cooking_method": cook_method,
            "is_fried": is_fried,
            "image_url": p.get("image", ""),
            "price_alone": round(price_alone, 2),
            "price_menu": round(pm, 2),
            "price_menu_ks": round(pks, 2),
            "student_combo_price": student_combo_price,
            "kcal": round(kcal, 1),
            "protein_g": round(prot, 1),
            "fat_g": round(fat, 1),
            "saturated_fats_g": round(sat, 1),
            "carbs_g": round(carbs, 1),
            "sugars_g": round(sugars, 1),
            "salt_g": round(salt, 2),
            "fiber_g": fib_g,
            "fiber_estimated": True,
            "unsaturated_fats_g": unsat,
            "complex_carbs_g": complex_carbs,
            "protein_per_euro": prot_per_eur,
            "kcal_per_euro": kcal_per_eur,
            "fiber_per_euro": fib_per_eur,
            "protein_caloric_density": prot_density,
            "fat_to_protein_ratio": fat_to_prot,
            "high_sat": sat >= 15.0,
            "high_salt": salt >= 3.0,
            "high_sugar": sugars >= 20.0,
            "good_fiber": fib_g >= 3.5,
            **qual_info,
        })

    p95_prot_eur = percentile([x["protein_per_euro"] for x in raw_catalog_items if x["protein_g"] >= 8.0], 95.0)
    max_prot_eur = max((x["protein_per_euro"] for x in raw_catalog_items), default=1.0) or 1.0
    max_kcal_eur = max((x["kcal_per_euro"] for x in raw_catalog_items), default=1.0) or 1.0

    for item in raw_catalog_items:
        scores = compute_clean_bulk_components(
            protein_g=item["protein_g"],
            kcal=item["kcal"],
            fat_g=item["fat_g"],
            sat_g=item["saturated_fats_g"],
            sugars_g=item["sugars_g"],
            salt_g=item["salt_g"],
            fiber_g=item["fiber_g"],
            prot_per_cost=item["protein_per_euro"],
            p95_prot_cost=p95_prot_eur,
            protein_source=item["protein_source"],
            cooking_method=item["cooking_method"],
            is_fried=item["is_fried"],
        )
        item.update(scores)
        item["score_protein"] = round(clamp((item["protein_per_euro"] / max_prot_eur) * 100.0), 1)
        item["score_financial"] = round(clamp((item["kcal_per_euro"] / max_kcal_eur) * 100.0), 1)

    raw_catalog_items.sort(key=lambda x: x["score_clean_bulk"], reverse=True)

    # Lookup of clean storefront items for consistent nutrition & pricing across Catalog & Rewards
    storefront_by_name: Dict[str, Dict[str, Any]] = {
        item["clean_name"]: item for item in raw_catalog_items
    }

    # ------------------------------------------------------------------
    # PART 2: Build Loyalty Rewards (Kingdom) with K0702 Prices & Clean Bulk
    # ------------------------------------------------------------------
    raw_rewards = []
    for lvl in rewards_data.get("levels", []):
        tier_points = lvl.get("minPoints", 0)
        tier_title = lvl.get("title", "")

        for off in lvl.get("offers", []):
            title = off.get("title", "")
            route = str(off.get("routeId", "")).strip()
            off_type = off.get("type", "PRODUCT")
            images = off.get("images", [])
            image_url = images[0] if images else ""
            clean_t = clean_str(title)
            base_name = strip_menu_prefix(title)

            # Prefer matching clean storefront K0702 item by exact base name first
            sf_item = storefront_by_name.get(clean_t) or storefront_by_name.get(base_name)
            kp = k0702_by_name.get(clean_t) or k0702_by_name.get(base_name) or k0702_by_route.get(route)
            pm, pks = menu_by_name.get(base_name) or menu_by_route.get(route, (0.0, 0.0))

            price_alone = sf_item["price_alone"] if sf_item else ((kp.get("prices", {}).get("alone", 0) / 100.0) if kp else 0.0)
            if sf_item and sf_item["price_menu"] > 0 and pm == 0.0:
                pm = sf_item["price_menu"]
                pks = sf_item["price_menu_ks"]
            if price_alone == 0.0 and kp:
                pm2, pks2 = menu_by_route.get(str(kp.get("routeId", "")), (0.0, 0.0))
                if pm == 0.0:
                    pm, pks = pm2, pks2

            # Minimal fallback ONLY when K0702 API lacks discontinued seasonal/promo items
            fallbacks_price = {
                "sauce xxl au choix": (1.90, 0.0, 0.0),
                "mini king sundae": (1.95, 0.0, 0.0),
                "king sundae": (2.95, 0.0, 0.0),
                "ice burger speculoos lotus biscoff": (3.90, 0.0, 0.0),
                "boissons chaudes": (1.80, 0.0, 0.0),
                "boissons chaudes gourmandes": (2.75, 0.0, 0.0),
                "petites boissons fraiches": (2.90, 0.0, 0.0),
                "grandes boissons fraiches": (3.50, 0.0, 0.0),
                "king fusion": (4.40, 0.0, 0.0),
                "patisseries": (2.90, 0.0, 0.0),
                "king fries": (3.95, 0.0, 0.0),
                "tortilla extra cheddar": (6.90, 9.90, 10.85),
                "king junior": (0.0, 4.50, 4.50),
                "king junior +": (0.0, 5.90, 5.90),
                "menu king nuggets x7": (5.30, 8.20, 9.15),
                "menu king nuggets x10": (6.50, 9.40, 10.35),
                "menu king size master des chefs": (11.50, 13.90, 14.85),
                "menu king size master sarran": (11.50, 13.90, 14.85),
                "menu king size master pairet": (11.50, 13.90, 14.85),
                "kit maillots de foot": (15.00, 15.00, 15.00),
            }
            for fk, (fa, fm, fks) in fallbacks_price.items():
                if clean_t == fk or base_name == fk:
                    if price_alone == 0.0:
                        price_alone = fa
                    if pm == 0.0:
                        pm = fm
                    if pks == 0.0:
                        pks = fks
                    break

            if pm == 0.0 and price_alone > 0 and off_type == "MENU":
                pm = round(price_alone + 2.60, 2)
            if pm > 0 and pks == 0.0:
                pks = round(pm + 0.95, 2)

            ref_price_alone = round(price_alone if price_alone > 0 else (pm * 0.72 if pm > 0 else 3.0), 2)
            ref_price_menu = round(pm if pm > 0 else (ref_price_alone + 2.60), 2)
            ref_price_menu_ks = round(pks if pks > 0 else (ref_price_menu + 0.95), 2)

            if off_type == "MENU":
                effective_price = ref_price_menu_ks if tier_points == 240 else ref_price_menu
            else:
                effective_price = ref_price_alone

            # Nutrition lookup: prefer clean storefront K0702 nutrition first so internal -dpl clones don't leak wrong macros
            if sf_item:
                nutri = {
                    "kcal": sf_item["kcal"],
                    "protein": sf_item["protein_g"],
                    "fat": sf_item["fat_g"],
                    "saturates": sf_item["saturated_fats_g"],
                    "carbs": sf_item["carbs_g"],
                    "sugars": sf_item["sugars_g"],
                    "salt": sf_item["salt_g"],
                }
            else:
                cp = match_catalog_nutrition(
                    title, route, str(kp.get("plu", "")) if kp else "",
                    oc_by_route, oc_by_plu, oc_by_name, oc_items, reward_alias_routes
                )
                nutri = extract_nutrition_dict(cp)

            # Minimal nutrition fallback only for generic group rewards absent from single-SKU catalog
            if nutri["kcal"] == 0.0:
                if "boissons chaudes gourmandes" in clean_t:
                    nutri = {"kcal": 179.0, "protein": 4.7, "fat": 7.0, "saturates": 4.5, "carbs": 24.0, "sugars": 22.0, "salt": 0.2}
                elif "boissons chaudes" in clean_t:
                    nutri = {"kcal": 34.0, "protein": 1.6, "fat": 1.4, "saturates": 0.8, "carbs": 3.5, "sugars": 0.5, "salt": 0.02}
                elif "petites boissons" in clean_t or "grandes boissons" in clean_t:
                    nutri = {"kcal": 1.0, "protein": 0.0, "fat": 0.0, "saturates": 0.0, "carbs": 0.0, "sugars": 0.0, "salt": 0.02}
                elif "king junior" in clean_t:
                    nutri = {"kcal": 305.0, "protein": 16.0, "fat": 13.0, "saturates": 5.9, "carbs": 30.0, "sugars": 7.0, "salt": 1.6}
                elif "master pairet" in clean_t:
                    nutri = {"kcal": 900.0, "protein": 42.0, "fat": 54.0, "saturates": 20.0, "carbs": 60.0, "sugars": 11.0, "salt": 3.2}
                elif "king fusion" in clean_t:
                    nutri = {"kcal": 417.0, "protein": 6.8, "fat": 17.0, "saturates": 10.0, "carbs": 58.0, "sugars": 48.0, "salt": 0.4}

            bk_cats = [cat_id_to_name.get(c["id"], "") for c in kp.get("categories", [])] if kp else []
            bk_flts = [flt_id_to_name.get(fid, "") for fid in kp.get("filters", [])] if kp else []
            prot_source, cook_method, is_fried, ui_cat = classify_item(title, route, bk_cats, bk_flts, off_type)

            # Menu side addition (medium/large fries + zero drink)
            kcal = nutri["kcal"]
            prot = nutri["protein"]
            fat = nutri["fat"]
            sat = nutri["saturates"]
            carbs = nutri["carbs"]
            sugars = nutri["sugars"]
            salt = nutri["salt"]

            if off_type == "MENU" and "maillot" not in clean_t:
                side_kcal = 423.0 if tier_points == 240 else 309.0
                side_prot = 5.3 if tier_points == 240 else 3.8
                side_fat = 18.0 if tier_points == 240 else 13.0
                side_sat = 2.5 if tier_points == 240 else 1.8
                side_carbs = 55.0 if tier_points == 240 else 41.0
                side_salt = 0.9 if tier_points == 240 else 0.65
                kcal = round(kcal + side_kcal, 1)
                prot = round(prot + side_prot, 1)
                fat = round(fat + side_fat, 1)
                sat = round(sat + side_sat, 1)
                carbs = round(carbs + side_carbs, 1)
                salt = round(salt + side_salt, 2)

            fib_g = estimate_fiber_g(title, prot_source, is_menu=(off_type == "MENU"), tier=tier_points)
            unsat = round(max(0.0, fat - sat), 1)
            complex_carbs = round(max(0.0, carbs - sugars), 1)

            euro_per_crown_alone = round(ref_price_alone / tier_points, 4) if tier_points > 0 else 0.0
            euro_per_crown_menu = round(ref_price_menu / tier_points, 4) if tier_points > 0 else 0.0
            euro_per_crown_menu_ks = round(ref_price_menu_ks / tier_points, 4) if tier_points > 0 else 0.0
            effective_euro_per_crown = round(effective_price / tier_points, 4) if tier_points > 0 else 0.0
            crowns_per_euro = round(tier_points / effective_price, 2) if effective_price > 0 else 0.0

            # Corrected Student Offer Arbitrage:
            # Eligible solo burgers (tier 120 / 135, non-menu) can be bought for 2.00€ with any student menu!
            # So spending crowns only saves 2.00€ in real cash, NOT (price_alone - 2.00€)!
            is_student_eligible_burger = (off_type == "PRODUCT" and tier_points in (120, 135))
            student_real_saving = 2.00 if is_student_eligible_burger else effective_price
            student_effective_ct_per_crown = round((student_real_saving / tier_points) * 100.0, 2) if tier_points > 0 else 0.0

            kcal_per_crown = round(kcal / tier_points, 2) if tier_points > 0 else 0.0
            kcal_per_euro = round(kcal / effective_price, 1) if effective_price > 0 else 0.0
            protein_per_crown = round(prot / tier_points, 3) if tier_points > 0 else 0.0
            protein_per_euro = round(prot / effective_price, 2) if effective_price > 0 else 0.0
            prot_density = round((prot * 4.0 / kcal) * 100.0, 1) if kcal > 0 else 0.0
            fat_to_prot = round(fat / max(prot, 1.0), 2)

            qual_info = extract_ingredients_and_qualitative(
                raw_prod=kp,
                store_ingredients=store_ingredients,
                allergens_by_id=allergens_by_id,
                protein_source=prot_source,
                cooking_method=cook_method,
                is_fried=is_fried,
                fat_g=fat,
                protein_g=prot,
                is_menu=(off_type == "MENU"),
            )

            raw_rewards.append({
                "id": f"{tier_points}_{route or clean_t[:15]}",
                "name": title,
                "clean_name": clean_t,
                "tier": tier_points,
                "tier_category": tier_title,
                "type": off_type,
                "route_id": route,
                "category": ui_cat,
                "protein_source": prot_source,
                "cooking_method": cook_method,
                "is_fried": is_fried,
                "image_url": image_url,
                "price_alone": ref_price_alone,
                "price_menu": ref_price_menu,
                "price_menu_ks": ref_price_menu_ks,
                "effective_price": round(effective_price, 2),
                "student_real_saving": round(student_real_saving, 2),
                "student_effective_ct_per_crown": student_effective_ct_per_crown,
                "kcal": round(kcal, 1),
                "protein_g": round(prot, 1),
                "fat_g": round(fat, 1),
                "saturated_fats_g": round(sat, 1),
                "carbs_g": round(carbs, 1),
                "sugars_g": round(sugars, 1),
                "salt_g": round(salt, 2),
                "fiber_g": fib_g,
                "fiber_estimated": True,
                "unsaturated_fats_g": unsat,
                "complex_carbs_g": complex_carbs,
                "saturates_per_crown": round(sat / tier_points, 3) if tier_points else 0.0,
                "salt_per_crown": round(salt / tier_points, 3) if tier_points else 0.0,
                "sugars_per_crown": round(sugars / tier_points, 3) if tier_points else 0.0,
                "fiber_per_crown": round(fib_g / tier_points, 3) if tier_points else 0.0,
                "protein_caloric_density": prot_density,
                "fat_to_protein_ratio": fat_to_prot,
                "high_sat": sat >= 15.0,
                "high_salt": salt >= 3.0,
                "high_sugar": sugars >= 20.0,
                "good_fiber": fib_g >= 3.5,
                "euro_per_crown_alone": euro_per_crown_alone,
                "euro_per_crown_menu": euro_per_crown_menu,
                "euro_per_crown_menu_ks": euro_per_crown_menu_ks,
                "effective_euro_per_crown": effective_euro_per_crown,
                "crowns_per_euro": crowns_per_euro,
                "kcal_per_crown": kcal_per_crown,
                "kcal_per_euro": kcal_per_euro,
                "protein_per_crown": protein_per_crown,
                "protein_per_euro": protein_per_euro,
                **qual_info,
            })

    p95_prot_crown = percentile([r["protein_per_crown"] for r in raw_rewards if r["protein_g"] >= 8.0], 95.0)
    max_eff_roi = max((r["effective_euro_per_crown"] for r in raw_rewards), default=1.0) or 1.0
    max_prot_crown = max((r["protein_per_crown"] for r in raw_rewards), default=1.0) or 1.0
    max_kcal_crown = max((r["kcal_per_crown"] for r in raw_rewards), default=1.0) or 1.0
    max_fiber_crown = max((r["fiber_per_crown"] for r in raw_rewards), default=1.0) or 1.0

    for r in raw_rewards:
        scores = compute_clean_bulk_components(
            protein_g=r["protein_g"],
            kcal=r["kcal"],
            fat_g=r["fat_g"],
            sat_g=r["saturated_fats_g"],
            sugars_g=r["sugars_g"],
            salt_g=r["salt_g"],
            fiber_g=r["fiber_g"],
            prot_per_cost=r["protein_per_crown"],
            p95_prot_cost=p95_prot_crown,
            protein_source=r["protein_source"],
            cooking_method=r["cooking_method"],
            is_fried=r["is_fried"],
        )
        r.update(scores)
        r["score_financial"] = round(clamp((r["effective_euro_per_crown"] / max_eff_roi) * 100.0), 1)
        r["score_protein"] = round(clamp((r["protein_per_crown"] / max_prot_crown) * 100.0), 1)
        r["score_energy"] = round(clamp((r["kcal_per_crown"] / max_kcal_crown) * 100.0), 1)
        r["score_fiber"] = round(clamp((r["fiber_per_crown"] / max_fiber_crown) * 100.0), 1)
        r["score_health"] = round(clamp((r["health_ratio"] / 5.0) * 100.0), 1)
        r["score_composite"] = r["score_clean_bulk"]

    # Tier summaries
    tiers_summary: Dict[int, Dict[str, Any]] = {}
    for r in raw_rewards:
        t = r["tier"]
        if t not in tiers_summary:
            tiers_summary[t] = {
                "tier": t,
                "title": r["tier_category"],
                "item_count": 0,
                "items": [],
            }
        tiers_summary[t]["item_count"] += 1
        tiers_summary[t]["items"].append(r)

    for t, ts in tiers_summary.items():
        items = ts["items"]
        n = len(items)
        avg_roi = round(sum(x["effective_euro_per_crown"] for x in items) / n, 4)
        ts["avg_price_alone"] = round(sum(x["price_alone"] for x in items) / n, 2)
        ts["avg_price_menu"] = round(sum(x["price_menu"] for x in items) / n, 2)
        ts["avg_price_menu_ks"] = round(sum(x["price_menu_ks"] for x in items) / n, 2)
        ts["avg_effective_price"] = round(sum(x["effective_price"] for x in items) / n, 2)
        ts["avg_euro_per_crown"] = avg_roi
        ts["avg_crowns_per_euro"] = round(1.0 / avg_roi, 1) if avg_roi > 0 else 0.0
        ts["avg_kcal_per_crown"] = round(sum(x["kcal_per_crown"] for x in items) / n, 2)
        ts["avg_protein_per_crown"] = round(sum(x["protein_per_crown"] for x in items) / n, 3)
        ts["avg_clean_bulk"] = round(sum(x["score_clean_bulk"] for x in items) / n, 1)

        best_fin = max(items, key=lambda x: x["effective_euro_per_crown"])
        best_prot = max(items, key=lambda x: x["protein_per_crown"])
        best_bulk = max(items, key=lambda x: x["score_clean_bulk"])

        ts["best_financial_item"] = {
            "name": best_fin["name"],
            "roi": best_fin["score_financial"],
            "value": best_fin["effective_price"],
            "ct_per_crown": round(best_fin["effective_euro_per_crown"] * 100, 2),
        }
        ts["best_protein_item"] = {
            "name": best_prot["name"],
            "prot_crown": best_prot["protein_per_crown"],
            "protein_g": best_prot["protein_g"],
        }
        ts["best_clean_bulk_item"] = {
            "name": best_bulk["name"],
            "score": best_bulk["score_clean_bulk"],
            "protein_g": best_bulk["protein_g"],
        }
        del ts["items"]

    # ------------------------------------------------------------------
    # PART 3: Corrected Student Offer Analysis (K0702 Real Prices)
    # ------------------------------------------------------------------
    whopper = next((x for x in raw_catalog_items if x["clean_name"] == "whopper"), None)
    double_steakhouse = next((x for x in raw_catalog_items if x["clean_name"] == "double steakhouse"), None)
    big_king_xxl = next((x for x in raw_catalog_items if x["clean_name"] == "big king xxl"), None)
    steakhouse = next((x for x in raw_catalog_items if x["clean_name"] == "steakhouse"), None)

    whopper_menu_p = whopper["price_menu"] if whopper and whopper["price_menu"] > 0 else 9.10
    whopper_solo_p = whopper["price_alone"] if whopper else 6.50
    whopper_student_ct = round((2.00 / 135.0) * 100.0, 2)
    whopper_std_ct = round((whopper_solo_p / 135.0) * 100.0, 2)

    # Best Clean Bulk student combo: Menu Big King XXL (or Double Steakhouse) + 2€ Burger (Whopper or Steakhouse)
    base_menu_item = big_king_xxl or double_steakhouse or whopper
    extra_burger = steakhouse or whopper
    combo_menu_price = base_menu_item["price_menu"] if base_menu_item and base_menu_item["price_menu"] > 0 else 11.40
    combo_total_cost = round(combo_menu_price + 2.00, 2)
    combo_total_prot = round((base_menu_item["protein_g"] if base_menu_item else 56.0) + (extra_burger["protein_g"] if extra_burger else 37.0), 1)
    combo_total_kcal = round((base_menu_item["kcal"] if base_menu_item else 964.0) + (extra_burger["kcal"] if extra_burger else 829.0), 0)
    combo_total_fiber = round((base_menu_item["fiber_g"] if base_menu_item else 3.8) + (extra_burger["fiber_g"] if extra_burger else 3.6) + 3.5, 1)
    combo_prot_per_eur = round(combo_total_prot / combo_total_cost, 2)

    master_ks_rewards = [r for r in raw_rewards if r["tier"] == 240 and r["type"] == "MENU"]
    best_240 = max(master_ks_rewards, key=lambda x: x["effective_euro_per_crown"]) if master_ks_rewards else None

    student_analysis = {
        "description": "Arbitrage réel Offre Étudiante K0702 (1 Menu acheté = 2e burger au choix à 2,00 €)",
        "store_code": store_meta["store_code"],
        "restaurant_name": store_meta["restaurant_name"],
        "whopper_solo_price": whopper_solo_p,
        "whopper_menu_price": whopper_menu_p,
        "student_extra_burger_price": 2.00,
        "whopper_std_ct_per_crown": whopper_std_ct,
        "whopper_student_real_ct_per_crown": whopper_student_ct,
        "student_loss_pct": round((1.0 - (2.00 / whopper_solo_p)) * 100.0, 1) if whopper_solo_p > 0 else 69.2,
        "best_240_name": best_240["name"] if best_240 else "Menu King Size Master",
        "best_240_price": best_240["effective_price"] if best_240 else 14.85,
        "best_240_ct_per_crown": round(best_240["effective_euro_per_crown"] * 100.0, 2) if best_240 else 6.19,
        "clean_bulk_combo": {
            "menu_item": base_menu_item["name"] if base_menu_item else "Big King XXL",
            "menu_price": combo_menu_price,
            "extra_burger": extra_burger["name"] if extra_burger else "Steakhouse",
            "extra_price": 2.00,
            "total_cost": combo_total_cost,
            "total_protein_g": combo_total_prot,
            "total_kcal": combo_total_kcal,
            "total_fiber_g": combo_total_fiber,
            "protein_per_euro": combo_prot_per_eur,
        },
        "key_findings": [
            f"Erreur corrigée : avec l'offre étudiante (2e burger à 2,00 €), dépenser 135 couronnes sur un Whopper ({whopper_solo_p:.2f} €) ne vous fait économiser que 2,00 € réels, soit {whopper_student_ct:.2f} ct/pt (perte de valeur de {round((1 - 2.0/whopper_solo_p)*100)}% vs achat en caisse).",
            f"Pour vos achats en euros, le combo Prise de Masse Étudiant (Menu {base_menu_item['name']} à {combo_menu_price:.2f} € + {extra_burger['name']} à 2,00 €) atteint {combo_total_prot:.0f}g de protéines pour {combo_total_cost:.2f} € ({combo_prot_per_eur:.2f} g prot/€).",
            f"Gardez vos couronnes exclusivement pour le Palier 240 ({best_240['name'] if best_240 else 'Menu KS Master'} à {best_240['effective_price'] if best_240 else 14.85:.2f} € → {round(best_240['effective_euro_per_crown']*100, 2) if best_240 else 6.19:.2f} ct/pt) ou pour ajouter des burgers bœuf bonus à 40 pts (Cheeseburger/Hamburger)."
        ],
    }

    # Meta export
    meta_out = {
        **store_meta,
        "catalog_count": len(raw_catalog_items),
        "rewards_count": len(raw_rewards),
        "p95_protein_per_euro": round(p95_prot_eur, 2),
        "p95_protein_per_crown": round(p95_prot_crown, 3),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }

    # Persist to SQLite
    print(f"Writing {len(raw_catalog_items)} catalog items and {len(raw_rewards)} rewards to {DB_FILE}...")
    init_db(DB_FILE)
    insert_catalog(raw_catalog_items, DB_FILE)
    insert_rewards(raw_rewards, DB_FILE)

    # Export JSONs to data/ and src/data/
    for folder in ("data", "src/data"):
        os.makedirs(folder, exist_ok=True)
        with open(f"{folder}/catalog.json", "w", encoding="utf-8") as f:
            json.dump(raw_catalog_items, f, ensure_ascii=False, indent=2)
        with open(f"{folder}/rewards.json", "w", encoding="utf-8") as f:
            json.dump(raw_rewards, f, ensure_ascii=False, indent=2)
        with open(f"{folder}/tiers.json", "w", encoding="utf-8") as f:
            json.dump(list(tiers_summary.values()), f, ensure_ascii=False, indent=2)
        with open(f"{folder}/student_offer_analysis.json", "w", encoding="utf-8") as f:
            json.dump(student_analysis, f, ensure_ascii=False, indent=2)
        with open(f"{folder}/meta.json", "w", encoding="utf-8") as f:
            json.dump(meta_out, f, ensure_ascii=False, indent=2)

    print("Build dataset complete!")


if __name__ == "__main__":
    build_dataset()
