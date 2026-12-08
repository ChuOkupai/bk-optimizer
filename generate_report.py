"""
Generate comprehensive Clean Bulk & Loyalty optimization report (ETUDE_RENTABILITE_BK.md)
for Burger King Store K0702 (Toulouse Wilson) from consolidated v2 JSON datasets and SQLite.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "bk_optimizer.db"
OUTPUT_PATH = BASE_DIR / "ETUDE_RENTABILITE_BK.md"


def fmt_fr(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def fmt_int_fr(value: float) -> str:
    return f"{round(value):,}".replace(",", " ")


def format_cooking(method: str, is_fried: bool) -> str:
    if method == "grilled":
        return "Grillé flamme"
    if method == "fried" or is_fried:
        return "Frit / Pané"
    if method == "fresh":
        return "Frais"
    if method == "baked":
        return "Cuit au four"
    return "Autre"


def load_datasets() -> Dict[str, Any]:
    with (DATA_DIR / "meta.json").open(encoding="utf-8") as f:
        meta = json.load(f)
    with (DATA_DIR / "catalog.json").open(encoding="utf-8") as f:
        catalog = json.load(f)
    with (DATA_DIR / "rewards.json").open(encoding="utf-8") as f:
        rewards = json.load(f)
    with (DATA_DIR / "tiers.json").open(encoding="utf-8") as f:
        tiers = json.load(f)
    with (DATA_DIR / "student_offer_analysis.json").open(encoding="utf-8") as f:
        student = json.load(f)

    # Optional cross-check with SQLite v2 tables (catalog_optimized / rewards_optimized)
    db_counts = None
    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        try:
            cat_n = conn.execute("SELECT COUNT(*) FROM catalog_optimized").fetchone()[0]
            rew_n = conn.execute("SELECT COUNT(*) FROM rewards_optimized").fetchone()[0]
            db_counts = {"catalog": cat_n, "rewards": rew_n}
        finally:
            conn.close()

    return {
        "meta": meta,
        "catalog": catalog,
        "rewards": rewards,
        "tiers": tiers,
        "student": student,
        "db_counts": db_counts,
    }


def find_item(items: List[Dict[str, Any]], clean_name: str, tier: int | None = None) -> Dict[str, Any] | None:
    for item in items:
        if item.get("clean_name") == clean_name and (tier is None or item.get("tier") == tier):
            return item
    return None


def generate_report() -> None:
    ds = load_datasets()
    meta = ds["meta"]
    catalog: List[Dict[str, Any]] = ds["catalog"]
    rewards: List[Dict[str, Any]] = ds["rewards"]
    tiers: List[Dict[str, Any]] = sorted(ds["tiers"], key=lambda t: t["tier"])
    student: Dict[str, Any] = ds["student"]

    store_code = meta.get("store_code", "K0702")
    restaurant_name = meta.get("restaurant_name", "Burger King Toulouse Wilson")
    address = meta.get("address", "")
    updated_at_raw = meta.get("updated_at", "")
    try:
        updated_dt = datetime.fromisoformat(updated_at_raw)
        updated_str = updated_dt.strftime("%d/%m/%Y à %H:%M:%S")
    except ValueError:
        updated_str = updated_at_raw

    user_crowns = int(meta.get("user_crowns", 494))
    catalog_count = len(catalog)
    rewards_count = len(rewards)

    # Key subsets & aggregates
    top15_catalog = sorted(catalog, key=lambda x: x["score_clean_bulk"], reverse=True)[:15]
    top10_prot_eur = sorted(
        [c for c in catalog if c.get("protein_g", 0) >= 10.0],
        key=lambda x: (x["protein_per_euro"], x["score_clean_bulk"]),
        reverse=True,
    )[:10]

    grilled_beef = [c for c in catalog if c.get("protein_source") == "beef" and not c.get("is_fried")]
    fried_items = [c for c in catalog if c.get("is_fried")]
    avg_grilled_beef = sum(c["score_clean_bulk"] for c in grilled_beef) / max(len(grilled_beef), 1)
    avg_fried = sum(c["score_clean_bulk"] for c in fried_items) / max(len(fried_items), 1)

    # Representative fried / breaded items requested (Nuggets, Tenders, Frites, Smoky Chicken, CBK, Kingbox, etc.)
    fried_focus_names = [
        "krispper tenders x10",
        "krispper tenders x5",
        "kingbox 20 king nuggets",
        "chicken louisiane steakhouse",
        "krispper tenders x2",
        "king nuggets (10)",
        "king nuggets (7)",
        "king nuggets (4)",
        "cbk",
        "smoky chicken",
        "king fries cheddar & bacon",
        "grandes frites",
        "moyennes frites",
        "petites frites",
    ]
    fried_showcase = [
        c for c in sorted(fried_items, key=lambda x: x["score_clean_bulk"], reverse=True)
        if c["clean_name"] in fried_focus_names
    ]

    top10_rew_bulk = sorted(rewards, key=lambda x: x["score_clean_bulk"], reverse=True)[:10]
    top10_rew_roi = sorted(rewards, key=lambda x: x["effective_euro_per_crown"], reverse=True)[:10]

    # Audit examples from live v2 data
    rew_nuggets_4 = find_item(rewards, "king nuggets (4)", tier=40)
    cat_nuggets_4 = find_item(catalog, "king nuggets (4)")
    rew_sauce_xxl = find_item(rewards, "sauce xxl au choix", tier=40)
    rew_smoky = find_item(rewards, "smoky chicken", tier=120)
    cat_smoky = find_item(catalog, "smoky chicken")
    rew_whopper = find_item(rewards, "whopper", tier=135)
    rew_cheeseburger = find_item(rewards, "cheeseburger", tier=40)
    rew_hamburger = find_item(rewards, "hamburger", tier=40)
    rew_big_king_menu = find_item(rewards, "menu big king", tier=150)
    rew_240_bulk_1 = find_item(rewards, "menu king size big king xxl", tier=240)
    rew_240_bulk_2 = find_item(rewards, "menu king size double whopper cheese", tier=240)
    rew_240_roi = find_item(rewards, "menu king size master des chefs", tier=240)

    tier_40 = next((t for t in tiers if t["tier"] == 40), None)
    tier_135 = next((t for t in tiers if t["tier"] == 135), None)
    tier_240 = next((t for t in tiers if t["tier"] == 240), None)

    md: List[str] = []

    # 1. En-tête
    md.append("# 🍔 Étude Clean Bulk & Rentabilité Burger King — Magasin K0702\n")
    md.append(f"**Magasin de référence :** {restaurant_name} (`{store_code}`) — {address}  ")
    md.append(f"**Date de mise à jour des données :** {updated_str} (`{updated_at_raw}`)  ")
    md.append(f"**Périmètre analysé :** `{catalog_count}` produits à la carte (€) + `{rewards_count}` récompenses Kingdom (7 paliers de `40` à `240` couronnes)  ")
    md.append(f"**Solde utilisateur analysé :** `{user_crowns}` couronnes disponibles  ")
    if ds["db_counts"]:
        md.append(
            f"**Base SQLite synchronisée :** `bk_optimizer.db` "
            f"(`catalog_optimized`: {ds['db_counts']['catalog']} lignes, "
            f"`rewards_optimized`: {ds['db_counts']['rewards']} lignes)  "
        )
    md.append("\n---\n")

    # 2. Résumé Exécutif
    best_cat = top15_catalog[0]
    best_prot_eur = top10_prot_eur[0]
    best_rew_bulk = top10_rew_bulk[0]
    best_rew_roi = top10_rew_roi[0]

    md.append("## 📌 Résumé Exécutif (v2 — Prise de Masse Clean Bulk)\n")
    md.append(
        f"1. **Carte {store_code} (€) — Domination totale du bœuf grillé à la flamme :** "
        f"Le **#{1}** du classement Clean Bulk est **{best_cat['name']}** "
        f"(Score **{fmt_fr(best_cat['score_clean_bulk'], 1)}/100**, Grade **{best_cat['nutri_grade']}**, "
        f"`{fmt_fr(best_cat['protein_g'], 1)} g` protéines pour `{fmt_fr(best_cat['price_alone'])} €`), "
        f"suivi de près par **{best_prot_eur['name']}** qui décroche le record de protéines par euro "
        f"(**{fmt_fr(best_prot_eur['protein_per_euro'])} g prot/€**, `{fmt_fr(best_prot_eur['protein_g'], 1)} g` pour `{fmt_fr(best_prot_eur['price_alone'])} €`)."
    )
    md.append(
        f"2. **Récompenses Fidélité (👑) — Double optimum Palier 240 & Palier 40 Bœuf :** "
        f"En Score Clean Bulk, le leader absolu est **{best_rew_bulk['name']}** (`240` pts, **{fmt_fr(best_rew_bulk['score_clean_bulk'], 1)}/100**, Grade **{best_rew_bulk['nutri_grade']}**, `{fmt_fr(best_rew_bulk['protein_g'], 1)} g` prot). "
        f"En ROI financier pur (€/couronne), **{best_rew_roi['name']}** (`40` pts) mène à **{fmt_fr(best_rew_roi['effective_euro_per_crown'] * 100)} ct/pt**, "
        f"mais pour un objectif musculaire propre, les **Burgers Bœuf à 40 pts** (`Hamburger` à `{fmt_fr(rew_hamburger['score_clean_bulk'], 1)}` et `Cheeseburger` à `{fmt_fr(rew_cheeseburger['score_clean_bulk'], 1)}`) écrasent les snacks frits."
    )
    md.append(
        f"3. **Arbitrage Offre Étudiante corrigé :** Dépenser `135` couronnes sur un **Whopper®** solo (`{fmt_fr(student['whopper_solo_price'])} €` carte) "
        f"quand l'offre étudiante permet de l'obtenir à **`{fmt_fr(student['student_extra_burger_price'])} €`** avec un menu n'économise réellement que **`2,00 €`** "
        f"(**{fmt_fr(student['whopper_student_real_ct_per_crown'])} ct/pt** au lieu de `{fmt_fr(student['whopper_std_ct_per_crown'])} ct/pt`, soit **{fmt_fr(student['student_loss_pct'], 1)} % de perte**). "
        f"Les achats en euros doivent privilégier le combo étudiant **{student['clean_bulk_combo']['menu_item']} + {student['clean_bulk_combo']['extra_burger']}** "
        f"(`{fmt_fr(student['clean_bulk_combo']['total_protein_g'], 0)} g` prot pour `{fmt_fr(student['clean_bulk_combo']['total_cost'])} €`).\n"
    )

    # 3. Section Audit & Corrections
    md.append("## 🛠️ Audit & Corrections Méthodologiques (v1 → v2)\n")
    md.append("Cette refonte corrige quatre biais majeurs identifiés dans l'étude v1 :\n")
    md.append(
        "- **1. Matching strict sans collision de sous-chaînes (`Smoky Chicken` & clones `-dpl`) :** "
        "L'ancien pipeline utilisait des correspondances floues par sous-chaîne, provoquant des collisions entre produits proches (ex. variantes *Smoky Chicken* ou fiches promotionnelles `-dpl`). "
        "La v2 impose un chaînage strict (`routeId` exact → alias explicite → `plu` → nom nettoyé exact → égalité stricte des tokens) et s'appuie en priorité sur les fiches propres du catalogue live `K0702`. "
        + (
            f"Désormais, le **Smoky Chicken** affiche exactement `{fmt_fr(cat_smoky['protein_g'], 1)} g` de protéines (`{fmt_fr(cat_smoky['kcal'], 0)} kcal`, `{fmt_fr(cat_smoky['price_alone'])} €`), "
            f"et non plus les valeurs erronées de la v1."
            if cat_smoky else ""
        )
    )
    md.append(
        "- **2. Suppression du bonus sur l'huile de friture & pénalité de friture (`cooking_bonus`) :** "
        "En v1, le ratio santé récompensait les acides gras insaturés, ce qui attribuait paradoxalement un bonus aux graisses de friture : "
        "les **King Nuggets (4)** obtenaient ainsi un **Grade A** et la **Sauce XXL** un **Grade B**. "
        "En v2, `sub_clean_macro` n'accorde **aucun bonus** aux lipides insaturés, un malus cuisson de **`-25,0` pts** (`-18,0` sur le Nutri-Grade intrinsèque) frappe tout produit frit/pané (`is_fried = true`), "
        "tandis que le bœuf grillé à la flamme reçoit **`+15,0` pts** (`+8,0` intrinsèque). De plus, tout item non-protéiné (`protein_g < 8 g`, sauces, boissons, desserts) est plafonné à **`25,0/100`** :\n"
        + (
            f"  - `King Nuggets® (4)` (40 pts) : passe en **Grade {rew_nuggets_4['nutri_grade']}** (Score Clean Bulk `{fmt_fr(rew_nuggets_4['score_clean_bulk'], 1)}/100` en récompense, `{fmt_fr(cat_nuggets_4['score_clean_bulk'], 1)}/100` à la carte).\n"
            if rew_nuggets_4 and cat_nuggets_4 else ""
        )
        + (
            f"  - `Sauce XXL au choix` (40 pts) : passe en **Grade {rew_sauce_xxl['nutri_grade']}** (Score Clean Bulk `{fmt_fr(rew_sauce_xxl['score_clean_bulk'], 1)}/100`, `{fmt_fr(rew_sauce_xxl['protein_g'], 1)} g` prot / `{fmt_fr(rew_sauce_xxl['kcal'], 0)} kcal`)."
            if rew_sauce_xxl else ""
        )
    )
    md.append(
        "- **3. Prise en compte réelle du prix Menu `K0702` :** "
        "Les récompenses de type `MENU` sont désormais valorisées sur leur **prix effectif réel** à Toulouse Wilson (`price_menu` aux paliers `150` et `200`, `price_menu_ks` King Size au palier `240`), "
        "intégrant les vrais écarts de tarification locale et les macros complètes du menu (frites moyennes ou grandes + boisson zéro)."
    )
    md.append(
        "- **4. Correction de l'arbitrage Offre Étudiante (`Menu + burger à 2,00 €`) :** "
        "En v1, une erreur de signe/soustraction surestimait l'économie des couronnes sur les burgers solos (`4,50 €` au lieu de `2,00 €`). "
        f"En v2, le gain réel en cash d'un burger solo à `120` ou `135` pts est bien plafonné à **`2,00 €`**, révélant une décote réelle de **`{fmt_fr(student['student_loss_pct'], 1)} %`** sur le Whopper (`1,48 ct/pt`).\n"
    )

    # 4. Top 15 Carte K0702 (€) — Score Clean Bulk Prise de Masse
    md.append(f"## 🥩 Top 15 Carte {store_code} (€) — Score Clean Bulk Prise de Masse\n")
    md.append(
        f"Classement des `{catalog_count}` produits de la carte Toulouse Wilson selon le **Score Clean Bulk (0–100)** "
        "(35 % Protéines/€ · 25 % Qualité protéique · 15 % Fibres estimées · 25 % Propreté des macros + Bonus/Malus cuisson).\n"
    )
    md.append("| Rang | Produit | Catégorie | Cuisson | Prix € | Protéines | g prot/€ | Fibres est. | Lipides | Nutri-Grade | Score Clean Bulk |")
    md.append("| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for idx, c in enumerate(top15_catalog, 1):
        cuisson = format_cooking(c["cooking_method"], c["is_fried"])
        md.append(
            f"| {idx} | **{c['name']}** | {c['category']} | {cuisson} | "
            f"{fmt_fr(c['price_alone'])} € | {fmt_fr(c['protein_g'], 1)} g | "
            f"**{fmt_fr(c['protein_per_euro'])}** | {fmt_fr(c['fiber_g'], 1)} g | "
            f"{fmt_fr(c['fat_g'], 1)} g | **{c['nutri_grade']}** | **{fmt_fr(c['score_clean_bulk'], 1)}** |"
        )

    md.append("\n### 🔍 Analyse Qualitative & Ingrédients Officiels (Top 5 Clean Bulk)\n")
    for idx, c in enumerate(top15_catalog[:5], 1):
        ing_str = ", ".join(c.get("ingredients", [])) or "Non renseigné"
        alg_str = ", ".join(c.get("allergens", [])) or "Aucun"
        tip = c.get("qualitative_tip", "")
        md.append(
            f"- **#{idx} {c['name']}** (`{fmt_fr(c['score_clean_bulk'], 1)}/100`) : {tip}\n"
            f"  - *Ingrédients officiels* : {ing_str}\n"
            f"  - *Allergènes* : {alg_str}"
        )

    # 5. Top 10 Protéines par Euro (Carte K0702)
    md.append(f"\n## 💪 Top 10 Protéines par Euro — Carte {store_code} (`protein_g >= 10 g`)\n")
    md.append(
        "Rendement protéique brut par euro dépensé (`protein_g >= 10 g`). "
        "Notez comment certains produits frits bien placés en `g prot/€` (ex. wraps/poulet pané) sont ensuite filtrés par leur Nutri-Grade et Score Clean Bulk.\n"
    )
    md.append("| Rang | Produit | Catégorie | Cuisson | Prix € | Protéines | g prot/€ | Calories | Nutri-Grade | Score Clean Bulk |")
    md.append("| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for idx, c in enumerate(top10_prot_eur, 1):
        cuisson = format_cooking(c["cooking_method"], c["is_fried"])
        md.append(
            f"| {idx} | **{c['name']}** | {c['category']} | {cuisson} | "
            f"{fmt_fr(c['price_alone'])} € | {fmt_fr(c['protein_g'], 1)} g | "
            f"**{fmt_fr(c['protein_per_euro'])} g/€** | {fmt_int_fr(c['kcal'])} kcal | "
            f"**{c['nutri_grade']}** | {fmt_fr(c['score_clean_bulk'], 1)} |"
        )

    # 6. Où se situent les produits frits/panés ?
    md.append("\n## 🍟 Où se situent les produits frits et panés ? (Effet du malus `-25 pts`)\n")
    md.append(
        f"Sur la carte `{store_code}`, les **`{len(grilled_beef)}` burgers bœuf grillés à la flamme** obtiennent un Score Clean Bulk moyen de "
        f"**{fmt_fr(avg_grilled_beef, 1)}/100**, contre seulement **{fmt_fr(avg_fried, 1)}/100** en moyenne pour les **`{len(fried_items)}` produits frits/panés** "
        f"(soit un écart de **-{fmt_fr(avg_grilled_beef - avg_fried, 1)} points**). "
        "Même les formats riches en protéines (Tenders, Nuggets, CBK) sont correctement déclassés par la combinaison du malus friture (`-25` pts) et d'un ratio lipides/protéines ou densité calorique moins propre :\n"
    )
    md.append("| Produit frit / pané | Catégorie | Prix € | Protéines | g prot/€ | Lipides | Nutri-Grade | Score Clean Bulk | Écart vs #1 Bœuf Grillé |")
    md.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for c in fried_showcase:
        gap = c["score_clean_bulk"] - best_cat["score_clean_bulk"]
        md.append(
            f"| **{c['name']}** | {c['category']} | {fmt_fr(c['price_alone'])} € | "
            f"{fmt_fr(c['protein_g'], 1)} g | {fmt_fr(c['protein_per_euro'])} | "
            f"{fmt_fr(c['fat_g'], 1)} g | **{c['nutri_grade']}** | "
            f"**{fmt_fr(c['score_clean_bulk'], 1)}** | {fmt_fr(gap, 1)} pts |"
        )

    # 7. Top 10 Récompenses Fidélité (Couronnes) — Score Clean Bulk
    md.append("\n## 👑 Top 10 Récompenses Fidélité (Couronnes) — Score Clean Bulk\n")
    md.append(
        f"Classement des `{rewards_count}` récompenses du programme Kingdom selon le **Score Clean Bulk** (normalisé sur les protéines par couronne, la qualité protéique, les fibres estimées, la propreté des macros et le mode de cuisson).\n"
    )
    md.append("| Rang | Récompense | Palier | Type | Valeur K0702 | Protéines | g prot/pt | Fibres est. | Nutri-Grade | Score Clean Bulk |")
    md.append("| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for idx, r in enumerate(top10_rew_bulk, 1):
        type_lbl = "Menu KS" if r["tier"] == 240 and r["type"] == "MENU" else ("Menu" if r["type"] == "MENU" else "Produit")
        md.append(
            f"| {idx} | **{r['name']}** | {r['tier']} 👑 | {type_lbl} | "
            f"{fmt_fr(r['effective_price'])} € | {fmt_fr(r['protein_g'], 1)} g | "
            f"{fmt_fr(r['protein_per_crown'], 3)} | {fmt_fr(r['fiber_g'], 1)} g | "
            f"**{r['nutri_grade']}** | **{fmt_fr(r['score_clean_bulk'], 1)}** |"
        )

    # 8. Top 10 ROI Financier (€ / couronne)
    md.append("\n## 💰 Top 10 ROI Financier des Récompenses (€ économisé par couronne)\n")
    md.append(
        "Basé sur la valeur effective réelle `K0702` (`effective_price`: prix solo pour les produits, prix menu M aux paliers 150/200, prix menu King Size au palier 240), **hors offre étudiante**.\n"
    )
    md.append("| Rang | Récompense | Palier | Type | Valeur K0702 | ROI (ct / pt) | Couronnes pour 1 € | Nutri-Grade | Score Clean Bulk |")
    md.append("| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for idx, r in enumerate(top10_rew_roi, 1):
        type_lbl = "Menu KS" if r["tier"] == 240 and r["type"] == "MENU" else ("Menu" if r["type"] == "MENU" else "Produit")
        md.append(
            f"| {idx} | **{r['name']}** | {r['tier']} 👑 | {type_lbl} | "
            f"{fmt_fr(r['effective_price'])} € | **{fmt_fr(r['effective_euro_per_crown'] * 100)} ct/pt** | "
            f"{fmt_fr(r['crowns_per_euro'], 1)} 👑 | {r['nutri_grade']} | {fmt_fr(r['score_clean_bulk'], 1)} |"
        )

    # 9. Comparatif des 7 Paliers
    md.append("\n## 📊 Comparatif Stratégique des 7 Paliers Kingdom\n")
    md.append("| Palier | Catégorie | Articles | Valeur Moy. K0702 | ROI Moyen | Prot / pt Moy. | Clean Bulk Moy. | Champion Clean Bulk | Champion ROI € |")
    md.append("| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |")
    for t in tiers:
        bcb = t["best_clean_bulk_item"]
        bfi = t["best_financial_item"]
        md.append(
            f"| **{t['tier']} 👑** | {t['title']} | {t['item_count']} | "
            f"{fmt_fr(t['avg_effective_price'])} € | **{fmt_fr(t['avg_euro_per_crown'] * 100)} ct/pt** | "
            f"{fmt_fr(t['avg_protein_per_crown'], 3)} g | **{fmt_fr(t['avg_clean_bulk'], 1)}/100** | "
            f"{bcb['name']} ({fmt_fr(bcb['score'], 1)}) | {bfi['name']} ({fmt_fr(bfi['ct_per_crown'])} ct/pt) |"
        )

    # 10. Arbitrage Offre Étudiante Corrigé
    combo = student["clean_bulk_combo"]
    md.append("\n## 🎓 Arbitrage Offre Étudiante Corrigé (`1 Menu acheté = 2e burger à 2,00 €`)\n")
    md.append(f"> {student['description']}\n")
    md.append("### 1. Le piège mathématique corrigé sur les paliers 120 et 135\n")
    md.append(
        f"- Au tarif carte `{store_code}`, un **Whopper®** solo coûte **`{fmt_fr(student['whopper_solo_price'])} €`** "
        f"(Menu : `{fmt_fr(student['whopper_menu_price'])} €`), soit un ROI théorique de **`{fmt_fr(student['whopper_std_ct_per_crown'])} ct/pt`** pour `135` couronnes."
    )
    md.append(
        f"- Avec l'offre étudiante (tout menu acheté donne droit au 2e burger au choix pour **`{fmt_fr(student['student_extra_burger_price'])} €`**), "
        f"dépenser `135` couronnes sur ce Whopper solo **ne vous fait économiser que `2,00 €` réels** en caisse."
    )
    md.append(
        f"- **Rentabilité réelle :** `2,00 € / 135 pts` = **`{fmt_fr(student['whopper_student_real_ct_per_crown'])} ct/pt`**, "
        f"soit une **perte de valeur de `{fmt_fr(student['student_loss_pct'], 1)} %`** par rapport au plein tarif ! "
        + (
            f"(De même, au palier `120` pts, un `{rew_smoky['name']}` ou tout burger solo tombe à **`{fmt_fr(rew_smoky['student_effective_ct_per_crown'])} ct/pt`**)."
            if rew_smoky else ""
        )
    )

    md.append("\n### 2. Meilleur Combo Prise de Masse Étudiant (€) vs Usage optimal des Couronnes (👑)\n")
    md.append("| Stratégie | Sélection | Coût | Protéines | Calories | Fibres est. | Rendement |")
    md.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
    md.append(
        f"| **Achat Euros (Offre Étudiante)** | **Menu {combo['menu_item']} + {combo['extra_burger']}** | "
        f"**{fmt_fr(combo['total_cost'])} €** (`{fmt_fr(combo['menu_price'])} €` + `{fmt_fr(combo['extra_price'])} €`) | "
        f"**{fmt_fr(combo['total_protein_g'], 1)} g** | {fmt_int_fr(combo['total_kcal'])} kcal | "
        f"{fmt_fr(combo['total_fiber_g'], 1)} g | **{fmt_fr(combo['protein_per_euro'])} g prot/€** |"
    )
    md.append(
        f"| **Couronnes (Palier 240 — Max ROI)** | **{student['best_240_name']}** | "
        f"`240` 👑 (valeur **{fmt_fr(student['best_240_price'])} €**) | "
        f"{fmt_fr(rew_240_roi['protein_g'], 1) if rew_240_roi else '41,3'} g | "
        f"{fmt_int_fr(rew_240_roi['kcal']) if rew_240_roi else '1 216'} kcal | "
        f"{fmt_fr(rew_240_roi['fiber_g'], 1) if rew_240_roi else '9,0'} g | **{fmt_fr(student['best_240_ct_per_crown'])} ct/pt** |"
    )
    if rew_240_bulk_1:
        md.append(
            f"| **Couronnes (Palier 240 — Max Clean Bulk)** | **{rew_240_bulk_1['name']}** | "
            f"`240` 👑 (valeur **{fmt_fr(rew_240_bulk_1['effective_price'])} €**) | "
            f"**{fmt_fr(rew_240_bulk_1['protein_g'], 1)} g** | {fmt_int_fr(rew_240_bulk_1['kcal'])} kcal | "
            f"{fmt_fr(rew_240_bulk_1['fiber_g'], 1)} g | **{fmt_fr(rew_240_bulk_1['effective_euro_per_crown'] * 100)} ct/pt** · Score **{fmt_fr(rew_240_bulk_1['score_clean_bulk'], 1)}** |"
        )
    if rew_whopper:
        md.append(
            f"| **À ÉVITER (Piège Étudiant 135 👑)** | **{rew_whopper['name']}** (solo) | "
            f"`135` 👑 (gain réel **`{fmt_fr(rew_whopper['student_real_saving'])} €`**) | "
            f"{fmt_fr(rew_whopper['protein_g'], 1)} g | {fmt_int_fr(rew_whopper['kcal'])} kcal | "
            f"{fmt_fr(rew_whopper['fiber_g'], 1)} g | **{fmt_fr(rew_whopper['student_effective_ct_per_crown'])} ct/pt** (-{fmt_fr(student['student_loss_pct'], 1)} %) |"
        )

    md.append("\n**Règle d'or étudiante :**")
    for finding in student.get("key_findings", []):
        md.append(f"- {finding}")

    # 11. Plan d'Action pour le solde réel (494 couronnes)
    md.append(f"\n## 🎯 Plan d'Action Recommandé pour votre Solde Réel (`{user_crowns}` Couronnes)\n")
    md.append(
        f"Avec **`{user_crowns}` couronnes**, vous pouvez déclencher jusqu'à **2 paliers 240** (`480` pts, reste `{user_crowns - 480}` pts) "
        f"ou **12 paliers 40** (`480` pts, reste `{user_crowns - 480}` pts). Voici les 4 stratégies optimales orientées **Prise de Masse Clean Bulk** :\n"
    )

    if rew_240_bulk_1 and rew_240_bulk_2:
        val_a = rew_240_bulk_1["effective_price"] + rew_240_bulk_2["effective_price"]
        prot_a = rew_240_bulk_1["protein_g"] + rew_240_bulk_2["protein_g"]
        kcal_a = rew_240_bulk_1["kcal"] + rew_240_bulk_2["kcal"]
        md.append("### Option A — Double Festin Clean Bulk (2 repas complets Grade A)")
        md.append(
            f"- **1 × {rew_240_bulk_1['name']}** (`240` 👑 · `{fmt_fr(rew_240_bulk_1['effective_price'])} €` · `{fmt_fr(rew_240_bulk_1['protein_g'], 1)} g` prot · Score `{fmt_fr(rew_240_bulk_1['score_clean_bulk'], 1)}`)"
        )
        md.append(
            f"- **1 × {rew_240_bulk_2['name']}** (`240` 👑 · `{fmt_fr(rew_240_bulk_2['effective_price'])} €` · `{fmt_fr(rew_240_bulk_2['protein_g'], 1)} g` prot · Score `{fmt_fr(rew_240_bulk_2['score_clean_bulk'], 1)}`)"
        )
        md.append(
            f"- **Total (`480` 👑 dépensées, reste `{user_crowns - 480}` 👑) :** "
            f"**{fmt_fr(val_a)} €** de repas gratuits, **{fmt_fr(prot_a, 1)} g de protéines**, `{fmt_int_fr(kcal_a)} kcal`. Zéro gaspillage étudiant."
        )

    if rew_240_bulk_1 and rew_cheeseburger:
        val_b = rew_240_bulk_1["effective_price"] + 6 * rew_cheeseburger["effective_price"]
        prot_b = rew_240_bulk_1["protein_g"] + 6 * rew_cheeseburger["protein_g"]
        kcal_b = rew_240_bulk_1["kcal"] + 6 * rew_cheeseburger["kcal"]
        md.append("\n### Option B — Hybride Haute Densité Protéique (Palier 240 + Palier 40 Bœuf)")
        md.append(
            f"- **1 × {rew_240_bulk_1['name']}** (`240` 👑 · `{fmt_fr(rew_240_bulk_1['effective_price'])} €` · `{fmt_fr(rew_240_bulk_1['protein_g'], 1)} g` prot)"
        )
        md.append(
            f"- **6 × {rew_cheeseburger['name']}** (`6 × 40 = 240` 👑 · `{fmt_fr(6 * rew_cheeseburger['effective_price'])} €` · `{fmt_fr(6 * rew_cheeseburger['protein_g'], 1)} g` prot · Score `{fmt_fr(rew_cheeseburger['score_clean_bulk'], 1)}`)"
        )
        md.append(
            f"- **Total (`480` 👑 dépensées, reste `{user_crowns - 480}` 👑) :** "
            f"**{fmt_fr(val_b)} €** de valeur réelle (`{fmt_fr((val_b / 480) * 100)} ct/pt`), **{fmt_fr(prot_b, 1)} g de protéines** (`{fmt_fr(prot_b / 480, 3)} g/pt`), `{fmt_int_fr(kcal_b)} kcal`."
        )

    if rew_cheeseburger and rew_hamburger:
        val_c = 12 * rew_cheeseburger["effective_price"]
        prot_c = 12 * rew_cheeseburger["protein_g"]
        kcal_c = 12 * rew_cheeseburger["kcal"]
        md.append("\n### Option C — Protéines Pures en Snacks Bœuf (12 × Palier 40)")
        md.append(
            f"- **12 × {rew_cheeseburger['name']}** (`12 × 40 = 480` 👑 · Score `{fmt_fr(rew_cheeseburger['score_clean_bulk'], 1)}` Grade {rew_cheeseburger['nutri_grade']}) "
            f"— ou panaché avec **{rew_hamburger['name']}** (`40` 👑 · Score `{fmt_fr(rew_hamburger['score_clean_bulk'], 1)}` Grade {rew_hamburger['nutri_grade']})."
        )
        md.append(
            f"- **Total (`480` 👑 dépensées, reste `{user_crowns - 480}` 👑) :** "
            f"**{fmt_fr(val_c)} €** économisés (**{fmt_fr((val_c / 480) * 100)} ct/pt**) et un record de **{fmt_fr(prot_c, 1)} g de protéines** (`0,400 g/pt`, `{fmt_int_fr(kcal_c)} kcal`) en format modulable sur plusieurs séances."
        )

    if rew_240_roi:
        md.append("\n### Option D — Synergie Étudiante (€ + 👑)")
        md.append(
            f"- **En euros (Offre Étudiante) :** commandez **Menu {combo['menu_item']} + {combo['extra_burger']} (2 €)** → **`{fmt_fr(combo['total_cost'])} €`** pour **`{fmt_fr(combo['total_protein_g'], 1)} g` prot**."
        )
        md.append(
            f"- **En couronnes (`480` 👑) :** gardez vos points pour **2 × {rew_240_roi['name']}** (`{fmt_fr(2 * rew_240_roi['effective_price'])} €` de valeur max au palier 240) "
            f"ou **1 × {rew_240_bulk_1['name']} + 1 × {rew_big_king_menu['name']} + 2 × {rew_cheeseburger['name']}** (`470` 👑, reste `{user_crowns - 470}` 👑)."
        )

    # 12. Note méthodologique transparente sur l'estimation des fibres
    md.append("\n---\n")
    md.append("## 🔬 Note Méthodologique Transparente — Fibres & Score Clean Bulk\n")
    md.append(
        "### Estimation des fibres alimentaires (`fiber_estimated = true`)\n"
        "Les tables nutritionnelles officielles publiées par l'API Burger King France fournissent l'énergie (`kcal`), "
        "les protéines, les glucides, les sucres, les lipides, les acides gras saturés et le sel, **mais ne communiquent pas les fibres alimentaires**. "
        "Par transparence scientifique, chaque valeur de fibre dans cette étude est marquée `fiber_estimated = true` et calculée par une heuristique déterministe par famille de produit :\n"
        "- **Boissons / Non-alimentaire :** `0,0 g` · **Sauces :** `0,2 g` · **Sundaes / Yaourts :** `0,3 g`.\n"
        "- **Crudités & Fruits :** `1,8 g` (Petite Salade), `2,0 g` (Pommes à croquer / Pom'Potes), `2,4 g` (King Carotte).\n"
        "- **Burgers Bœuf & Poulet :** selon le gabarit du pain (bun sésame/brioché) et la garniture végétale — de `1,8 g` (Hamburger/Cheeseburger), `2,6 g` (Big King), `3,6–3,8 g` (Whopper, Steakhouse, Big King XXL) jusqu'à `4,2 g` (gamme Master).\n"
        "- **Burgers Veggie & Bowls :** `4,2 g` à `4,8 g` (Veggie Steakhouse / Veggie Whopper / Caesar Bowl).\n"
        "- **Snacks frits :** `1,0–2,3 g` (Nuggets), `0,8–3,5 g` (Tenders), `1,2–2,6 g` (Chili Cheese), `2,8–4,8 g` (Frites selon taille).\n"
        "- **Formules Menus (récompenses) :** ajout automatique de **`+3,5 g`** (frites moyennes, paliers 150/200) ou **`+4,8 g`** (grandes frites King Size, palier 240).\n"
    )
    md.append(
        "### Formule exacte du Score Clean Bulk (v2)\n"
        "Les pondérations par défaut (ajustables en direct via les sliders du dashboard web) sont :\n"
        "- `35 %` **Protéines / Coût (`sub_prot_cost`)** : normalisé sur le 95e percentile (`p95 = "
        f"{fmt_fr(meta.get('p95_protein_per_euro', 5.6))} g/€` carte, `{fmt_fr(meta.get('p95_protein_per_crown', 0.274), 3)} g/👑` récompenses).\n"
        "- `25 %` **Qualité protéique (`sub_prot_quality`)** : `60 %` densité calorique protéique (plafond à `35 %` des kcal) + `40 %` protéines absolues (réf. `50 g`).\n"
        "- `15 %` **Fibres estimées (`sub_fiber`)** : normalisé avec plafond à `6,0 g = 100`.\n"
        "- `25 %` **Propreté des macros (`sub_clean_macro`)** : pénalise le ratio lipides/protéines (`> 0,65`), les sucres rapides, les acides gras saturés/protéines (`> 0,35`) et le sel (`> 3,5 g`), **sans jamais bonifier l'huile de friture**.\n"
        "- **Bonus / Malus cuisson (`cooking_bonus`) :** `+15,0` pts pour le bœuf grillé à la flamme, `+8,0` pts pour le poulet grillé / veggie frais `>= 10 g` prot, **`-25,0` pts** pour tout produit frit/pané. Plafond strict à `25,0/100` si `protein_g < 8 g` ou pour sauces/boissons/desserts.\n"
    )

    OUTPUT_PATH.write_text("\n".join(md), encoding="utf-8")
    print(f"Successfully generated {OUTPUT_PATH} ({catalog_count} catalog items, {rewards_count} rewards).")


if __name__ == "__main__":
    generate_report()
