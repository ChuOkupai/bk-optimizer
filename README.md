# 👑 Burger King Kingdom Optimizer

> **Optimisation mathématique et nutritionnelle des récompenses du programme de fidélité Burger King France.**
> Conçu pour être déployé sur **GitHub Pages** via **Astro 5** & **TypeScript**.

---

## 🎯 Objectif du Projet

Maximiser la rentabilité de chaque point (couronne) Burger King selon vos objectifs prioritaires :
1. **ROI Financier Pur** (€ économisé par couronne)
2. **Prise de Muscle / Protéines** (g de protéines par couronne)
3. **Énergie & Prise de Masse / Bulk** (calories apportées par couronne)
4. **Équilibre Santé & Clean** (ratio protéines / nutriments délétères : gras sat + sucres + sel)
5. **Arbitrage Offre Étudiante** : 1 menu acheté = burger supplémentaire à 2,00 €.

Toutes les données ont été collectées en temps réel sur l'API officielle Burger King France (restaurant de référence : **Paris Parvis Saint-Lazare**, magasin `K0122`) avec les tables nutritionnelles officielles du catalogue central.

---

## 🏆 Résultats Clés de l'Étude

| Profil | #1 Gagnant Absolu | Palier | Performance |
|---|---|---|---|
| 💰 **ROI Financier** | **Chili Cheese (4)** | 40 pts | **9,88 centimes / pt** (3,95 € pour 40 pts) |
| 💪 **Protéines / Muscle** | **Cheeseburger** | 40 pts | **0,400 g prot / pt** (16 g pour 40 pts) |
| 🔥 **Énergie / Bulk** | **Menu Smoky Chicken** | 150 pts | **8,82 kcal / pt** (1 323 kcal pour 150 pts) |
| 🥗 **Équilibre Santé** | **Menu KS Krispper Tenders (5)** | 240 pts | **Ratio 4,27** (45,3 g prot / 10,6 g mauvais) |

### 🎓 L'Arbitrage de l'Offre Étudiante
- **Le Piège :** Utiliser 135 couronnes pour un burger seul (ex: Whopper). Comme l'offre étudiante permet déjà d'avoir ce burger pour 2,00 € avec un menu, vos 135 couronnes n'économisent que **4,50 €** au lieu de 6,50 € (ROI réel dégradé à **0,0333 € / pt**).
- **La Stratégie Optimale :** Conserver ses points pour le **Palier 240** (Menu King Size Master des Chefs à 14,85 €, non couvert par l'offre étudiante) pour un ROI imbattable de **0,0619 € / pt**, ou dépenser 40 pts sur les snacks (Chili Cheese, King Fries) pour compléter le repas.

### 💡 Recommandation pour 494 Couronnes
- **Option "Grand Chelem" :** 2 × Menu King Size Master (2 × 240 = 480 pts) = **29,70 € de valeur** !
- **Option "Combo Festin Snack" :** 1 × Menu King Size Master (240 pts) + 1 × Smoky Chicken (120 pts) + 3 × Chili Cheese 4 (120 pts) = **36,70 € de valeur** !

---

## 🛠️ Stack Technique

- **Data Pipeline (Python 3) :**
  - Scripts d'ingestion et d'analyse : `build_dataset.py`, `db.py`, `generate_report.py`.
  - Base de données SQLite embarquée : `bk_optimizer.db`.
  - Normalisation multi-critères (MinMax, z-score, pondération composite).
- **Web App (Astro 5 + TypeScript) :**
  - 100% statique (aucun serveur requis).
  - Composants modulaires (`Header`, `TopRankings`, `StudentOfferBanner`, `TierSummaryCards`, `InteractiveExplorer`).
  - Filtrage en temps réel par mot-clé, palier (40 à 240 pts), type (produit vs menu).
  - Tri dynamique (Score composite, ROI financier, Protéines, Calories, Santé, Prix).
  - Modal détaillée interactive avec jauges de macros et analyse de l'impact étudiant.
  - Déploiement automatique GitHub Pages via GitHub Actions (`.github/workflows/deploy.yml`).

---

## 🚀 Lancement Local

### 1. Cloner le projet
```bash
git clone <url-du-repo>
cd bk_optimizer
```

### 2. Installer les dépendances Node
```bash
npm install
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

1. Poussez ce dépôt sur GitHub :
   ```bash
   git remote add origin https://github.com/<votre-user>/<votre-repo>.git
   git branch -M main
   git push -u origin main
   ```
2. Dans GitHub, allez dans **Settings** > **Pages** de votre dépôt.
3. Sous **Source**, sélectionnez **GitHub Actions**.
4. Le build s'exécute automatiquement et publie le site sur `https://<votre-user>.github.io/<votre-repo>/`.

---

## 📁 Structure du Projet

```text
bk_optimizer/
├── .github/workflows/
│   └── deploy.yml              # Pipeline CI/CD GitHub Pages automatique
├── data/
│   ├── rewards.json            # Dataset complet enrichi des 72 récompenses
│   ├── tiers.json              # Statistiques agrégées par palier
│   └── student_offer_analysis.json # Données comparatives offre étudiante
├── src/
│   ├── components/             # Composants UI Astro modulaires
│   │   ├── Header.astro
│   │   ├── TopRankings.astro
│   │   ├── StudentOfferBanner.astro
│   │   ├── TierSummaryCards.astro
│   │   └── InteractiveExplorer.astro
│   ├── pages/
│   │   └── index.astro         # Page d'accueil principale
│   ├── styles/
│   │   └── global.css          # Thème sombre moderne & responsive
│   └── types.ts                # Typage TypeScript strict
├── build_dataset.py            # Pipeline Python d'enrichissement et calculs
├── db.py                       # Définition et requêtes SQLite
├── bk_optimizer.db             # Base SQLite contenant la table rewards_optimized
├── ETUDE_RENTABILITE_BK.md     # Rapport d'analyse complet rédigé
├── astro.config.mjs            # Configuration Astro (support GitHub Pages base path)
├── package.json
└── tsconfig.json
```

---

## 📄 Licence & Mentions

Projet réalisé à des fins d'analyse et d'étude de données.
Non affilié à Burger King France. Marques, logos et photographies déposés par Burger King France.
