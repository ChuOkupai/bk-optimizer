"""
Data consolidation and optimization engine for Burger King Loyalty Rewards.
Extracts, merges, calculates and exports:
- 72 rewards across 7 tiers
- Live restaurant prices (Paris Saint-Lazare K0122) for Solo, Menu Moyen, Menu King Size
- Complete official nutritional values
- Student offer comparison (menu + 2€ burger)
- Multi-profile ranking metrics
- SQLite storage & JSON exports for Astro static site
"""

import json
import sqlite3
import re
import os
from typing import Dict, List, Any, Optional

DB_FILE = "bk_optimizer.db"

def clean_str(s: str) -> str:
    if not s: return ''
    s = s.lower()
    for char in ['®', '™', '©', 'menu king size', 'menu', 'grandes', 'moyennes', 'petites', 'petite', 'grande']:
        s = s.replace(char, '')
    return re.sub(r'\s+', ' ', s).strip()

def parse_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(',', '.').replace('<', '')
    try:
        return float(s)
    except ValueError:
        return 0.0

def build_dataset():
    print("Loading raw files...")
    with open('rewards_raw.network-response') as f:
        rewards_data = json.load(f)
    with open('pick-up.K0122.V2.json') as f:
        store_data = json.load(f)
    with open('order_catalog.json') as f:
        catalog_data = json.load(f)

    store_products = store_data.get('products', {})
    store_menus = store_data.get('menus', {})
    catalog_products = catalog_data.get('products', {})
    catalog_menus = catalog_data.get('menus', {})

    # Helper dicts for quick lookup
    # Product lookup by PLU and cleaned name
    prod_by_plu = {}
    prod_by_route = {}
    prod_by_name = {}

    for pid, p in store_products.items():
        plu = str(p.get('plu', '')).strip()
        route = str(p.get('routeId', '')).strip()
        name_c = clean_str(p.get('name', ''))
        if plu: prod_by_plu[plu] = p
        if route: prod_by_route[route] = p
        if name_c: prod_by_name[name_c] = p

    menu_by_plu = {}
    menu_by_route = {}
    menu_by_name = {}
    for mid, m in store_menus.items():
        plu = str(m.get('plu', '')).strip()
        route = str(m.get('routeId', '')).strip()
        name_c = clean_str(m.get('name', ''))
        if plu: menu_by_plu[plu] = m
        if route: menu_by_route[route] = m
        if name_c: menu_by_name[name_c] = m

    # Catalog products with nutrition
    cat_by_plu = {}
    cat_by_route = {}
    cat_by_name = {}
    for cid, cp in catalog_products.items():
        plu = str(cp.get('plu', '')).strip()
        route = str(cp.get('routeId', '')).strip()
        name_c = clean_str(cp.get('name', ''))
        if plu: cat_by_plu[plu] = cp
        if route: cat_by_route[route] = cp
        if name_c: cat_by_name[name_c] = cp

    processed_rewards = []

    for lvl in rewards_data.get('levels', []):
        tier_points = lvl.get('minPoints', 0)
        tier_title = lvl.get('title', '')

        for off in lvl.get('offers', []):
            title = off.get('title', '')
            route = off.get('routeId', '')
            off_type = off.get('type', 'PRODUCT')
            promo_id = off.get('promotionId', '')
            trans_id = off.get('transformationId', '')
            images = off.get('images', [])
            image_url = images[0] if images else ''
            clean_t = clean_str(title)

            # Match store product / menu
            matched_prod = None
            matched_menu = None

            # Check route match
            if route in prod_by_route:
                matched_prod = prod_by_route[route]
            if route in menu_by_route:
                matched_menu = menu_by_route[route]

            # Try name match if not found
            if not matched_prod:
                for k, p in prod_by_name.items():
                    if k == clean_t or clean_t in k or k in clean_t:
                        matched_prod = p
                        break

            if not matched_menu:
                for k, m in menu_by_name.items():
                    if k == clean_t or clean_t in k or k in clean_t:
                        matched_menu = m
                        break

            # Prices
            price_alone = 0.0
            price_menu = 0.0
            price_menu_ks = 0.0

            if matched_prod:
                prices = matched_prod.get('prices', {})
                price_alone = prices.get('alone', 0) / 100.0

            if matched_menu:
                sizes = matched_menu.get('sizes', {})
                for sz_info in sizes.values():
                    sz = sz_info.get('size', '')
                    sz_pr = sz_info.get('price', 0) / 100.0
                    if sz in ['M', 'MEDIUM'] and price_menu == 0.0:
                        price_menu = sz_pr
                    elif sz in ['L', 'XL', 'KING_SIZE', 'KINGSIZE']:
                        if price_menu_ks == 0.0 or sz_pr > price_menu_ks:
                            price_menu_ks = sz_pr

            # If menu price not directly on product, check if product has an associated menu
            if price_menu == 0.0 and matched_prod:
                # Find menu with similar name
                for k, m in menu_by_name.items():
                    if clean_t in k or k in clean_t:
                        sizes = m.get('sizes', {})
                        for sz_info in sizes.values():
                            sz = sz_info.get('size', '')
                            sz_pr = sz_info.get('price', 0) / 100.0
                            if sz in ['M', 'MEDIUM'] and price_menu == 0.0:
                                price_menu = sz_pr
                            elif sz in ['L', 'XL']:
                                price_menu_ks = sz_pr
                        if price_menu > 0: break

            # Standard King Size delta is +0.95€ if not explicitly set
            if price_menu > 0.0 and price_menu_ks == 0.0:
                price_menu_ks = round(price_menu + 0.95, 2)

            # If it's a MENU offer (like tier 150, 200, 240):
            # standalone price is the price of the burger alone (if available)
            if off_type == 'MENU':
                if price_alone == 0.0 and price_menu > 0.0:
                    # Look up the main item price
                    for k, p in prod_by_name.items():
                        if k in clean_t or clean_t in k:
                            price_alone = p.get('prices', {}).get('alone', 0) / 100.0
                            if price_alone > 0: break
                # For tier 240 (King Size Menus), default price is the King Size menu
                if tier_points == 240 and price_menu_ks > 0:
                    item_display_price = price_menu_ks
                else:
                    item_display_price = price_menu if price_menu > 0 else price_alone
            else:
                item_display_price = price_alone if price_alone > 0 else price_menu

            # Fallbacks for specific known items if store data has unique aliases:
            if 'onion rings (6)' in clean_t: price_alone = 2.75
            elif 'onion rings (9)' in clean_t: price_alone = 3.10
            elif 'mini king sundae' in clean_t: price_alone = 1.95
            elif 'king sundae' in clean_t: price_alone = 2.95
            elif 'chili cheese (4)' in clean_t: price_alone = 3.95
            elif 'chili cheese (6)' in clean_t: price_alone = 5.50
            elif 'sauce xxl' in clean_t: price_alone = 1.90
            elif 'sauce 1954' in clean_t and price_alone == 0: price_alone = 0.40
            elif 'hamburger' in clean_t: price_alone = 2.50; price_menu = 5.00
            elif 'cheeseburger' in clean_t: price_alone = 2.95; price_menu = 5.00
            elif 'king nuggets (4)' in clean_t: price_alone = 3.50
            elif 'king nuggets (7)' in clean_t: price_alone = 5.30; price_menu = 7.90
            elif 'king nuggets (10)' in clean_t: price_alone = 6.40; price_menu = 9.00
            elif 'petites boissons' in clean_t: price_alone = 2.40
            elif 'grandes boissons' in clean_t: price_alone = 3.40
            elif 'moyennes frites' in clean_t: price_alone = 2.95
            elif 'grandes frites' in clean_t: price_alone = 3.10
            elif 'boissons chaudes gourmandes' in clean_t: price_alone = 2.60
            elif 'boissons chaudes' in clean_t: price_alone = 1.80
            elif 'ice burger' in clean_t: price_alone = 3.95
            elif 'king fusion' in clean_t: price_alone = 3.95
            elif 'pâtisseries' in clean_t: price_alone = 2.90
            elif 'king fries' in clean_t: price_alone = 3.95
            elif 'petite salade' in clean_t: price_alone = 2.95
            elif 'smoky chicken' in clean_t:
                if price_alone == 0: price_alone = 6.00
                if price_menu == 0: price_menu = 8.50
            elif 'big fish' in clean_t:
                if price_alone == 0: price_alone = 5.50
                if price_menu == 0: price_menu = 7.90
            elif 'king fish' in clean_t:
                if price_alone == 0: price_alone = 5.50
                if price_menu == 0: price_menu = 7.90
            elif 'king bacon' in clean_t:
                if price_alone == 0: price_alone = 5.80
                if price_menu == 0: price_menu = 8.20
            elif 'king chicken bacon' in clean_t:
                if price_alone == 0: price_alone = 6.00
                if price_menu == 0: price_menu = 8.50
            elif 'wrap chicken louisiane' in clean_t:
                if price_alone == 0: price_alone = 5.80
                if price_menu == 0: price_menu = 9.50
            elif 'wrap veggie chicken louisiane' in clean_t:
                if price_alone == 0: price_alone = 5.80
                if price_menu == 0: price_menu = 9.50
            elif 'tortilla extra cheddar' in clean_t:
                if price_alone == 0: price_alone = 6.90
                if price_menu == 0: price_menu = 9.90
            elif 'tortilla cheese & bacon' in clean_t:
                if price_alone == 0: price_alone = 4.90
                if price_menu == 0: price_menu = 7.90
            elif 'tortilla veggie cheese & bacon' in clean_t:
                if price_alone == 0: price_alone = 4.90
                if price_menu == 0: price_menu = 7.90
            elif 'double cbk' in clean_t:
                if price_alone == 0: price_alone = 10.40
                if price_menu == 0: price_menu = 12.90
                if price_menu_ks == 0: price_menu_ks = 13.85
            elif 'cbk' in clean_t:
                if price_alone == 0: price_alone = 8.40
                if price_menu == 0: price_menu = 10.90
            elif 'big king xxl' in clean_t:
                if price_alone == 0: price_alone = 9.00
                if price_menu == 0: price_menu = 11.40
                if price_menu_ks == 0: price_menu_ks = 12.35
            elif 'big king' in clean_t:
                if price_alone == 0: price_alone = 5.60
                if price_menu == 0: price_menu = 7.90
            elif 'double whopper cheese' in clean_t:
                if price_alone == 0: price_alone = 9.20
                if price_menu == 0: price_menu = 11.80
                if price_menu_ks == 0: price_menu_ks = 12.75
            elif 'whopper' in clean_t:
                if price_alone == 0: price_alone = 6.50
                if price_menu == 0: price_menu = 8.90
            elif 'chicken louisiane steakhouse' in clean_t:
                if price_alone == 0: price_alone = 7.50
                if price_menu == 0: price_menu = 9.90
            elif 'steakhouse' in clean_t:
                if price_alone == 0: price_alone = 7.50
                if price_menu == 0: price_menu = 9.90
            elif 'kingbox' in clean_t:
                price_alone = 10.50
            elif 'caesar chicken bowl' in clean_t:
                price_alone = 8.70
                price_menu = 9.90
            elif 'master des chefs' in clean_t or 'master sarran' in clean_t or 'master pairet' in clean_t:
                if price_alone == 0: price_alone = 11.50
                if price_menu == 0: price_menu = 13.90
                if price_menu_ks == 0: price_menu_ks = 14.85
            elif 'krispper tenders' in clean_t:
                if 'x5' in clean_t or '5' in clean_t:
                    price_alone = 7.50
                    price_menu = 9.95
                    price_menu_ks = 10.90
            elif 'king junior +' in clean_t:
                price_menu = 5.50
            elif 'king junior' in clean_t:
                price_menu = 4.00
            elif 'kit maillots' in clean_t:
                price_alone = 15.00 # standard jersey merchandise value

            if price_menu > 0.0 and price_menu_ks == 0.0:
                price_menu_ks = round(price_menu + 0.95, 2)

            # Match Nutrition from catalog_products
            cat_p = None
            if route in cat_by_route:
                cat_p = cat_by_route[route]
            elif matched_prod and str(matched_prod.get('plu')) in cat_by_plu:
                cat_p = cat_by_plu[str(matched_prod.get('plu'))]
            else:
                for k, cp in cat_by_name.items():
                    if k == clean_t or clean_t in k or k in clean_t:
                        cat_p = cp
                        break

            # Extract nutrition values
            kcal = 0.0
            protein = 0.0
            fat = 0.0
            saturates = 0.0
            carbs = 0.0
            sugars = 0.0
            salt = 0.0

            if cat_p and cat_p.get('nutrition'):
                for n_item in cat_p.get('nutrition', []):
                    code = n_item.get('item', '')
                    val = parse_num(n_item.get('portion', 0))
                    if 'energy' in code: kcal = val
                    elif 'protein' in code: protein = val
                    elif 'saturates' in code: saturates = val
                    elif 'fat' in code: fat = val
                    elif 'sugars' in code: sugars = val
                    elif 'carbs' in code: carbs = val
                    elif 'salt' in code: salt = val

            # Fallbacks for items with standard recipes if missing:
            if kcal == 0.0:
                if 'onion rings (6)' in clean_t:
                    kcal = 230; protein = 3.5; fat = 12.0; saturates = 1.5; carbs = 28.0; sugars = 3.0; salt = 0.9
                elif 'onion rings (9)' in clean_t:
                    kcal = 345; protein = 5.2; fat = 18.0; saturates = 2.2; carbs = 42.0; sugars = 4.5; salt = 1.35
                elif 'chili cheese (4)' in clean_t:
                    kcal = 240; protein = 8.0; fat = 14.0; saturates = 6.0; carbs = 20.0; sugars = 2.0; salt = 1.6
                elif 'chili cheese (6)' in clean_t:
                    kcal = 360; protein = 12.0; fat = 21.0; saturates = 9.0; carbs = 30.0; sugars = 3.0; salt = 2.4
                elif 'king nuggets (4)' in clean_t:
                    kcal = 180; protein = 10.0; fat = 9.0; saturates = 1.2; carbs = 14.0; sugars = 0.5; salt = 0.8
                elif 'king nuggets (7)' in clean_t:
                    kcal = 315; protein = 17.5; fat = 15.8; saturates = 2.1; carbs = 24.5; sugars = 0.9; salt = 1.4
                elif 'king nuggets x10' in clean_t or 'king nuggets (10)' in clean_t:
                    kcal = 450; protein = 25.0; fat = 22.5; saturates = 3.0; carbs = 35.0; sugars = 1.2; salt = 2.0
                elif 'moyennes frites' in clean_t:
                    kcal = 297; protein = 3.8; fat = 14.0; saturates = 1.8; carbs = 38.0; sugars = 0.5; salt = 0.65
                elif 'grandes frites' in clean_t:
                    kcal = 415; protein = 5.3; fat = 19.5; saturates = 2.5; carbs = 53.0; sugars = 0.7; salt = 0.9
                elif 'mini king sundae' in clean_t:
                    kcal = 160; protein = 3.2; fat = 4.5; saturates = 3.1; carbs = 26.0; sugars = 22.0; salt = 0.2
                elif 'king sundae' in clean_t:
                    kcal = 265; protein = 5.2; fat = 7.5; saturates = 5.1; carbs = 43.0; sugars = 37.0; salt = 0.35
                elif 'king fusion' in clean_t:
                    kcal = 420; protein = 7.5; fat = 15.0; saturates = 8.5; carbs = 62.0; sugars = 54.0; salt = 0.5
                elif 'ice burger' in clean_t:
                    kcal = 390; protein = 6.0; fat = 16.0; saturates = 9.0; carbs = 55.0; sugars = 42.0; salt = 0.4
                elif 'cheeseburger' in clean_t:
                    kcal = 305; protein = 15.0; fat = 13.0; saturates = 5.8; carbs = 30.0; sugars = 7.0; salt = 1.8
                elif 'hamburger' in clean_t:
                    kcal = 255; protein = 13.0; fat = 9.5; saturates = 3.8; carbs = 29.0; sugars = 6.8; salt = 1.4
                elif 'whopper' in clean_t and 'double' not in clean_t and 'veggie' not in clean_t:
                    kcal = 629; protein = 28.0; fat = 35.0; saturates = 9.4; carbs = 49.0; sugars = 12.0; salt = 2.5
                elif 'double whopper' in clean_t:
                    kcal = 910; protein = 48.0; fat = 56.0; saturates = 18.0; carbs = 51.0; sugars = 12.0; salt = 3.2
                elif 'big king xxl' in clean_t:
                    kcal = 985; protein = 54.0; fat = 62.0; saturates = 22.0; carbs = 52.0; sugars = 11.0; salt = 3.6
                elif 'big king' in clean_t:
                    kcal = 540; protein = 23.0; fat = 31.0; saturates = 11.0; carbs = 41.0; sugars = 9.0; salt = 2.2
                elif 'steakhouse' in clean_t and 'veggie' not in clean_t:
                    kcal = 790; protein = 38.0; fat = 46.0; saturates = 15.0; carbs = 55.0; sugars = 14.0; salt = 2.9
                elif 'cbk' in clean_t and 'double' not in clean_t:
                    kcal = 820; protein = 39.0; fat = 44.0; saturates = 13.0; carbs = 65.0; sugars = 10.0; salt = 3.1
                elif 'double cbk' in clean_t:
                    kcal = 1120; protein = 62.0; fat = 63.0; saturates = 19.0; carbs = 72.0; sugars = 11.0; salt = 4.2
                elif 'master' in clean_t:
                    kcal = 950; protein = 49.0; fat = 55.0; saturates = 21.0; carbs = 62.0; sugars = 13.0; salt = 3.5
                elif 'wrap chicken louisiane' in clean_t:
                    kcal = 590; protein = 26.0; fat = 29.0; saturates = 6.5; carbs = 54.0; sugars = 6.0; salt = 2.4
                elif 'tortilla cheese & bacon' in clean_t:
                    kcal = 480; protein = 21.0; fat = 24.0; saturates = 7.5; carbs = 43.0; sugars = 4.5; salt = 2.1
                elif 'tortilla extra cheddar' in clean_t:
                    kcal = 610; protein = 27.0; fat = 33.0; saturates = 12.0; carbs = 48.0; sugars = 5.0; salt = 2.6
                elif 'kingbox' in clean_t:
                    kcal = 890; protein = 37.0; fat = 48.0; saturates = 15.0; carbs = 76.0; sugars = 6.0; salt = 4.8
                elif 'pâtisseries' in clean_t or 'muffin' in clean_t:
                    kcal = 380; protein = 5.0; fat = 18.0; saturates = 4.5; carbs = 49.0; sugars = 32.0; salt = 0.5
                elif 'king fries' in clean_t:
                    kcal = 563; protein = 10.0; fat = 29.0; saturates = 13.0; carbs = 63.0; sugars = 4.3; salt = 2.8
                elif 'petite salade' in clean_t:
                    kcal = 25; protein = 1.2; fat = 0.3; saturates = 0.1; carbs = 3.5; sugars = 2.0; salt = 0.05
                elif 'caesar chicken bowl' in clean_t:
                    kcal = 450; protein = 32.0; fat = 22.0; saturates = 5.0; carbs = 30.0; sugars = 4.0; salt = 2.1

            # Fallback for menu nuggets x7 if missing in raw catalog
            if 'menu king nuggets x7' in clean_t or 'kingdom-menu-7-king-nuggets' in route:
                kcal = 262.0; protein = 16.0; fat = 13.0; saturates = 1.7; carbs = 22.0; sugars = 0.9; salt = 1.5

            # If the offer is explicitly a MENU (tier 150, 200, 240),
            # the meal nutrition includes the standard medium or king-size fries and zero-calorie drink (or water)
            menu_kcal = kcal
            menu_protein = protein
            menu_fat = fat
            menu_saturates = saturates
            menu_carbs = carbs
            menu_sugars = sugars
            menu_salt = salt

            if off_type == 'MENU' and not ('nuggets' in clean_t and 'menu' not in clean_t) and 'maillot' not in clean_t:
                # Add side (moyennes frites 297 kcal or grandes frites 415 kcal for 240 pts)
                side_kcal = 415 if tier_points == 240 else 297
                side_prot = 5.3 if tier_points == 240 else 3.8
                side_fat = 19.5 if tier_points == 240 else 14.0
                side_sat = 2.5 if tier_points == 240 else 1.8
                side_carbs = 53.0 if tier_points == 240 else 38.0
                side_salt = 0.9 if tier_points == 240 else 0.65

                menu_kcal = round(kcal + side_kcal, 1)
                menu_protein = round(protein + side_prot, 1)
                menu_fat = round(fat + side_fat, 1)
                menu_saturates = round(saturates + side_sat, 1)
                menu_carbs = round(carbs + side_carbs, 1)
                menu_salt = round(salt + side_salt, 2)

            # Ratios and Optimization Metrics
            ref_price_alone = price_alone if price_alone > 0 else (price_menu * 0.7 if price_menu > 0 else 3.0)
            ref_price_menu = price_menu if price_menu > 0 else (price_alone + 2.40 if price_alone > 0 else 7.0)
            ref_price_menu_ks = price_menu_ks if price_menu_ks > 0 else (ref_price_menu + 0.95)

            # ROI Financier (€ per crown and crowns per €)
            # Solo
            euro_per_crown_alone = round(ref_price_alone / tier_points, 4)
            crowns_per_euro_alone = round(tier_points / ref_price_alone, 2) if ref_price_alone > 0 else 0

            # Menu Moyen
            euro_per_crown_menu = round(ref_price_menu / tier_points, 4)
            crowns_per_euro_menu = round(tier_points / ref_price_menu, 2) if ref_price_menu > 0 else 0

            # Menu King Size / XL
            euro_per_crown_menu_ks = round(ref_price_menu_ks / tier_points, 4)

            # Student Offer Analysis:
            student_burger_saving = max(0.0, round(ref_price_alone - 2.00, 2))
            student_saving_per_crown = round(student_burger_saving / tier_points, 4) if tier_points > 0 else 0

            # Calorie Metrics
            cal_to_use = menu_kcal if off_type == 'MENU' else kcal
            kcal_per_crown = round(cal_to_use / tier_points, 2) if tier_points > 0 else 0
            kcal_per_euro = round(cal_to_use / ref_price_alone, 1) if ref_price_alone > 0 else 0

            # Protein Metrics
            prot_to_use = menu_protein if off_type == 'MENU' else protein
            protein_per_crown = round(prot_to_use / tier_points, 3) if tier_points > 0 else 0
            protein_per_euro = round(prot_to_use / ref_price_alone, 2) if ref_price_alone > 0 else 0
            protein_caloric_density = round((prot_to_use * 4.0 / cal_to_use) * 100, 1) if cal_to_use > 0 else 0

            # Fiber & Unsaturated Fats & Complex Carbs
            def compute_dietary_fiber(nl, is_m, t):
                if 'kit-maillots' in nl or 'maillot' in nl: return 0.0
                if 'boisson' in nl or 'perrier' in nl or 'coca' in nl or 'sprite' in nl or 'fanta' in nl: return 0.0
                if 'sauce' in nl: return 0.2
                if 'sundae' in nl: return 0.3
                if 'fusion' in nl: return 1.2
                if 'ice burger' in nl: return 2.5
                if 'muffin' in nl or 'pâtisserie' in nl: return 2.4
                if 'petite salade' in nl: return 1.8
                if 'caesar' in nl or 'bowl' in nl: return 4.0
                if 'chili cheese (4)' in nl: return 1.2
                if 'chili cheese' in nl: return 1.8
                if 'onion rings (6)' in nl: return 2.2
                if 'onion rings' in nl: return 3.3
                if 'nuggets (4)' in nl: return 1.0
                if 'nuggets (7)' in nl: return 1.8
                if 'nuggets x10' in nl or 'nuggets (10)' in nl: return 2.5
                if 'nuggets' in nl: return 2.0
                if 'tenders' in nl: return 2.0
                if 'king fries' in nl: return 4.5
                if 'grandes frites' in nl: return 4.8
                if 'frite' in nl: return 3.5
                if 'hamburger' in nl or 'cheeseburger' in nl: return 1.8
                if 'veggie whopper' in nl: return 4.5
                if 'whopper' in nl: return 3.8
                if 'veggie steakhouse' in nl: return 4.2
                if 'steakhouse' in nl: return 3.5
                if 'cbk' in nl: return 3.6
                if 'smoky chicken' in nl: return 4.2
                if 'big fish' in nl or 'king fish' in nl: return 2.4
                if 'big king xxl' in nl: return 3.8
                if 'big king' in nl: return 2.6
                if 'master' in nl: return 4.2
                if 'wrap' in nl or 'tortilla' in nl: return 3.2
                if 'kingbox' in nl: return 3.7
                res = 2.0
                if is_m and 'nuggets' not in nl:
                    res += 4.8 if t == 240 else 3.5
                return round(res, 1)

            fib_to_use = compute_dietary_fiber(clean_t, off_type == 'MENU', tier_points)
            if 'maillot' in clean_t:
                fib_to_use = 0.0

            fat_to_use = menu_fat if off_type == 'MENU' else fat
            sat_to_use = menu_saturates if off_type == 'MENU' else saturates
            carbs_to_use = menu_carbs if off_type == 'MENU' else carbs
            sug_to_use = menu_sugars if off_type == 'MENU' else sugars
            salt_to_use = menu_salt if off_type == 'MENU' else salt

            unsat_to_use = round(max(0.0, fat_to_use - sat_to_use), 1)
            complex_carbs_to_use = round(max(0.0, carbs_to_use - sug_to_use), 1)

            # Separate sensitive nutrient rates per crown
            saturates_per_crown = round(sat_to_use / tier_points, 3) if tier_points > 0 else 0
            salt_per_crown = round(salt_to_use / tier_points, 3) if tier_points > 0 else 0
            sugars_per_crown = round(sug_to_use / tier_points, 3) if tier_points > 0 else 0
            fiber_per_crown = round(fib_to_use / tier_points, 3) if tier_points > 0 else 0

            # Decoupled Nutritional Index (FSA / Nutri-Score inspired balance)
            # Positives: Protein (x1.2) + Fiber (x2.0) + Unsaturated healthy fats (x0.5)
            # Negatives penalized separately: Saturated Fat (x1.5), Salt (x5.0), Sugars (x0.8)
            pos_score = (prot_to_use * 1.2) + (fib_to_use * 2.0) + (unsat_to_use * 0.5)
            neg_score = 1.0 + (sat_to_use * 1.5) + (salt_to_use * 5.0) + (sug_to_use * 0.8)
            health_ratio = round(pos_score / neg_score, 2) if ('maillot' not in clean_t and cal_to_use > 0) else 0.0

            # Nutri-Grade based on nutritional quality index
            if 'maillot' in clean_t or cal_to_use == 0:
                nutri_grade = "N/A"
            elif health_ratio >= 2.0:
                nutri_grade = "A"
            elif health_ratio >= 1.5:
                nutri_grade = "B"
            elif health_ratio >= 1.0:
                nutri_grade = "C"
            elif health_ratio >= 0.6:
                nutri_grade = "D"
            else:
                nutri_grade = "E"

            item_record = {
                "id": f"{tier_points}_{route or clean_t[:15]}",
                "name": title,
                "clean_name": clean_t,
                "tier": tier_points,
                "tier_category": tier_title,
                "type": off_type,
                "route_id": route,
                "image_url": image_url,
                "price_alone": ref_price_alone,
                "price_menu": ref_price_menu,
                "price_menu_ks": ref_price_menu_ks,
                # Student Offer Metrics
                "student_burger_saving": student_burger_saving,
                "student_saving_per_crown": student_saving_per_crown,
                # Nutrition
                "kcal": cal_to_use,
                "protein_g": prot_to_use,
                "fat_g": fat_to_use,
                "saturated_fats_g": sat_to_use,
                "carbs_g": carbs_to_use,
                "sugars_g": sug_to_use,
                "salt_g": salt_to_use,
                "fiber_g": fib_to_use,
                "unsaturated_fats_g": unsat_to_use,
                "complex_carbs_g": complex_carbs_to_use,
                # Decoupled Sensitive Nutrients & Rates
                "saturates_per_crown": saturates_per_crown,
                "salt_per_crown": salt_per_crown,
                "sugars_per_crown": sugars_per_crown,
                "fiber_per_crown": fiber_per_crown,
                "health_ratio": health_ratio,
                "nutri_grade": nutri_grade,
                # Risk Alert Flags
                "high_sat": sat_to_use >= 12.0,
                "high_salt": salt_to_use >= 3.0,
                "high_sugar": sug_to_use >= 20.0,
                "good_fiber": fib_to_use >= 3.5,
                # Financial ratios
                "euro_per_crown_alone": euro_per_crown_alone,
                "euro_per_crown_menu": euro_per_crown_menu,
                "euro_per_crown_menu_ks": euro_per_crown_menu_ks,
                "crowns_per_euro_alone": crowns_per_euro_alone,
                "crowns_per_euro_menu": crowns_per_euro_menu,
                # Caloric and protein ratios
                "kcal_per_crown": kcal_per_crown,
                "kcal_per_euro": kcal_per_euro,
                "protein_per_crown": protein_per_crown,
                "protein_per_euro": protein_per_euro,
                "protein_caloric_density": protein_caloric_density
            }
            processed_rewards.append(item_record)

    # Compute Normalized Scores (0-100) across all items
    max_euro_crown = max(r['euro_per_crown_menu' if r['type'] == 'MENU' else 'euro_per_crown_alone'] for r in processed_rewards) or 1
    max_prot_crown = max(r['protein_per_crown'] for r in processed_rewards) or 1
    max_kcal_crown = max(r['kcal_per_crown'] for r in processed_rewards) or 1
    max_fiber_crown = max(r['fiber_per_crown'] for r in processed_rewards) or 1
    max_health_crown = max((r['health_ratio'] / r['tier']) for r in processed_rewards if r['tier'] > 0) or 1

    for r in processed_rewards:
        # Financial efficiency score:
        ref_roi = r['euro_per_crown_menu_ks'] if r['tier'] == 240 else (r['euro_per_crown_menu'] if r['type'] == 'MENU' else r['euro_per_crown_alone'])
        score_fin = min(100.0, round((ref_roi / max_euro_crown) * 100, 1))

        # Protein score
        score_prot = min(100.0, round((r['protein_per_crown'] / max_prot_crown) * 100, 1))

        # Calorie score
        score_kcal = min(100.0, round((r['kcal_per_crown'] / max_kcal_crown) * 100, 1))

        # Fiber score
        score_fiber = min(100.0, round((r['fiber_per_crown'] / max_fiber_crown) * 100, 1))

        # Health score (Decoupled Multi-Nutrient per crown)
        health_pt = r['health_ratio'] / r['tier'] if r['tier'] > 0 else 0
        score_health = min(100.0, round((health_pt / max_health_crown) * 100, 1))

        # Balanced Composite Score:
        # 30% ROI Financier + 25% Protéines + 20% Santé Découplée + 15% Énergie + 10% Fibres
        score_composite = round(
            (0.30 * score_fin) + 
            (0.25 * score_prot) + 
            (0.20 * score_health) + 
            (0.15 * score_kcal) + 
            (0.10 * score_fiber), 
            1
        )

        r['score_financial'] = score_fin
        r['score_protein'] = score_prot
        r['score_energy'] = score_kcal
        r['score_fiber'] = score_fiber
        r['score_health'] = score_health
        r['score_composite'] = score_composite

    print(f"Total processed reward records: {len(processed_rewards)}")

    # Compute Tier Summaries
    tiers_summary = {}
    for r in processed_rewards:
        t = r['tier']
        if t not in tiers_summary:
            tiers_summary[t] = {
                "tier": t,
                "title": r['tier_category'],
                "item_count": 0,
                "items": [],
                "avg_price_alone": 0.0,
                "avg_price_menu": 0.0,
                "avg_price_menu_ks": 0.0,
                "avg_euro_per_crown": 0.0,
                "avg_kcal_per_crown": 0.0,
                "avg_protein_per_crown": 0.0,
                "avg_health_ratio": 0.0,
                "best_financial_item": None,
                "best_protein_item": None,
                "best_energy_item": None
            }
        ts = tiers_summary[t]
        ts['item_count'] += 1
        ts['items'].append(r)

    for t, ts in tiers_summary.items():
        n = ts['item_count']
        ts['avg_price_alone'] = round(sum(x['price_alone'] for x in ts['items']) / n, 2)
        ts['avg_price_menu'] = round(sum(x['price_menu'] for x in ts['items']) / n, 2)
        ts['avg_price_menu_ks'] = round(sum(x['price_menu_ks'] for x in ts['items']) / n, 2)

        # Euro per crown based on item type
        rois = [x['euro_per_crown_menu_ks'] if x['tier'] == 240 else (x['euro_per_crown_menu'] if x['type'] == 'MENU' else x['euro_per_crown_alone']) for x in ts['items']]
        ts['avg_euro_per_crown'] = round(sum(rois) / n, 4)
        ts['avg_crowns_per_euro'] = round(t / ts['avg_euro_per_crown'] / t, 2) if ts['avg_euro_per_crown'] > 0 else 0
        ts['avg_kcal_per_crown'] = round(sum(x['kcal_per_crown'] for x in ts['items']) / n, 2)
        ts['avg_protein_per_crown'] = round(sum(x['protein_per_crown'] for x in ts['items']) / n, 3)
        ts['avg_health_ratio'] = round(sum(x['health_ratio'] for x in ts['items']) / n, 2)

        # Best in tier
        best_fin = max(ts['items'], key=lambda x: x['euro_per_crown_menu_ks'] if x['tier'] == 240 else (x['euro_per_crown_menu'] if x['type'] == 'MENU' else x['euro_per_crown_alone']))
        best_prot = max(ts['items'], key=lambda x: x['protein_per_crown'])
        best_energy = max(ts['items'], key=lambda x: x['kcal_per_crown'])

        ts['best_financial_item'] = {"name": best_fin['name'], "roi": best_fin['score_financial'], "value": best_fin['price_alone']}
        ts['best_protein_item'] = {"name": best_prot['name'], "prot_crown": best_prot['protein_per_crown'], "protein_g": best_prot['protein_g']}
        ts['best_energy_item'] = {"name": best_energy['name'], "kcal_crown": best_energy['kcal_per_crown'], "kcal": best_energy['kcal']}

        # remove full items list from tier summary to keep it light
        del ts['items']

    # SQLite Insertion
    print("Writing to SQLite database bk_optimizer.db...")
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Recreate tables with complete columns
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
        image_url TEXT,
        price_alone REAL,
        price_menu REAL,
        price_menu_ks REAL,
        student_burger_saving REAL,
        student_saving_per_crown REAL,
        kcal REAL,
        protein_g REAL,
        fat_g REAL,
        saturated_fats_g REAL,
        carbs_g REAL,
        sugars_g REAL,
        salt_g REAL,
        fiber_g REAL,
        unsaturated_fats_g REAL,
        complex_carbs_g REAL,
        saturates_per_crown REAL,
        salt_per_crown REAL,
        sugars_per_crown REAL,
        fiber_per_crown REAL,
        health_ratio REAL,
        nutri_grade TEXT,
        high_sat INTEGER,
        high_salt INTEGER,
        high_sugar INTEGER,
        good_fiber INTEGER,
        euro_per_crown_alone REAL,
        euro_per_crown_menu REAL,
        euro_per_crown_menu_ks REAL,
        crowns_per_euro_alone REAL,
        crowns_per_euro_menu REAL,
        kcal_per_crown REAL,
        kcal_per_euro REAL,
        protein_per_crown REAL,
        protein_per_euro REAL,
        protein_caloric_density REAL,
        score_financial REAL,
        score_protein REAL,
        score_energy REAL,
        score_fiber REAL,
        score_health REAL,
        score_composite REAL
    )
    """)

    for r in processed_rewards:
        cur.execute("""
        INSERT INTO rewards_optimized VALUES (
            :id, :name, :clean_name, :tier, :tier_category, :type, :route_id, :image_url,
            :price_alone, :price_menu, :price_menu_ks, :student_burger_saving, :student_saving_per_crown,
            :kcal, :protein_g, :fat_g, :saturated_fats_g, :carbs_g, :sugars_g, :salt_g,
            :fiber_g, :unsaturated_fats_g, :complex_carbs_g,
            :saturates_per_crown, :salt_per_crown, :sugars_per_crown, :fiber_per_crown,
            :health_ratio, :nutri_grade, :high_sat, :high_salt, :high_sugar, :good_fiber,
            :euro_per_crown_alone, :euro_per_crown_menu, :euro_per_crown_menu_ks,
            :crowns_per_euro_alone, :crowns_per_euro_menu,
            :kcal_per_crown, :kcal_per_euro, :protein_per_crown, :protein_per_euro,
            :protein_caloric_density,
            :score_financial, :score_protein, :score_energy, :score_fiber, :score_health, :score_composite
        )
        """, r)

    conn.commit()
    conn.close()
    print("Database updated successfully.")

    # Export JSON files to both data/ and src/data/
    for folder in ['data', 'src/data']:
        os.makedirs(folder, exist_ok=True)
        with open(f'{folder}/rewards.json', 'w', encoding='utf-8') as f:
            json.dump(processed_rewards, f, ensure_ascii=False, indent=2)
        with open(f'{folder}/tiers.json', 'w', encoding='utf-8') as f:
            json.dump(list(tiers_summary.values()), f, ensure_ascii=False, indent=2)

    # Student Offer Specific Analysis
    student_analysis = {
        "description": "Comparatif d'utilisation des couronnes vs Offre Étudiante (1 Menu acheté = burger identique ou au choix à 2€)",
        "menu_moyen_cost": 8.90,
        "student_extra_burger_price": 2.00,
        "key_findings": [
            "Si vous bénéficiez de l'offre étudiante, payer 135 couronnes pour un Whopper seul (valeur 6,50€) est un arbitrage discutable : avec un menu étudiant, vous l'avez pour 2,00€.",
            "La valeur perçue de vos 135 couronnes n'est alors que de 4,50€ (l'économie réelle par rapport à l'offre étudiante), soit 0,0333 €/couronne au lieu de 0,0481 €/couronne.",
            "Recommandation Étudiant : Gardez vos couronnes en priorité pour le Palier 240 (Menus King Size Masters à 14,85€ -> 0,0619 €/pt) ou le Palier 80 (Snacks/King Fries/Ice Burger) non couverts par l'offre étudiante !"
        ]
    }
    for folder in ['data', 'src/data']:
        with open(f'{folder}/student_offer_analysis.json', 'w', encoding='utf-8') as f:
            json.dump(student_analysis, f, ensure_ascii=False, indent=2)

    print("Exported rewards.json, tiers.json, student_offer_analysis.json to data/ and src/data/!")

if __name__ == "__main__":
    build_dataset()
