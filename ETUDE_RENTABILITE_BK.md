# 🍔 Étude Clean Bulk & Rentabilité Burger King — Magasin K0702

**Magasin de référence :** Burger King Toulouse Wilson (`K0702`) — 1 Boulevard de Strasbourg, 31000 Toulouse  
**Date de mise à jour des données :** 08/12/2026 à 15:04:25 (`2026-12-08T15:04:25`)  
**Périmètre analysé :** `126` produits à la carte (€) + `72` récompenses Kingdom (7 paliers de `40` à `240` couronnes)  
**Solde utilisateur analysé :** `494` couronnes disponibles  
**Base SQLite synchronisée :** `bk_optimizer.db` (`catalog_optimized`: 126 lignes, `rewards_optimized`: 72 lignes)  

---

## 📌 Résumé Exécutif (v2 — Prise de Masse Clean Bulk)

1. **Carte K0702 (€) — Domination totale du bœuf grillé à la flamme :** Le **#1** du classement Clean Bulk est **Double Whopper® Cheese** (Score **96,5/100**, Grade **A**, `52,0 g` protéines pour `9,20 €`), suivi de près par **Big King XXL®** qui décroche le record de protéines par euro (**6,22 g prot/€**, `56,0 g` pour `9,00 €`).
2. **Récompenses Fidélité (👑) — Double optimum Palier 240 & Palier 40 Bœuf :** En Score Clean Bulk, le leader absolu est **Menu King Size Big King XXL** (`240` pts, **94,4/100**, Grade **A**, `61,3 g` prot). En ROI financier pur (€/couronne), **Chili Cheese (4)** (`40` pts) mène à **9,88 ct/pt**, mais pour un objectif musculaire propre, les **Burgers Bœuf à 40 pts** (`Hamburger` à `89,1` et `Cheeseburger` à `88,4`) écrasent les snacks frits.
3. **Arbitrage Offre Étudiante corrigé :** Dépenser `135` couronnes sur un **Whopper®** solo (`6,50 €` carte) quand l'offre étudiante permet de l'obtenir à **`2,00 €`** avec un menu n'économise réellement que **`2,00 €`** (**1,48 ct/pt** au lieu de `4,81 ct/pt`, soit **69,2 % de perte**). Les achats en euros doivent privilégier le combo étudiant **Big King XXL® + Steakhouse** (`93 g` prot pour `13,70 €`).

## 🛠️ Audit & Corrections Méthodologiques (v1 → v2)

Cette refonte corrige quatre biais majeurs identifiés dans l'étude v1 :

- **1. Matching strict sans collision de sous-chaînes (`Smoky Chicken` & clones `-dpl`) :** L'ancien pipeline utilisait des correspondances floues par sous-chaîne, provoquant des collisions entre produits proches (ex. variantes *Smoky Chicken* ou fiches promotionnelles `-dpl`). La v2 impose un chaînage strict (`routeId` exact → alias explicite → `plu` → nom nettoyé exact → égalité stricte des tokens) et s'appuie en priorité sur les fiches propres du catalogue live `K0702`. Désormais, le **Smoky Chicken** affiche exactement `19,0 g` de protéines (`585 kcal`, `6,00 €`), et non plus les valeurs erronées de la v1.
- **2. Suppression du bonus sur l'huile de friture & pénalité de friture (`cooking_bonus`) :** En v1, le ratio santé récompensait les acides gras insaturés, ce qui attribuait paradoxalement un bonus aux graisses de friture : les **King Nuggets (4)** obtenaient ainsi un **Grade A** et la **Sauce XXL** un **Grade B**. En v2, `sub_clean_macro` n'accorde **aucun bonus** aux lipides insaturés, un malus cuisson de **`-25,0` pts** (`-18,0` sur le Nutri-Grade intrinsèque) frappe tout produit frit/pané (`is_fried = true`), tandis que le bœuf grillé à la flamme reçoit **`+15,0` pts** (`+8,0` intrinsèque). De plus, tout item non-protéiné (`protein_g < 8 g`, sauces, boissons, desserts) est plafonné à **`25,0/100`** :
  - `King Nuggets® (4)` (40 pts) : passe en **Grade D** (Score Clean Bulk `45,5/100` en récompense, `31,5/100` à la carte).
  - `Sauce XXL au choix` (40 pts) : passe en **Grade E** (Score Clean Bulk `2,5/100`, `0,5 g` prot / `413 kcal`).
- **3. Prise en compte réelle du prix Menu `K0702` :** Les récompenses de type `MENU` sont désormais valorisées sur leur **prix effectif réel** à Toulouse Wilson (`price_menu` aux paliers `150` et `200`, `price_menu_ks` King Size au palier `240`), intégrant les vrais écarts de tarification locale et les macros complètes du menu (frites moyennes ou grandes + boisson zéro).
- **4. Correction de l'arbitrage Offre Étudiante (`Menu + burger à 2,00 €`) :** En v1, une erreur de signe/soustraction surestimait l'économie des couronnes sur les burgers solos (`4,50 €` au lieu de `2,00 €`). En v2, le gain réel en cash d'un burger solo à `120` ou `135` pts est bien plafonné à **`2,00 €`**, révélant une décote réelle de **`69,2 %`** sur le Whopper (`1,48 ct/pt`).

## 🥩 Top 15 Carte K0702 (€) — Score Clean Bulk Prise de Masse

Classement des `126` produits de la carte Toulouse Wilson selon le **Score Clean Bulk (0–100)** (35 % Protéines/€ · 25 % Qualité protéique · 15 % Fibres estimées · 25 % Propreté des macros + Bonus/Malus cuisson).

| Rang | Produit | Catégorie | Cuisson | Prix € | Protéines | g prot/€ | Fibres est. | Lipides | Nutri-Grade | Score Clean Bulk |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **Double Whopper® Cheese** | Burgers Bœuf | Grillé flamme | 9,20 € | 52,0 g | **5,65** | 3,8 g | 58,0 g | **A** | **96,5** |
| 2 | **Big King XXL®** | Burgers Bœuf | Grillé flamme | 9,00 € | 56,0 g | **6,22** | 3,8 g | 59,0 g | **A** | **96,2** |
| 3 | **Double BBK** | Burgers Bœuf | Grillé flamme | 11,00 € | 61,0 g | **5,55** | 3,6 g | 70,0 g | **A** | **95,3** |
| 4 | **Double Steakhouse** | Burgers Bœuf | Grillé flamme | 9,90 € | 61,0 g | **6,16** | 3,6 g | 74,0 g | **A** | **92,2** |
| 5 | **Hamburger** | Burgers Bœuf | Grillé flamme | 2,50 € | 14,0 g | **5,60** | 1,8 g | 10,0 g | **B** | **89,1** |
| 6 | **Double Cheese Bacon** | Burgers Bœuf | Grillé flamme | 5,80 € | 29,0 g | **5,00** | 2,4 g | 25,0 g | **A** | **89,1** |
| 7 | **Cheeseburger** | Burgers Bœuf | Grillé flamme | 2,95 € | 16,0 g | **5,42** | 1,8 g | 13,0 g | **B** | **87,3** |
| 8 | **Big King®** | Burgers Bœuf | Grillé flamme | 5,60 € | 27,0 g | **4,82** | 2,6 g | 28,0 g | **B** | **86,2** |
| 9 | **Master Raclette Fumée** | Burgers Bœuf | Grillé flamme | 10,90 € | 43,0 g | **3,94** | 4,2 g | 53,0 g | **A** | **84,1** |
| 10 | **Steakhouse** | Burgers Bœuf | Grillé flamme | 7,50 € | 37,0 g | **4,93** | 3,6 g | 51,0 g | **B** | **83,4** |
| 11 | **BBK** | Burgers Bœuf | Grillé flamme | 9,00 € | 37,0 g | **4,11** | 3,6 g | 47,0 g | **B** | **81,7** |
| 12 | **Whopper®** | Burgers Bœuf | Grillé flamme | 6,50 € | 28,0 g | **4,31** | 3,8 g | 35,0 g | **B** | **81,3** |
| 13 | **King Bacon** | Burgers Bœuf | Grillé flamme | 3,90 € | 18,0 g | **4,62** | 2,1 g | 23,0 g | **B** | **78,6** |
| 14 | **Master Brie** | Burgers Bœuf | Grillé flamme | 11,50 € | 37,0 g | **3,22** | 4,2 g | 58,0 g | **B** | **72,0** |
| 15 | **Veggie Whopper** | Veggie & Fish | Grillé flamme | 6,50 € | 27,0 g | **4,15** | 4,8 g | 29,0 g | **B** | **68,8** |

### 🔍 Analyse Qualitative & Ingrédients Officiels (Top 5 Clean Bulk)

- **#1 Double Whopper® Cheese** (`96,5/100`) : 2× steak bœuf grillé à la flamme + légumes frais. Astuce Clean Bulk : retirer la sauce/mayo allège ~100–140 kcal de lipides sans toucher aux protéines.
  - *Ingrédients officiels* : Pain aux graines de sésame, Ketchup, Sauce, Salade, Tranches de tomates fraîches (2 tranches), Rondelles d'oignons frais, Rondelles de cornichons, Cheddar fondu (2 tranches), 2× Viande grillée à la flamme
  - *Allergènes* : Œufs, Céleri, Gluten, Sésame, Lait
- **#2 Big King XXL®** (`96,2/100`) : 2× steak bœuf grillé à la flamme + légumes frais. Astuce Clean Bulk : retirer la sauce/mayo allège ~100–140 kcal de lipides sans toucher aux protéines.
  - *Ingrédients officiels* : Pain aux graines de sésame, Sauce Big king, Salade, Rondelles d'oignons frais, Rondelles de cornichons, 2× Cheddar fondu (2 tranches), 2× Viande grillée à la flamme
  - *Allergènes* : Moutarde, Œufs, Gluten, Sésame, Lait
- **#3 Double BBK** (`95,3/100`) : 2× steak bœuf grillé à la flamme + légumes frais. Astuce Clean Bulk : retirer la sauce/mayo allège ~100–140 kcal de lipides sans toucher aux protéines.
  - *Ingrédients officiels* : Pain aux pépites de bacon, 2× Sauce crémeuse à l'oignon, Oignons croustillants, Salade, Bacon fumé (3 tranches), 2× Cheddar fondu (2 tranches), 2× Viande grillée à la flamme
  - *Allergènes* : Moutarde, Œufs, Gluten, Lait
- **#4 Double Steakhouse** (`92,2/100`) : 2× steak bœuf grillé à la flamme + légumes frais. Astuce Clean Bulk : retirer la sauce/mayo allège ~100–140 kcal de lipides sans toucher aux protéines.
  - *Ingrédients officiels* : Pain moelleux avec éclats de maïs, Sauce barbecue, Sauce, Oignons croustillants, Salade, Tranches de tomates fraîches (2 tranches), Bacon fumé (3 tranches), 2× Cheddar fondu (2 tranches), 2× Viande grillée à la flamme
  - *Allergènes* : Moutarde, Œufs, Gluten, Lait
- **#5 Hamburger** (`89,1/100`) : 1× steak bœuf grillé à la flamme + légumes frais. Excellent ratio protéines/lipides et cuisson sans friture, idéal en prise de masse.
  - *Ingrédients officiels* : Pain aux graines de sésame, Ketchup, Moutarde, Rondelles de cornichons, Viande grillée à la flamme
  - *Allergènes* : Moutarde, Céleri, Gluten, Sésame

## 💪 Top 10 Protéines par Euro — Carte K0702 (`protein_g >= 10 g`)

Rendement protéique brut par euro dépensé (`protein_g >= 10 g`). Notez comment certains produits frits bien placés en `g prot/€` (ex. wraps/poulet pané) sont ensuite filtrés par leur Nutri-Grade et Score Clean Bulk.

| Rang | Produit | Catégorie | Cuisson | Prix € | Protéines | g prot/€ | Calories | Nutri-Grade | Score Clean Bulk |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **Big King XXL®** | Burgers Bœuf | Grillé flamme | 9,00 € | 56,0 g | **6,22 g/€** | 964 kcal | **A** | 96,2 |
| 2 | **Double Steakhouse** | Burgers Bœuf | Grillé flamme | 9,90 € | 61,0 g | **6,16 g/€** | 1 134 kcal | **A** | 92,2 |
| 3 | **Double Whopper® Cheese** | Burgers Bœuf | Grillé flamme | 9,20 € | 52,0 g | **5,65 g/€** | 934 kcal | **A** | 96,5 |
| 4 | **Hamburger** | Burgers Bœuf | Grillé flamme | 2,50 € | 14,0 g | **5,60 g/€** | 266 kcal | **B** | 89,1 |
| 5 | **Double BBK** | Burgers Bœuf | Grillé flamme | 11,00 € | 61,0 g | **5,55 g/€** | 1 095 kcal | **A** | 95,3 |
| 6 | **Cheeseburger** | Burgers Bœuf | Grillé flamme | 2,95 € | 16,0 g | **5,42 g/€** | 305 kcal | **B** | 87,3 |
| 7 | **Tortilla Cheese & Bacon** | Wraps & Bowls | Frit / Pané | 4,90 € | 25,0 g | **5,10 g/€** | 756 kcal | **D** | 37,1 |
| 8 | **Chicken Louisiane Steakhouse** | Burgers Poulet | Frit / Pané | 7,50 € | 38,0 g | **5,07 g/€** | 846 kcal | **C** | 45,7 |
| 9 | **Double Cheese Bacon** | Burgers Bœuf | Grillé flamme | 5,80 € | 29,0 g | **5,00 g/€** | 482 kcal | **A** | 89,1 |
| 10 | **Steakhouse** | Burgers Bœuf | Grillé flamme | 7,50 € | 37,0 g | **4,93 g/€** | 829 kcal | **B** | 83,4 |

## 🍟 Où se situent les produits frits et panés ? (Effet du malus `-25 pts`)

Sur la carte `K0702`, les **`15` burgers bœuf grillés à la flamme** obtiennent un Score Clean Bulk moyen de **85,4/100**, contre seulement **26,0/100** en moyenne pour les **`37` produits frits/panés** (soit un écart de **-59,3 points**). Même les formats riches en protéines (Tenders, Nuggets, CBK) sont correctement déclassés par la combinaison du malus friture (`-25` pts) et d'un ratio lipides/protéines ou densité calorique moins propre :

| Produit frit / pané | Catégorie | Prix € | Protéines | g prot/€ | Lipides | Nutri-Grade | Score Clean Bulk | Écart vs #1 Bœuf Grillé |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Krispper Tenders x10** | Snacks & Sides | 17,20 € | 81,0 g | 4,71 | 56,0 g | **B** | **56,8** | -39,7 pts |
| **Krispper Tenders x5** | Snacks & Sides | 8,70 € | 40,0 g | 4,60 | 28,0 g | **B** | **53,6** | -42,9 pts |
| **Kingbox 20 King Nuggets®** | Snacks & Sides | 11,30 € | 48,0 g | 4,25 | 36,0 g | **C** | **48,6** | -47,9 pts |
| **Chicken Louisiane Steakhouse** | Burgers Poulet | 7,50 € | 38,0 g | 5,07 | 46,0 g | **C** | **45,7** | -50,8 pts |
| **Krispper Tenders x2** | Snacks & Sides | 4,10 € | 16,0 g | 3,90 | 11,0 g | **C** | **41,6** | -54,9 pts |
| **King Nuggets® (10)** | Snacks & Sides | 6,50 € | 24,0 g | 3,69 | 19,0 g | **D** | **33,9** | -62,6 pts |
| **King Nuggets® (7)** | Snacks & Sides | 5,30 € | 15,0 g | 2,83 | 11,0 g | **C** | **33,9** | -62,6 pts |
| **King Nuggets® (4)** | Snacks & Sides | 3,50 € | 10,0 g | 2,86 | 7,2 g | **D** | **31,5** | -65,0 pts |
| **CBK** | Burgers Poulet | 8,40 € | 30,0 g | 3,57 | 46,0 g | **D** | **31,2** | -65,3 pts |
| **Smoky Chicken** | Burgers Poulet | 6,00 € | 19,0 g | 3,17 | 37,0 g | **D** | **23,8** | -72,7 pts |
| **King Fries Cheddar & Bacon** | Snacks & Sides | 3,95 € | 12,0 g | 3,04 | 26,0 g | **E** | **20,8** | -75,7 pts |
| **Grandes frites** | Snacks & Sides | 3,30 € | 5,3 g | 1,61 | 18,0 g | **E** | **0,3** | -96,2 pts |
| **Moyennes frites** | Snacks & Sides | 3,10 € | 3,8 g | 1,23 | 13,0 g | **E** | **0,0** | -96,5 pts |
| **Petites frites** | Snacks & Sides | 2,95 € | 3,0 g | 1,02 | 10,0 g | **E** | **0,0** | -96,5 pts |

## 👑 Top 10 Récompenses Fidélité (Couronnes) — Score Clean Bulk

Classement des `72` récompenses du programme Kingdom selon le **Score Clean Bulk** (normalisé sur les protéines par couronne, la qualité protéique, les fibres estimées, la propreté des macros et le mode de cuisson).

| Rang | Récompense | Palier | Type | Valeur K0702 | Protéines | g prot/pt | Fibres est. | Nutri-Grade | Score Clean Bulk |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **Menu King Size Big King XXL** | 240 👑 | Menu KS | 12,65 € | 61,3 g | 0,255 | 8,6 g | **A** | **94,4** |
| 2 | **Menu King Size Double Whopper® Cheese** | 240 👑 | Menu KS | 12,85 € | 57,3 g | 0,239 | 8,6 g | **A** | **92,6** |
| 3 | **Hamburger** | 40 👑 | Produit | 2,50 € | 14,0 g | 0,350 | 1,8 g | **B** | **89,1** |
| 4 | **Cheeseburger** | 40 👑 | Produit | 2,95 € | 16,0 g | 0,400 | 1,8 g | **B** | **88,4** |
| 5 | **Steakhouse** | 135 👑 | Produit | 7,50 € | 37,0 g | 0,274 | 3,6 g | **B** | **87,6** |
| 6 | **Menu Big King®** | 150 👑 | Menu | 7,90 € | 30,8 g | 0,205 | 6,1 g | **A** | **86,2** |
| 7 | **Menu King Size Master Pairet** | 240 👑 | Menu KS | 14,85 € | 47,3 g | 0,197 | 9,0 g | **A** | **84,2** |
| 8 | **Menu Whopper®** | 150 👑 | Menu | 9,10 € | 31,8 g | 0,212 | 7,3 g | **A** | **83,8** |
| 9 | **Menu Steakhouse** | 200 👑 | Menu | 9,90 € | 40,8 g | 0,204 | 7,1 g | **A** | **82,0** |
| 10 | **Big King®** | 135 👑 | Produit | 5,60 € | 27,0 g | 0,200 | 2,6 g | **B** | **81,6** |

## 💰 Top 10 ROI Financier des Récompenses (€ économisé par couronne)

Basé sur la valeur effective réelle `K0702` (`effective_price`: prix solo pour les produits, prix menu M aux paliers 150/200, prix menu King Size au palier 240), **hors offre étudiante**.

| Rang | Récompense | Palier | Type | Valeur K0702 | ROI (ct / pt) | Couronnes pour 1 € | Nutri-Grade | Score Clean Bulk |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **Chili Cheese (4)** | 40 👑 | Produit | 3,95 € | **9,88 ct/pt** | 10,1 👑 | E | 18,9 |
| 2 | **King Nuggets® (4)** | 40 👑 | Produit | 3,50 € | **8,75 ct/pt** | 11,4 👑 | D | 45,5 |
| 3 | **Moyennes frites** | 40 👑 | Produit | 3,10 € | **7,75 ct/pt** | 12,9 👑 | E | 0,0 |
| 4 | **Onion Rings (6)** | 40 👑 | Produit | 2,95 € | **7,38 ct/pt** | 13,6 👑 | E | 6,9 |
| 5 | **Cheeseburger** | 40 👑 | Produit | 2,95 € | **7,38 ct/pt** | 13,6 👑 | B | 88,4 |
| 6 | **Chili Cheese (6)** | 80 👑 | Produit | 5,50 € | **6,88 ct/pt** | 14,6 👑 | E | 17,5 |
| 7 | **Petites Boissons Fraîches** | 40 👑 | Produit | 2,70 € | **6,75 ct/pt** | 14,8 👑 | E | 17,2 |
| 8 | **King Nuggets® (7)** | 80 👑 | Produit | 5,30 € | **6,63 ct/pt** | 15,1 👑 | C | 40,2 |
| 9 | **Menu Wrap Chicken Louisiane** | 150 👑 | Menu | 9,70 € | **6,47 ct/pt** | 15,5 👑 | D | 32,5 |
| 10 | **Hamburger** | 40 👑 | Produit | 2,50 € | **6,25 ct/pt** | 16,0 👑 | B | 89,1 |

## 📊 Comparatif Stratégique des 7 Paliers Kingdom

| Palier | Catégorie | Articles | Valeur Moy. K0702 | ROI Moyen | Prot / pt Moy. | Clean Bulk Moy. | Champion Clean Bulk | Champion ROI € |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **40 👑** | Petits Plaisirs | 10 | 2,77 € | **6,93 ct/pt** | 0,158 g | **31,9/100** | Hamburger (89,1) | Chili Cheese (4) (9,88 ct/pt) |
| **80 👑** | Snacks & Desserts | 13 | 3,71 € | **4,64 ct/pt** | 0,090 g | **20,0/100** | King Nuggets® (7) (40,2) | Chili Cheese (6) (6,88 ct/pt) |
| **120 👑** | Burgers classiques | 7 | 4,97 € | **4,14 ct/pt** | 0,156 g | **32,9/100** | King Bacon (68,9) | Smoky Chicken (5,00 ct/pt) |
| **135 👑** | Burgers premium | 12 | 6,48 € | **4,80 ct/pt** | 0,207 g | **49,1/100** | Steakhouse (87,6) | CBK (6,22 ct/pt) |
| **150 👑** | Menus classiques | 10 | 7,55 € | **5,04 ct/pt** | 0,153 g | **39,7/100** | Menu Big King® (86,2) | Menu Wrap Chicken Louisiane (6,47 ct/pt) |
| **200 👑** | Menus premium | 12 | 9,69 € | **4,85 ct/pt** | 0,164 g | **42,1/100** | Menu Steakhouse (82,0) | Kingbox (5,65 ct/pt) |
| **240 👑** | Festin du King | 8 | 13,84 € | **5,77 ct/pt** | 0,180 g | **65,5/100** | Menu King Size Big King XXL (94,4) | Kit Maillots de foot (6,25 ct/pt) |

## 🎓 Arbitrage Offre Étudiante Corrigé (`1 Menu acheté = 2e burger à 2,00 €`)

> Arbitrage réel Offre Étudiante K0702 (1 Menu acheté = 2e burger au choix à 2,00 €)

### 1. Le piège mathématique corrigé sur les paliers 120 et 135

- Au tarif carte `K0702`, un **Whopper®** solo coûte **`6,50 €`** (Menu : `9,10 €`), soit un ROI théorique de **`4,81 ct/pt`** pour `135` couronnes.
- Avec l'offre étudiante (tout menu acheté donne droit au 2e burger au choix pour **`2,00 €`**), dépenser `135` couronnes sur ce Whopper solo **ne vous fait économiser que `2,00 €` réels** en caisse.
- **Rentabilité réelle :** `2,00 € / 135 pts` = **`1,48 ct/pt`**, soit une **perte de valeur de `69,2 %`** par rapport au plein tarif ! (De même, au palier `120` pts, un `Smoky Chicken` ou tout burger solo tombe à **`1,67 ct/pt`**).

### 2. Meilleur Combo Prise de Masse Étudiant (€) vs Usage optimal des Couronnes (👑)

| Stratégie | Sélection | Coût | Protéines | Calories | Fibres est. | Rendement |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Achat Euros (Offre Étudiante)** | **Menu Big King XXL® + Steakhouse** | **13,70 €** (`11,70 €` + `2,00 €`) | **93,0 g** | 1 793 kcal | 10,9 g | **6,79 g prot/€** |
| **Couronnes (Palier 240 — Max ROI)** | **Menu King Size Master des Chefs** | `240` 👑 (valeur **14,85 €**) | 41,3 g | 1 216 kcal | 9,0 g | **6,19 ct/pt** |
| **Couronnes (Palier 240 — Max Clean Bulk)** | **Menu King Size Big King XXL** | `240` 👑 (valeur **12,65 €**) | **61,3 g** | 1 387 kcal | 8,6 g | **5,27 ct/pt** · Score **94,4** |
| **À ÉVITER (Piège Étudiant 135 👑)** | **Whopper®** (solo) | `135` 👑 (gain réel **`2,00 €`**) | 28,0 g | 629 kcal | 3,8 g | **1,48 ct/pt** (-69,2 %) |

**Règle d'or étudiante :**
- Erreur corrigée : avec l'offre étudiante (2e burger à 2,00 €), dépenser 135 couronnes sur un Whopper (6.50 €) ne vous fait économiser que 2,00 € réels, soit 1.48 ct/pt (perte de valeur de 69% vs achat en caisse).
- Pour vos achats en euros, le combo Prise de Masse Étudiant (Menu Big King XXL® à 11.70 € + Steakhouse à 2,00 €) atteint 93g de protéines pour 13.70 € (6.79 g prot/€).
- Gardez vos couronnes exclusivement pour le Palier 240 (Menu King Size Master des Chefs à 14.85 € → 6.19 ct/pt) ou pour ajouter des burgers bœuf bonus à 40 pts (Cheeseburger/Hamburger).

## 🎯 Plan d'Action Recommandé pour votre Solde Réel (`494` Couronnes)

Avec **`494` couronnes**, vous pouvez déclencher jusqu'à **2 paliers 240** (`480` pts, reste `14` pts) ou **12 paliers 40** (`480` pts, reste `14` pts). Voici les 4 stratégies optimales orientées **Prise de Masse Clean Bulk** :

### Option A — Double Festin Clean Bulk (2 repas complets Grade A)
- **1 × Menu King Size Big King XXL** (`240` 👑 · `12,65 €` · `61,3 g` prot · Score `94,4`)
- **1 × Menu King Size Double Whopper® Cheese** (`240` 👑 · `12,85 €` · `57,3 g` prot · Score `92,6`)
- **Total (`480` 👑 dépensées, reste `14` 👑) :** **25,50 €** de repas gratuits, **118,6 g de protéines**, `2 744 kcal`. Zéro gaspillage étudiant.

### Option B — Hybride Haute Densité Protéique (Palier 240 + Palier 40 Bœuf)
- **1 × Menu King Size Big King XXL** (`240` 👑 · `12,65 €` · `61,3 g` prot)
- **6 × Cheeseburger** (`6 × 40 = 240` 👑 · `17,70 €` · `96,0 g` prot · Score `88,4`)
- **Total (`480` 👑 dépensées, reste `14` 👑) :** **30,35 €** de valeur réelle (`6,32 ct/pt`), **157,3 g de protéines** (`0,328 g/pt`), `3 217 kcal`.

### Option C — Protéines Pures en Snacks Bœuf (12 × Palier 40)
- **12 × Cheeseburger** (`12 × 40 = 480` 👑 · Score `88,4` Grade B) — ou panaché avec **Hamburger** (`40` 👑 · Score `89,1` Grade B).
- **Total (`480` 👑 dépensées, reste `14` 👑) :** **35,40 €** économisés (**7,38 ct/pt**) et un record de **192,0 g de protéines** (`0,400 g/pt`, `3 660 kcal`) en format modulable sur plusieurs séances.

### Option D — Synergie Étudiante (€ + 👑)
- **En euros (Offre Étudiante) :** commandez **Menu Big King XXL® + Steakhouse (2 €)** → **`13,70 €`** pour **`93,0 g` prot**.
- **En couronnes (`480` 👑) :** gardez vos points pour **2 × Menu King Size Master des Chefs** (`29,70 €` de valeur max au palier 240) ou **1 × Menu King Size Big King XXL + 1 × Menu Big King® + 2 × Cheeseburger** (`470` 👑, reste `24` 👑).

---

## 🔬 Note Méthodologique Transparente — Fibres & Score Clean Bulk

### Estimation des fibres alimentaires (`fiber_estimated = true`)
Les tables nutritionnelles officielles publiées par l'API Burger King France fournissent l'énergie (`kcal`), les protéines, les glucides, les sucres, les lipides, les acides gras saturés et le sel, **mais ne communiquent pas les fibres alimentaires**. Par transparence scientifique, chaque valeur de fibre dans cette étude est marquée `fiber_estimated = true` et calculée par une heuristique déterministe par famille de produit :
- **Boissons / Non-alimentaire :** `0,0 g` · **Sauces :** `0,2 g` · **Sundaes / Yaourts :** `0,3 g`.
- **Crudités & Fruits :** `1,8 g` (Petite Salade), `2,0 g` (Pommes à croquer / Pom'Potes), `2,4 g` (King Carotte).
- **Burgers Bœuf & Poulet :** selon le gabarit du pain (bun sésame/brioché) et la garniture végétale — de `1,8 g` (Hamburger/Cheeseburger), `2,6 g` (Big King), `3,6–3,8 g` (Whopper, Steakhouse, Big King XXL) jusqu'à `4,2 g` (gamme Master).
- **Burgers Veggie & Bowls :** `4,2 g` à `4,8 g` (Veggie Steakhouse / Veggie Whopper / Caesar Bowl).
- **Snacks frits :** `1,0–2,3 g` (Nuggets), `0,8–3,5 g` (Tenders), `1,2–2,6 g` (Chili Cheese), `2,8–4,8 g` (Frites selon taille).
- **Formules Menus (récompenses) :** ajout automatique de **`+3,5 g`** (frites moyennes, paliers 150/200) ou **`+4,8 g`** (grandes frites King Size, palier 240).

### Formule exacte du Score Clean Bulk (v2)
Les pondérations par défaut (ajustables en direct via les sliders du dashboard web) sont :
- `35 %` **Protéines / Coût (`sub_prot_cost`)** : normalisé sur le 95e percentile (`p95 = 5,60 g/€` carte, `0,274 g/👑` récompenses).
- `25 %` **Qualité protéique (`sub_prot_quality`)** : `60 %` densité calorique protéique (plafond à `35 %` des kcal) + `40 %` protéines absolues (réf. `50 g`).
- `15 %` **Fibres estimées (`sub_fiber`)** : normalisé avec plafond à `6,0 g = 100`.
- `25 %` **Propreté des macros (`sub_clean_macro`)** : pénalise le ratio lipides/protéines (`> 0,65`), les sucres rapides, les acides gras saturés/protéines (`> 0,35`) et le sel (`> 3,5 g`), **sans jamais bonifier l'huile de friture**.
- **Bonus / Malus cuisson (`cooking_bonus`) :** `+15,0` pts pour le bœuf grillé à la flamme, `+8,0` pts pour le poulet grillé / veggie frais `>= 10 g` prot, **`-25,0` pts** pour tout produit frit/pané. Plafond strict à `25,0/100` si `protein_g < 8 g` ou pour sauces/boissons/desserts.
