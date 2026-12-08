export type AppMode = 'catalog' | 'rewards';

export type NutriGrade = 'A' | 'B' | 'C' | 'D' | 'E' | 'N/A';

export type CookingMethod = 'grilled' | 'fried' | 'fresh' | 'baked' | 'other' | (string & {});

export interface CatalogItem {
  id: string;
  name: string;
  clean_name: string;
  route_id: string;
  plu: string;
  category: string;
  bk_categories: string;
  protein_source: string;
  cooking_method: CookingMethod;
  is_fried: boolean;
  image_url: string;
  price_alone: number;
  price_menu: number;
  price_menu_ks: number;
  student_combo_price: number;
  kcal: number;
  protein_g: number;
  fat_g: number;
  saturated_fats_g: number;
  carbs_g: number;
  sugars_g: number;
  salt_g: number;
  fiber_g: number;
  fiber_estimated: boolean;
  unsaturated_fats_g: number;
  complex_carbs_g: number;
  protein_per_euro: number;
  kcal_per_euro: number;
  fiber_per_euro: number;
  protein_caloric_density: number;
  fat_to_protein_ratio: number;
  high_sat: boolean;
  high_salt: boolean;
  high_sugar: boolean;
  good_fiber: boolean;
  sub_prot_cost: number;
  sub_prot_quality: number;
  sub_fiber: number;
  sub_clean_macro: number;
  cooking_bonus: number;
  score_clean_bulk: number;
  nutri_grade: NutriGrade;
  health_ratio: number;
  score_protein: number;
  score_financial: number;
  description: string;
  ingredients: string[];
  allergens: string[];
  steak_count: number;
  has_fresh_veggies: boolean;
  has_heavy_sauce: boolean;
  qualitative_tip: string;
}

export interface RewardItem {
  id: string;
  name: string;
  clean_name: string;
  tier: number;
  tier_category: string;
  type: 'PRODUCT' | 'MENU';
  route_id: string;
  category: string;
  protein_source: string;
  cooking_method: CookingMethod;
  is_fried: boolean;
  image_url: string;
  price_alone: number;
  price_menu: number;
  price_menu_ks: number;
  effective_price: number;
  student_real_saving: number;
  student_effective_ct_per_crown: number;
  kcal: number;
  protein_g: number;
  fat_g: number;
  saturated_fats_g: number;
  carbs_g: number;
  sugars_g: number;
  salt_g: number;
  fiber_g: number;
  fiber_estimated: boolean;
  unsaturated_fats_g: number;
  complex_carbs_g: number;
  saturates_per_crown: number;
  salt_per_crown: number;
  sugars_per_crown: number;
  fiber_per_crown: number;
  protein_caloric_density: number;
  fat_to_protein_ratio: number;
  high_sat: boolean;
  high_salt: boolean;
  high_sugar: boolean;
  good_fiber: boolean;
  euro_per_crown_alone: number;
  euro_per_crown_menu: number;
  euro_per_crown_menu_ks: number;
  effective_euro_per_crown: number;
  crowns_per_euro: number;
  kcal_per_crown: number;
  kcal_per_euro: number;
  protein_per_crown: number;
  protein_per_euro: number;
  sub_prot_cost: number;
  sub_prot_quality: number;
  sub_fiber: number;
  sub_clean_macro: number;
  cooking_bonus: number;
  score_clean_bulk: number;
  nutri_grade: NutriGrade;
  health_ratio: number;
  score_financial: number;
  score_protein: number;
  score_energy: number;
  score_fiber: number;
  score_health: number;
  score_composite: number;
  description: string;
  ingredients: string[];
  allergens: string[];
  steak_count: number;
  has_fresh_veggies: boolean;
  has_heavy_sauce: boolean;
  qualitative_tip: string;
}

export interface TierSummary {
  tier: number;
  title: string;
  item_count: number;
  avg_price_alone: number;
  avg_price_menu: number;
  avg_price_menu_ks: number;
  avg_effective_price: number;
  avg_euro_per_crown: number;
  avg_crowns_per_euro: number;
  avg_kcal_per_crown: number;
  avg_protein_per_crown: number;
  avg_clean_bulk: number;
  best_financial_item: {
    name: string;
    roi: number;
    value: number;
    ct_per_crown: number;
  };
  best_protein_item: {
    name: string;
    prot_crown: number;
    protein_g: number;
  };
  best_clean_bulk_item: {
    name: string;
    score: number;
    protein_g: number;
  };
}

export interface StoreMeta {
  store_code: string;
  restaurant_name: string;
  address: string;
  fetched_at: string;
  user_crowns: number;
  pickup_source?: string;
  nutrition_source?: string;
  rewards_source?: string;
  catalog_count: number;
  rewards_count: number;
  p95_protein_per_euro: number;
  p95_protein_per_crown: number;
  updated_at: string;
}

export interface StudentAnalysis {
  description: string;
  store_code: string;
  restaurant_name: string;
  whopper_solo_price: number;
  whopper_menu_price: number;
  student_extra_burger_price: number;
  whopper_std_ct_per_crown: number;
  whopper_student_real_ct_per_crown: number;
  student_loss_pct: number;
  best_240_name: string;
  best_240_price: number;
  best_240_ct_per_crown: number;
  clean_bulk_combo: {
    menu_item: string;
    menu_price: number;
    extra_burger: string;
    extra_price: number;
    total_cost: number;
    total_protein_g: number;
    total_kcal: number;
    total_fiber_g: number;
    protein_per_euro: number;
  };
  key_findings: string[];
}

declare global {
  interface Window {
    __BK_MODE__?: AppMode;
  }
}
