# 👑 Burger King Clean Bulk & Kingdom Optimizer (v2)

> **Plateforme d'optimisation nutritionnelle (Prise de Masse Clean Bulk) et financière pour Burger King France.**  
> Données live du magasin **Burger King Toulouse Wilson (`K0702`)** • Conçu pour **GitHub Pages** via **Astro 5** & **TypeScript**.

---

## 🎯 Nouveautés de la v2

1. **Magasin de référence mis à jour (`K0702`) :** Tarifs réels extraits du catalogue live de **Burger King Toulouse Wilson (`K0702`)** — 1 Boulevard de Strasbourg, 31000 Toulouse (`126` produits à la carte + `72` récompenses Kingdom sur 7 paliers).
2. **Dual Mode « Carte € » + « Fidélité 👑 » :**
   - **Mode Carte (€) :** Analyse des `126` produits en euros (prix solo, menu moyen M, menu King Size L et éligibilité offre étudiante à `2,00 €`).
   - **Mode Fidélité (👑) :** Optimisation des `72` récompenses Kingdom (`40` à `240` couronnes) avec prise en compte réelle du prix Menu / King Size local.
3. **Score Clean Bulk (0–100) avec Sliders en Direct :**
   - Modèle composite orienté prise de masse propre (`35 %` Protéines/Coût · `25 %` Qualité protéique · `15 %` Fibres estimées · `25 %` Propreté des macros + Bonus/Malus cuisson).
   - **Correction méthodologique v2 :** Fin du bonus sur l'huile de friture, malus explicite **`-25 pts`** sur les produits frits/panés (`+15 pts` sur le bœuf grillé à la flamme), matching strict sans collision de sous-chaînes et transparence sur l'estimation des fibres (`fiber_estimated: true`).
   - **Sliders interactifs en direct** dans l'explorateur web pour ajuster les poids de chaque critère et recalculer le classement instantanément.
4. **Calculateur de Repas Prise de Masse :** Assemblez vos burgers, accompagnements et récompenses pour suivre en temps réel le coût (€ / 👑), les protéines totales, les calories, les fibres estimées et la densité protéique du repas.
5. **Comparateur 2–3 Produits :** Comparez côte à côte jusqu'à 3 produits ou récompenses sur leurs macros, Nutri-Grade (A–E), mode de cuisson, ROI financier et Score Clean Bulk.
6. **Arbitrage Offre Étudiante Corrigé (`Menu + 2e burger à 2,00 €`) :** Modélisation exacte du gain réel en caisse pour éviter le piège des paliers `120`/`135` couronnes.

---

## 🏆 Résultats Clés (Toulouse Wilson `K0702`)

### 💶 Carte `K0702` (€) — Prise de Masse Clean Bulk

| Critère | #1 Gagnant Absolu | Cuisson | Prix | Performance |
|---|---|---|---|---|
| 🥩 **Score Clean Bulk** | **Double Whopper® Cheese** | Grillé flamme | 9,20 € | **96,5 / 100** (Grade **A** · 52,0 g prot) |
| 💪 **Protéines / Euro** | **Big King XXL®** | Grillé flamme | 9,00 € | **6,22 g prot / €** (56,0 g prot · Score 96,2) |
| 🍔 **Meilleur Format Budget** | **Hamburger** / **Cheeseburger** | Grillé flamme | 2,50 € / 2,95 € | **89,1** / **87,3** (5,60 / 5,42 g prot/€) |

### 👑 Récompenses Fidélité Kingdom

| Profil | #1 Gagnant Absolu | Palier | Valeur K0702 | Performance |
|---|---|---|---|---|
| 🥩 **Score Clean Bulk** | **Menu King Size Big King XXL** | 240 👑 | 12,65 € | **94,4 / 100** (Grade **A** · 61,3 g prot) |
| 💰 **ROI Financier Pur** | **Chili Cheese (4)** | 40 👑 | 3,95 € | **9,88 ct / pt** (Grade E · frit) |
| 💪 **Protéines / Couronne** | **Cheeseburger** | 40 👑 | 2,95 € | **0,400 g prot / pt** (16,0 g · Score **88,4** Grade B) |

### 🎓 Arbitrage de l'Offre Étudiante Corrigé
- **Le Piège Corrigé :** Avec l'offre étudiante (`1 menu acheté = 2e burger à 2,00 €`), dépenser `135` couronnes pour un **Whopper®** solo (`6,50 €` carte) ne vous fait économiser que **`2,00 €` réels** en caisse — soit **`1,48 ct / pt`** au lieu de `4,81 ct / pt` (**perte de valeur de `69,2 %`**).
- **Meilleur Combo Euros Étudiant :** **Menu Big King XXL®** (`11,70 €`) + **Steakhouse** (`2,00 €`) = **`13,70 €`** pour **`93,0 g` de protéines** (`1 793 kcal`, **`6,79 g prot / €`**).
- **Usage Optimal des Couronnes (`494` 👑 disponibles) :**
  - **Double Festin Clean Bulk (`480` 👑) :** `1 × Menu King Size Big King XXL` (`240` pts) + `1 × Menu King Size Double Whopper® Cheese` (`240` pts) = **`25,50 €`** et **`118,6 g` de protéines** (Grade A).
  - **Hybride Max Protéines (`480` 👑) :** `1 × Menu King Size Big King XXL` (`240` pts) + `6 × Cheeseburger` (`240` pts) = **`30,35 €`** et **`157,3 g` de protéines**.
  - **Max ROI Financier Palier 240 :** `Menu King Size Master des Chefs` (`14,85 €` pour `240` pts → **`6,19 ct / pt`**).

---

## 🛠️ Stack Technique

- **Data Pipeline & Reporting (Python 3) :**
  - `build_dataset.py` : Ingestion des catalogues API `K0702`, matching strict nutritionnel, estimation transparente des fibres, calcul des sous-scores Clean Bulk et export JSON/SQLite.
  - `db.py` : Schéma et persistance SQLite (`bk_optimizer.db` avec tables `catalog_optimized` et `rewards_optimized`).
  - `generate_report.py` : Génération automatisée du rapport complet [`ETUDE_RENTABILITE_BK.md`](./ETUDE_RENTABILITE_BK.md).
- **Web App (Astro + TypeScript) :**
  - 100 % statique (zéro backend requis), déployable sur GitHub Pages (`.github/workflows/deploy.yml`).
  - Dual mode **Carte € / Fidélité 👑**, **sliders de pondération Clean Bulk en direct**, **Calculateur de Repas**, **Comparateur 2–3 produits**, recherche temps réel, filtres et fiches nutritionnelles détaillées.

---

## 🚀 Lancement Local & Régénération des Données

### 1. Cloner et installer les dépendances
```bash
git clone <url-du-repo>
cd bk_optimizer
npm install
```

### 2. Régénérer les datasets et le rapport (optionnel)
```bash
python3 build_dataset.py
python3 generate_report.py
```

### 3. Lancer le serveur de développement Astro
```bash
npm run dev
```
Ouvrez votre navigateur sur `http://localhost:4321`.

### 4. Construire la version statique de production
```bash
npm run build
npm run preview
```

---

## 🚢 Déploiement sur GitHub Pages

Le projet inclut un workflow GitHub Actions prêt à l'emploi : [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml).

1. Poussez ce dépôt sur GitHub (`main`).
2. Dans GitHub : **Settings** > **Pages** > **Source** : sélectionnez **GitHub Actions**.
3. Le build s'exécute automatiquement et publie le site sur `https://<votre-user>.github.io/<votre-repo>/`.

---

## 📁 Structure du Projet

```text
bk_optimizer/
├── .github/workflows/
│   └── deploy.yml                  # Pipeline CI/CD GitHub Pages
├── data/
│   ├── catalog.json                # 126 produits carte K0702 enrichis Clean Bulk (€)
│   ├── rewards.json                # 72 récompenses Kingdom enrichies Clean Bulk (👑)
│   ├── tiers.json                  # Statistiques agrégées des 7 paliers (40 à 240 👑)
│   ├── student_offer_analysis.json # Arbitrage réel Offre Étudiante K0702
│   └── meta.json                   # Métadonnées magasin K0702 & date de collecte
├── src/
│   ├── components/                 # Composants Astro interactifs (Dual mode, Sliders, Calculateur, Comparateur)
│   ├── data/                       # Copie synchronisée des JSON pour le build Astro
│   ├── pages/
│   │   └── index.astro             # Page principale
│   ├── styles/
│   │   └── global.css              # Thème sombre & responsive
│   └── types/                      # Définitions TypeScript
├── build_dataset.py                # Pipeline Python v2 (matching strict, Clean Bulk, SQLite/JSON)
├── db.py                           # Schéma SQLite (catalog_optimized, rewards_optimized)
├── generate_report.py              # Générateur Python de ETUDE_RENTABILITE_BK.md
├── bk_optimizer.db                 # Base SQLite v2
├── ETUDE_RENTABILITE_BK.md         # Étude complète générée automatiquement
├── astro.config.mjs                # Configuration Astro
├── package.json
└── tsconfig.json
```

---

## 📄 Licence & Mentions

Projet indépendant réalisé à des fins d'analyse nutritionnelle et algorithmique.  
Non affilié à Burger King France. Marques, logos et photographies déposés par Burger King France.
