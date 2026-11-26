export type InsuranceCategory = 'medical' | 'critical_illness' | 'life' | 'accident';

export interface Product {
  id: number;
  name: string;
  clause_name: string;
  category: InsuranceCategory;
  insurer: string;
  image_url: string | null;
  description: string;
  min_premium: number;
  max_premium: number | null;
  target_group: string;
  highlights: string[];
  status: string;
}

export interface UserSummary {
  id: number;
  username: string;
  email: string;
  displayName: string | null;
}

export interface AuthSession {
  user: UserSummary;
  accessToken: string;
}

export interface ChatThread {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  additionalInfo?: AdditionalInfo[];
  additional_info?: unknown;
}

export interface ChatHistory {
  thread_id: string;
  messages: ChatMessage[];
  interrupt: PlanInterrupt | null;
  additional_info?: unknown;
}

/* ===== 保险方案（对应 /api/v1/insurance-plans） ===== */

export interface PlanProductBrief {
  id: number;
  name: string;
  category: string;
}

export interface InsurancePlanItem {
  id: string;
  plan_id: string;
  product_id: number;
  category?: string | null;
  priority: number;
  recommendation_reason?: string | null;
  annual_premium_budget?: string | null;
  status: 'uninsured' | 'insured';
  product?: PlanProductBrief | null;
}

export interface InsurancePlan {
  id: string;
  user_id: number;
  plan_name: string;
  summary?: string | null;
  budget_note?: string | null;
  insured_profile?: Record<string, unknown>;
  status: 'uninsured' | 'applying' | 'insured';
  annual_premium_budget?: string | null;
  version: number;
  created_at?: string;
  updated_at?: string;
  items: InsurancePlanItem[];
}

export interface InsurancePlanList {
  items: InsurancePlan[];
}

export interface InsurancePlanInput {
  plan_name: string;
  summary?: string | null;
  budget_note?: string | null;
  insured_profile?: Record<string, unknown>;
  items: Array<{
    product_id: number;
    category?: string | null;
    priority?: number;
    recommendation_reason?: string | null;
    annual_premium_budget?: number | string | null;
  }>;
}


export interface PlanInterrupt {
  plan: unknown;
  confirm_info: string;
  action: Array<'approve' | 'reject'>;
}

/* ===== 保费试算（mock） ===== */

export type PricingOption =
  | string
  | number
  | { label: string; value: string | number; description?: string };

export interface PricingField {
  key: string;
  label: string;
  type: string;
  required?: boolean;
  min?: number;
  max?: number;
  options?: PricingOption[];
  options_ref?: string;
}

export interface PricingFormSchema {
  title?: string;
  fields: PricingField[];
  plan_options?: PricingOption[];
  rules?: unknown[];
}

export interface PricingSchema {
  product_id: number;
  scenario: string;
  schema_version: string;
  schema: PricingFormSchema;
}

export interface PremiumBreakdownItem {
  item: string;
  name: string;
  premium: string;
  source?: Record<string, unknown>;
}

export interface PremiumQuote {
  quote_id: string;
  product_id: number;
  plan_code: string;
  pricing_mode: string;
  annual_premium: string;
  payment_frequency: string;
  breakdown: PremiumBreakdownItem[];
  warnings: string[];
  expires_at: string;
}

export type PricingAnswers = Record<string, string | number | null>;

/* ===== 保单 ===== */

export interface PolicyProductBrief {
  id: number;
  name: string;
  category: string;
}

export interface Policy {
  id: string;
  user_id: number;
  product_id: number;
  policy_number: string;
  application_no?: string | null;
  status: 'pending' | 'active' | 'expired' | 'cancelled' | 'terminated';
  effective_at: string;
  expires_at?: string | null;
  holder_name?: string | null;
  insured_name?: string | null;
  insured_id_no_masked?: string | null;
  insured_phone?: string | null;
  coverage_amount?: string | null;
  premium_amount?: string | null;
  payment_frequency?: string | null;
  beneficiary?: Record<string, unknown> | null;
  policy_snapshot?: Record<string, unknown> | null;
  coverage_snapshot?: Record<string, unknown> | null;
  product?: PolicyProductBrief | null;
}

export interface PolicyList {
  items: Policy[];
}

/* ===== 理赔 ===== */

export type ClaimStatus = 'submitted' | 'reviewing' | 'approved' | 'rejected' | 'paid';
export type ClaimType = 'medical' | 'accident' | 'critical_illness' | 'life';

export interface ClaimPolicyBrief {
  id: string;
  policy_number: string;
}

export interface Claim {
  id: string;
  user_id: number;
  policy_id?: string | null;
  claim_number?: string | null;
  claim_type: ClaimType;
  amount?: string | null;
  description?: string | null;
  status: ClaimStatus;
  status_message?: string | null;
  policy?: ClaimPolicyBrief | null;
  submitted_at: string;
  updated_at: string;
}

export interface ClaimList {
  items: Claim[];
}

export interface ClaimGuideStep {
  title: string;
  description: string;
}

export interface ClaimGuideMaterial {
  name: string;
  required: boolean;
  remark: string;
}

export interface ClaimGuide {
  policy_id: string;
  product_id: number;
  product_name: string;
  download_uri: string;
  steps: ClaimGuideStep[];
  materials: ClaimGuideMaterial[];
  notes: string[];
}



export interface ClauseSource {
  source_id: string;
  clause_name?: string | null;
  document_name?: string | null;
  section_path?: string | string[] | null;
  clause_no?: string | null;
  content?: string | null;
  score?: number | null;
  [key: string]: unknown;
}

export interface AdditionalProduct {
  id?: number | string;
  plan_id?: string | null;
  product_id?: number | string;
  name?: string;
  product_name?: string;
  category?: string;
  image_url?: string | null;
  description?: string | null;
  min_premium?: number | string | null;
  annual_premium_budget?: number | string | null;
  target_group?: string | null;
  highlights?: string[];
  recommendation_reason?: string | null;
  reason?: string | null;
  status?: string | null;
  [key: string]: unknown;
}

export interface AdditionalPolicy {
  id?: string;
  policy_number?: string | null;
  application_no?: string | null;
  status?: string | null;
  effective_at?: string | null;
  expires_at?: string | null;
  holder_name?: string | null;
  insured_name?: string | null;
  insured_id_no_masked?: string | null;
  insured_phone?: string | null;
  coverage_amount?: number | string | null;
  premium_amount?: number | string | null;
  payment_frequency?: string | null;
  product_id?: number | string;
  product?: AdditionalProduct;
  coverage_snapshot?: Record<string, unknown> | null;
  policy_snapshot?: Record<string, unknown> | null;
  [key: string]: unknown;
}

export type AdditionalInfo =
  | { type: 'clause_sources'; sources: ClauseSource[] }
  | { type: 'products'; title: string; products: AdditionalProduct[] }
  | { type: 'policies'; title: string; policies: AdditionalPolicy[] };
