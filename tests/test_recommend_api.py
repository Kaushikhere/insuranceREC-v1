"""Day 6 — recommend API endpoint tests."""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class RecommendApiTests(unittest.TestCase):
    def test_root_links_recommend_ui(self):
        res = client.get("/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("recommend_ui", body)
        self.assertIn("recommend_api", body)

    def test_recommend_page_returns_html(self):
        res = client.get("/api/v1/recommend/page")
        self.assertEqual(res.status_code, 200)
        self.assertIn("text/html", res.headers.get("content-type", ""))
        self.assertIn("Health Policy Recommender", res.text)

    def test_recommend_options(self):
        res = client.get("/api/v1/recommend/options")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data["aspects"]), 6)
        self.assertEqual(len(data["aspect_evidence"]), 6)
        self.assertEqual(data["sparse_max_n"], 5)
        hospital = next(
            a for a in data["aspect_evidence"] if a["key"] == "hospital_network"
        )
        self.assertFalse(hospital["globally_sparse"])
        self.assertTrue(hospital["tiebreak_usable"])
        self.assertIn(1_000_000, data["cover_options"])
        self.assertIn("demo", data["presentation_modes"])
        self.assertGreaterEqual(data["catalog_total"], 45)
        self.assertGreaterEqual(data["catalog_core"], 25)
        self.assertEqual(data["engine_version"], "v2-phase1")

    def test_options_include_regulator_facts(self):
        res = client.get("/api/v1/recommend/options")
        data = res.json()
        self.assertEqual(len(data["regulator_facts"]), 5)
        self.assertIn("not used in ranking", data["regulator_disclaimer"].lower())
        care = next(f for f in data["regulator_facts"] if f["project_insurer"] == "Care Health Insurance")
        self.assertEqual(care["metric_label"], "Claims paid within 3 months")

    def test_recommend_includes_regulator_facts_for_top_insurers(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": 28, "cover_wanted": 1_000_000},
        )
        data = res.json()
        self.assertGreater(len(data["meta"]["regulator_facts"]), 0)
        insurers = {f["project_insurer"] for f in data["meta"]["regulator_facts"]}
        top_insurers = {t["policy"]["insurer"] for t in data["top"]}
        self.assertTrue(insurers.issubset(top_insurers))

    def test_recommend_includes_why_not_and_trust_disclaimer(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": 28, "cover_wanted": 1_000_000, "presentation_mode": "demo"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("comparison helper", data["meta"]["trust_disclaimer"].lower())
        self.assertGreaterEqual(len(data["why_not"]), len(data["top"]))
        self.assertEqual(data["top"][0]["lost_because"], "Winner")
        self.assertIn("Top match", data["top"][0]["lost_because_label"])
        if len(data["top"]) >= 2:
            self.assertIsNotNone(data["top"][1]["lost_because"])
            self.assertIsNotNone(data["top"][1]["lost_because_label"])

    def test_excluded_have_human_labels_in_developer_mode(self):
        res = client.post(
            "/api/v1/recommend",
            json={
                "age": 62,
                "cover_wanted": 1_000_000,
                "presentation_mode": "developer",
            },
        )
        self.assertEqual(res.status_code, 200)
        excluded = res.json()["excluded"]
        self.assertGreater(len(excluded), 0)
        for row in excluded:
            self.assertIsNotNone(row["excluded_reason_label"])
            self.assertNotEqual(row["excluded_reason_label"], "")
        specialized = [e for e in excluded if e["excluded_reason"] == "specialized_product"]
        for row in specialized:
            self.assertIn("Specialized", row["excluded_reason_label"])

    def test_demo_mode_hides_technical_meta(self):
        res = client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "presentation_mode": "demo",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsNone(data["meta"]["fit_tie_band"])
        self.assertIsNotNone(data["meta"]["status_summary"])
        self.assertIn("Showing the best", data["meta"]["status_summary"])
        self.assertIsNotNone(data["head_to_head"])
        self.assertIn("comparison_title", data["head_to_head"])
        display = data["top"][0]["display"]
        self.assertIn("Excellent", display["policy_fit_label"])
        self.assertIn(display["room_rent_label"], ("No room-rent limit", "Any room category", "Room rent at actuals"))
        self.assertGreater(len(display["review_snippets"]), 0)

    def test_developer_mode_keeps_technical_meta(self):
        res = client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "presentation_mode": "developer",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["meta"]["fit_tie_band"], 0.01)
        self.assertIsNone(data["top"][0]["display"])

    def test_compare_endpoint(self):
        res = client.post(
            "/api/v1/recommend/compare",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "policy_a_id": "care_supreme",
                "policy_b_id": "niva_reassure_2_platinum_plus",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("verdict", data)
        self.assertIn("recommendation_summary", data)
        self.assertGreaterEqual(len(data["rows"]), 6)
        self.assertIsNotNone(data["display_a"]["source_url"])

    def test_recommend_includes_explainability_meta(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": 28, "cover_wanted": 1_000_000, "presentation_mode": "demo"},
        )
        self.assertEqual(res.status_code, 200)
        meta = res.json()["meta"]
        self.assertGreaterEqual(len(meta["explainability_pipeline"]), 6)
        self.assertIn(meta["recommendation_confidence"]["level"], {"HIGH", "MEDIUM", "LOW"})
        self.assertIn("rankings", res.json())
        self.assertGreaterEqual(len(res.json()["rankings"]), 10)

    def test_recommend_young_10l_returns_top_three(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": 28, "cover_wanted": 1_000_000, "persona_name": "api_test"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertEqual(len(data["top"]), 3)
        self.assertGreaterEqual(data["meta"]["eligible_count"], 10)
        self.assertEqual(data["top"][0]["rank"], 1)
        for item in data["top"]:
            self.assertGreaterEqual(item["selected_cover"], 1_000_000)
            self.assertEqual(item["experience_scope"], "insurer")
            self.assertTrue(
                any("insurer-level" in w.lower() for w in item["warnings"])
            )

    def test_invalid_age_returns_422(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": -1, "cover_wanted": 1_000_000},
        )
        self.assertEqual(res.status_code, 422)

    def test_senior_excludes_hdfc_and_young_star(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": 62, "cover_wanted": 1_000_000},
        )
        self.assertEqual(res.status_code, 200)
        excluded_ids = {e["policy_id"] for e in res.json()["excluded"]}
        self.assertIn("hdfc_optima_secure_plus", excluded_ids)
        self.assertIn("star_young_star", excluded_ids)

    def test_claims_heavy_niva_corpus_excluded_from_tiebreak(self):
        """v2: Niva claims/support corpus mismatch must not enter experience tie-break."""
        res = client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_200_000,
                "experience_weights": {
                    "claims": 5,
                    "customer_support": 1,
                    "transparency": 1,
                    "hospital_network": 1,
                    "app_experience": 1,
                    "pricing_value": 1,
                },
            },
        )
        self.assertEqual(res.status_code, 200)
        top = res.json()["top"]
        self.assertGreaterEqual(len(top), 1)
        niva_rows = [row for row in top if "Niva Bupa" in row["policy"]["insurer"]]
        if niva_rows:
            claims = next(
                a for a in niva_rows[0]["experience"] if a["aspect"] == "claims"
            )
            self.assertTrue(claims.get("corpus_mismatch"))
            self.assertFalse(claims["used_in_tiebreak"])

    def test_care_freedom_excluded_at_12l(self):
        res = client.post(
            "/api/v1/recommend",
            json={"age": 28, "cover_wanted": 1_200_000},
        )
        excluded_ids = {e["policy_id"] for e in res.json()["excluded"]}
        self.assertIn("care_freedom", excluded_ids)

    def test_hospital_only_weights_profile_warning(self):
        res = client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "presentation_mode": "demo",
                "experience_weights": {
                    "claims": 0,
                    "customer_support": 0,
                    "transparency": 0,
                    "hospital_network": 5,
                    "app_experience": 0,
                    "pricing_value": 0,
                },
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["meta"]["profile_ranking_confidence"], "HIGH")
        # Demo mode hides corpus-level profile warnings from end users.
        self.assertEqual(data["meta"]["profile_warnings"], [])

        dev = client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "presentation_mode": "developer",
                "experience_weights": {
                    "claims": 0,
                    "customer_support": 0,
                    "transparency": 0,
                    "hospital_network": 5,
                    "app_experience": 0,
                    "pricing_value": 0,
                },
            },
        )
        self.assertEqual(dev.status_code, 200)
        dev_data = dev.json()
        self.assertEqual(dev_data["meta"]["profile_warnings"], [])

    def test_strict_budget_empty_guidance(self):
        res = client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "budget_annual": 5_000,
                "budget_strict": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["meta"]["eligible_count"], 0)
        self.assertIsNotNone(data["meta"]["empty_guidance"])
        self.assertIn("strict budget", data["meta"]["empty_guidance"].lower())


if __name__ == "__main__":
    unittest.main()
