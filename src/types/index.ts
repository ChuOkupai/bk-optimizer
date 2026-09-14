export interface RewardItem {
  id: string;
  name: string;
  clean_name: string;
  tier: number;
  tier_category: string;
  type: 'PRODUCT' | 'MENU';
  route_id: string;
  image_url: string;
  price_alone: number;
  price_menu: number;
  price_menu_ks: number;
  student_burger_saving: number;
  student_saving_per_crown: number;
  kcal: number;
  protein_g: number;
  fat_g: number;
  saturated_fats_g: number;
  carbs_g: number;
  sugars_g: number;
  salt_g: number;
  euro_per_crown_alone: number;
  euro_per_crown_menu: number;
  euro_per_crown_menu_ks: number;
  crowns_per_euro_alone: number;
  crowns_per_euro_menu: number;
  kcal_per_crown: number;
  kcal_per_euro: number;
  protein_per_crown: number;
  protein_per_euro: number;
  protein_caloric_density: number;
  bad_nutrients_g: number;
  bad_nutrients_per_crown: number;
  health_ratio: number;
  score_financial: number;
  score_protein: number;
  score_energy: number;
  score_health: number;
  score_composite: number;
}

export interface TierSummary {
  tier: number;
  title: string;
  item_count: number;
  avg_price_alone: number;
  avg_price_menu: number;
  avg_price_menu_ks: number;
  avg_euro_per_crown: number;
  avg_crowns_per_euro: number;
  avg_kcal_per_crown: number;
  avg_protein_per_crown: number;
  avg_health_ratio: number;
  best_financial_item: {
    name: string;
    roi: number;
    value: number;
  };
  best_protein_item: {
    name: string;
    prot_crown: number;
    protein_g: number;
  };
  best_energy_item: {
    name: string;
    kcal_crown: number;
    kcal: number;
  };
}

export interface StudentAnalysis {
  description: string;
  menu_moyen_cost: number;
  student_extra_burger_price: number;
  key_findings: string[];
}
