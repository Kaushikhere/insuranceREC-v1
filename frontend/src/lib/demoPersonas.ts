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

/** Age-group presets — profile inputs only, no insurer promises. */
export const DEMO_PERSONAS: DemoPersona[] = [
  {
    id: "age_25",
    label: "Age 25",
    hint: "Early career · ₹10L · balanced",
    age: 25,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS },
  },
  {
    id: "age_30",
    label: "Age 30",
    hint: "Young professional · ₹10L · claims focus",
    age: 30,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, claims: 5 },
  },
  {
    id: "age_40",
    label: "Age 40",
    hint: "Mid-career · ₹15L · hospital network",
    age: 40,
    coverWanted: 1_500_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, hospital_network: 5 },
  },
  {
    id: "age_50",
    label: "Age 50",
    hint: "Pre-senior · ₹20L · claims + support",
    age: 50,
    coverWanted: 2_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS, claims: 5, customer_support: 4 },
  },
  {
    id: "age_58",
    label: "Age 58",
    hint: "Near retirement · ₹10L · balanced",
    age: 58,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS },
  },
  {
    id: "age_62",
    label: "Age 62",
    hint: "Senior · ₹10L · some plans age-out",
    age: 62,
    coverWanted: 1_000_000,
    budget: "",
    budgetStrict: false,
    weights: { ...DEFAULT_WEIGHTS },
  },
];
