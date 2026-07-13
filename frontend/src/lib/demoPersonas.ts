import type { ExperienceWeights } from "../types/api";

export interface DemoPersona {
  id: string;
  label: string;
  hint: string;
  age: number;
  coverWanted: number;
  budget: string;
  budgetStrict: boolean;
  weights: ExperienceWeights;
}

const DEFAULT_WEIGHTS: ExperienceWeights = {
  claims: 1,
  customer_support: 1,
  transparency: 1,
  hospital_network: 1,
  app_experience: 1,
  pricing_value: 1,
};

/** Curated profiles that surface different insurers in the top 3. */
export const DEMO_PERSONAS: DemoPersona[] = [
  {
    id: "multi_insurer",
    label: "Multi-insurer",
    hint: "Star + Care + ICICI in top 3",
    age: 45,
    coverWanted: 2_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, pricing_value: 5 },
  },
  {
    id: "star_care",
    label: "Star + Care",
    hint: "Pricing-focused at ₹10L",
    age: 28,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, pricing_value: 5 },
  },
  {
    id: "hospital_network",
    label: "Hospital network",
    hint: "Star plans lead the list",
    age: 28,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, hospital_network: 5 },
  },
  {
    id: "claims_focus",
    label: "Claims focus",
    hint: "Care + Star mix",
    age: 28,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, claims: 5, pricing_value: 5 },
  },
  {
    id: "budget_strict",
    label: "Tight budget",
    hint: "Care Freedom + Young Star only",
    age: 28,
    coverWanted: 1_000_000,
    budget: "12000",
    budgetStrict: true,
    weights: { ...DEFAULT_WEIGHTS },
  },
  {
    id: "default",
    label: "Default",
    hint: "Young professional, ₹10L",
    age: 28,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS },
  },
];
