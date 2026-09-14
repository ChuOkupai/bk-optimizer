"""
Generate comprehensive markdown analysis report for Burger King Loyalty Rewards.
"""

import json
import sqlite3

def generate_report():
    conn = sqlite3.connect('bk_optimizer.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    with open('data/tiers.json') as f:
        tiers = json.load(f)

    with open('data/student_offer_analysis.json') as f:
        student_data = json.load(f)

    md = []
    md.append("# 🍔 Étude d'Optimisation des Récompenses Burger King (Kingdom)")
    md.append("**Date d'analyse :** Septembre 2026  ")
    md.append("**Magasin de référence :** Burger King Paris Parvis Saint-Lazare (K0122)  ")
    md.append("**Périmètre :** 72 récompenses réparties sur les 7 paliers du programme Kingdom (40 à 240 couronnes)  ")
    md.append("**Solde utilisateur :** 494 Couronnes disponibles  \n")
    md.append("---\n")

    md.append("## 📌 Résumé Exécutif & Conclusions Clés\n")
    md.append("1. **Les deux paliers les plus rentables sont les extrêmes :**")
    md.append("   - **Palier 40 points (Petits Plaisirs) :** ROI moyen exceptionnel de **0,0674 € / point** (14,8 points pour 1€). Le Chili Cheese (4) et les King Nuggets (4) sont des bêtes de rentabilité financière.")
    md.append("   - **Palier 240 points (Festin du King) :** ROI moyen de **0,0584 € / point** (17,1 points pour 1€). Les Menus King Size Masters des Chefs à 14,85€ absorbent la valeur maximale de vos points.")
    md.append("2. **Le piège du Palier 120 / 135 points :**")
    md.append("   - Les burgers classiques seuls ont un ROI financier plus faible (autour de **0,0400 à 0,0480 € / point**).")
    md.append("   - En revanche, pour un profil **Sport / Prise de muscle**, le Palier 120 (notamment le *Smoky Chicken*) offre la plus forte densité protéique par point de tout le catalogue (**0,375 g de protéines / point**) !")
    md.append("3. **L'impact décisif de l'Offre Étudiante (Menu acheté = Burger à 2€) :**")
    md.append("   - Si vous bénéficiez de l'offre étudiante, **ne dépensez jamais 135 points pour un Whopper seul**. Obtenez-le plutôt pour 2€ en caisse avec votre menu, et réservez vos points pour les Menus King Size (240 pts) ou les accompagnements du Palier 40/80.\n")

    # Table 1: Top 10 ROI Financier
    md.append("## 💰 Top 10 : Rentabilité Financière (€ économisé par point)\n")
    md.append("| Rang | Produit | Palier | Type | Prix Solo | Prix Menu | Économie / Point | Pts pour 1€ |")
    md.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")

    cur.execute("SELECT name, tier, type, price_alone, price_menu, euro_per_crown_alone, crowns_per_euro_alone FROM rewards_optimized ORDER BY euro_per_crown_alone DESC LIMIT 10")
    for idx, r in enumerate(cur.fetchall(), 1):
        md.append(f"| {idx} | **{r['name']}** | {r['tier']} pts | {r['type']} | {r['price_alone']:.2f} € | {r['price_menu']:.2f} € | **{r['euro_per_crown_alone']*100:.2f} ct/pt** | {r['crowns_per_euro_alone']:.1f} pts |")

    # Table 2: Top 10 Muscle / Protéines
    md.append("\n## 💪 Top 10 : Prise de Muscle & Protéines\n")
    md.append("| Rang | Produit | Palier | Protéines Totales | Protéines / Point | Protéines / Euro | % Calories Protéiques |")
    md.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")

    cur.execute("SELECT name, tier, protein_g, protein_per_crown, protein_per_euro, protein_caloric_density FROM rewards_optimized ORDER BY protein_per_crown DESC LIMIT 10")
    for idx, r in enumerate(cur.fetchall(), 1):
        md.append(f"| {idx} | **{r['name']}** | {r['tier']} pts | {r['protein_g']:.1f} g | **{r['protein_per_crown']:.3f} g/pt** | {r['protein_per_euro']:.2f} g/€ | {r['protein_caloric_density']:.1f}% |")

    # Table 3: Top 10 Énergie Max (Calories)
    md.append("\n## 🔥 Top 10 : Énergie Max (Bulk & Grosses Faims)\n")
    md.append("| Rang | Produit | Palier | Calories Totales | Kcal / Point | Kcal / Euro |")
    md.append("| :--- | :--- | :---: | :---: | :---: | :---: |")

    cur.execute("SELECT name, tier, kcal, kcal_per_crown, kcal_per_euro FROM rewards_optimized ORDER BY kcal_per_crown DESC LIMIT 10")
    for idx, r in enumerate(cur.fetchall(), 1):
        md.append(f"| {idx} | **{r['name']}** | {r['tier']} pts | {r['kcal']:.0f} kcal | **{r['kcal_per_crown']:.1f} kcal/pt** | {r['kcal_per_euro']:.0f} kcal/€ |")

    # Table 4: Top 10 Santé & Clean
    md.append("\n## 🥗 Top 10 : Équilibre Santé & Clean\n")
    md.append("*(Minimisation des acides gras saturés, sucres rapides et sel par rapport aux protéines)*\n")
    md.append("| Rang | Produit | Palier | Protéines | Mauvais Nutriments (Sat+Suc+Sel) | Ratio Santé |")
    md.append("| :--- | :--- | :---: | :---: | :---: | :---: |")

    cur.execute("SELECT name, tier, protein_g, bad_nutrients_g, health_ratio FROM rewards_optimized ORDER BY health_ratio DESC LIMIT 10")
    for idx, r in enumerate(cur.fetchall(), 1):
        md.append(f"| {idx} | **{r['name']}** | {r['tier']} pts | {r['protein_g']:.1f} g | {r['bad_nutrients_g']:.1f} g | **{r['health_ratio']:.2f}** |")

    # Section 5: Analyse par palier
    md.append("\n## 📊 Comparatif Stratégique des 7 Paliers\n")
    md.append("| Palier | Nom Catégorie | Nb Articles | ROI Moyen (€/pt) | Kcal / pt | Prot / pt | Meilleur Choix Rentabilité |")
    md.append("| :---: | :--- | :---: | :---: | :---: | :---: | :--- |")
    for t in tiers:
        md.append(f"| **{t['tier']} pts** | {t['title']} | {t['item_count']} | **{t['avg_euro_per_crown']*100:.2f} ct/pt** | {t['avg_kcal_per_crown']:.1f} | {t['avg_protein_per_crown']:.3f} g | {t['best_financial_item']['name']} ({t['best_financial_item']['value']:.2f}€) |")

    # Section 6: Arbitrage Offre Étudiante
    md.append("\n## 🎓 Analyse Détaillée : Arbitrage avec l'Offre Étudiante BK\n")
    md.append("> L'offre étudiante Burger King permet d'ajouter un **deuxième burger pour 2,00 €** pour tout menu acheté.\n")
    md.append("### Le paradoxe mathématique :")
    md.append("- Si vous achetez un **Menu Whopper (8,90 €)**, vous pouvez ajouter un deuxième Whopper pour **2,00 €**.")
    md.append("- Si au lieu de cela, vous utilisez **135 couronnes** pour avoir le Whopper gratuit, vous n'économisez pas 6,50 € (son prix carte plein tarif), mais **seulement 2,00 €** par rapport à l'offre étudiante !")
    md.append("- Votre rentabilité réelle par point chute alors à **2,00 € / 135 pts = 0,0148 € / pt** (au lieu de 0,0481 € / pt).")
    md.append("### Stratégie recommandée pour un étudiant :")
    md.append("1. **Pour les repas burger :** Payez le Menu + Burger étudiant à 2€ en euros.")
    md.append("2. **Pour dépenser vos points :**")
    md.append("   - Visez le **Palier 240 (Menus King Size Masters à 14,85 €)** qui ne bénéficie d'aucune réduction étudiante et offre un retour record de 0,0619 € / pt.")
    md.append("   - Ou dépensez par petites touches au **Palier 40** (Chili Cheese 4, Nuggets 4) ou **Palier 80** (King Fries, Ice Burger) pour obtenir des accompagnements gratuits impossibles à avoir via l'offre étudiante.")

    # Section 7: Plan d'action pour 494 couronnes
    md.append("\n## 🎯 Plan d'Action Recommandé pour votre Solde de 494 Couronnes\n")
    md.append("Avec un solde actuel de **494 couronnes**, voici les combinaisons optimales recommandées :\n")
    md.append("### Option A : Le Festin Royal Double Menu (Max Valeur Financière)")
    md.append("- **2x Menu King Size Master des Chefs / Sarran (Palier 240) = 480 couronnes**")
    md.append("- Valeur totale obtenue : **29,70 €**")
    md.append("- Reste : 14 couronnes.")
    md.append("- *Idéal pour deux gros repas complets luxueux sans débourser un centime.*")
    md.append("\n### Option B : La Stratégie Étudiante & Protéines (Max Repas)")
    md.append("- **1x Menu King Size Double CBK ou Master (Palier 240) = 240 couronnes** (repas géant à 13,85 € - 14,85 €)")
    md.append("- **2x Smoky Chicken (Palier 120 x 2 = 240 couronnes)** (90 g de protéines pures, valeur 12,00 €)")
    md.append("- Reste : 14 couronnes.")
    md.append("- Valeur totale : **26,85 €** et **plus de 150g de protéines** cumulées.")
    md.append("\n### Option C : L'Apéro & Snacks Illimités (Max Convivialité)")
    md.append("- **12x Chili Cheese x4 ou King Nuggets x4 (Palier 40 x 12 = 480 couronnes)**")
    md.append("- Valeur totale obtenue : **47,40 €** (Le record absolu de valeur monétaire pour 480 points !)")
    md.append("- 48 Chili Cheese ou 48 King Nuggets à partager.")

    report_content = "\n".join(md)
    with open('ETUDE_RENTABILITE_BK.md', 'w', encoding='utf-8') as f:
        f.write(report_content)

    print("Successfully generated ETUDE_RENTABILITE_BK.md!")

if __name__ == "__main__":
    generate_report()
