const ROOM_LABELS: Record<string, string> = {
  ANY_ROOM: "Any room category",
  ACTUALS: "Room rent at actuals",
  ACTUALS_NO_SUBLIMIT: "No room rent limit",
  SINGLE_PRIVATE: "Single private A/C room",
  SHARED: "Shared / twin room",
  CAPPED: "Room rent capped",
};

const RESTORATION_LABELS: Record<string, string> = {
  UNLIMITED_AUTOMATIC_RECHARGE: "Unlimited restoration",
  UNLIMITED_RESTORE: "Unlimited restoration",
  UNLIMITED_RESTORE_100PCT: "Unlimited restoration",
  UNLIMITED_RESET: "Unlimited restoration",
  REASSURE_PLUS_UNLIMITED: "Unlimited restoration",
  REASSURE_STYLE_RESTORE: "Restoration benefit",
  AUTOMATIC_RECHARGE: "Automatic recharge",
  RESTORE_ONCE_100PCT: "100% restoration",
  RESTORE_ONCE_OR_ADDON: "Restoration benefit",
  RECHARGE: "Sum insured recharge",
  RESTORE_AVAILABLE: "Restoration benefit",
};

export function humanizeRoomRent(code: string): string {
  const key = code.trim().toUpperCase();
  return ROOM_LABELS[key] ?? code.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export function humanizeRestoration(code: string): string {
  const key = code.trim().toUpperCase();
  return RESTORATION_LABELS[key] ?? code.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export function matchQualityLabel(policyFit: number, policyFitLabel?: string): string {
  if (policyFitLabel) {
    if (policyFitLabel.toLowerCase().includes("excellent")) return "Excellent Match";
    if (policyFitLabel.toLowerCase().includes("good")) return "Good Match";
    if (policyFitLabel.toLowerCase().includes("fair")) return "Fair Match";
  }
  if (policyFit >= 0.9) return "Excellent Match";
  if (policyFit >= 0.8) return "Good Match";
  if (policyFit >= 0.7) return "Fair Match";
  return "Basic Match";
}

export function informationQualityBadge(quality: string): string {
  if (quality === "High") return "High information quality";
  if (quality === "Medium") return "Moderate information quality";
  return "Limited information quality";
}

export type EvidenceLevel = "strong" | "moderate" | "limited";

export function evidenceLevel(evidence: {
  globally_sparse: boolean;
  sparse_cell_count: number;
}): EvidenceLevel {
  if (evidence.globally_sparse) return "limited";
  if (evidence.sparse_cell_count > 0) return "moderate";
  return "strong";
}

export function evidenceLabel(level: EvidenceLevel): string {
  if (level === "strong") return "Strong Evidence";
  if (level === "moderate") return "Moderate Evidence";
  return "Limited Evidence";
}

export function formatReviewSource(source: string): string {
  const normalized = source.toLowerCase();
  if (normalized.includes("play")) return "Play Store";
  if (normalized.includes("policybazaar") || normalized.includes("policy bazaar")) return "PolicyBazaar";
  if (normalized.includes("mouthshut") || normalized.includes("mouth shut")) return "MouthShut";
  return source;
}

export type WarningTone = "amber" | "grey" | "error";

export function warningTone(message: string): WarningTone {
  const lower = message.toLowerCase();
  if (
    lower.includes("premium") ||
    lower.includes("affordability") ||
    lower.includes("unverified") ||
    lower.includes("uncertain") ||
    lower.includes("sparse") ||
    lower.includes("insufficient") ||
    lower.includes("hospital network") ||
    lower.includes("did not change ranking")
  ) {
    return "amber";
  }
  if (
    lower.includes("insurer") &&
    (lower.includes("not this") ||
      lower.includes("not a specific") ||
      lower.includes("not exact") ||
      lower.includes("all plans"))
  ) {
    return "grey";
  }
  return "amber";
}

export function sentimentEvidenceLabel(sentiment: string, _sparse = false): string {
  return sentiment;
}
