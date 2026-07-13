import type {
  CompareRequest,
  PolicyComparisonView,
  RecommendOptionsResponse,
  RecommendRequest,
  RecommendResponse,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  const data = await res.json();
  if (!res.ok) {
    const detail = data.detail ?? data;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data as T;
}

export function fetchRecommendOptions(): Promise<RecommendOptionsResponse> {
  return request("/api/v1/recommend/options");
}

export function postRecommend(body: RecommendRequest): Promise<RecommendResponse> {
  return request("/api/v1/recommend", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function postCompare(body: CompareRequest): Promise<PolicyComparisonView> {
  return request("/api/v1/recommend/compare", {
    method: "POST",
    body: JSON.stringify(body),
  });
}
