"""Regression tests for aspect tagging guards (50-row audit failure classes)."""

from __future__ import annotations

import unittest

from app.constants.canonical_aspects import CanonicalAspect
from app.services.aspect_organizer import keyword_match_reasons, tag_from_keywords
from app.services.aspect_tagging_guards import guarded_keyword_tags, strip_metadata


class MetadataAgentCodeTests(unittest.TestCase):
    """Rows 21, 27, 33, 39: Agent Code metadata must not trigger Customer Support."""

    def test_metadata_only_review_has_no_support_tag(self):
        text = "Plan Name: Health Companion Agent Code: BPW01735"
        tags = tag_from_keywords(text, "Niva Bupa Health")
        self.assertNotIn(CanonicalAspect.CUSTOMER_SUPPORT, tags)

    def test_strip_metadata_removes_agent_code(self):
        cleaned = strip_metadata("Plan Name: HEALTH OPTIMA Agent Code: BPW01473")
        self.assertNotIn("agent", cleaned.lower())
        self.assertEqual(cleaned, "")

    def test_real_support_after_metadata_still_tags(self):
        text = (
            "Customer service was excellent and resolved my issue quickly. "
            "Plan Name: Health Companion Agent Code: BPW01735"
        )
        tags = tag_from_keywords(text, "Niva Bupa Health")
        self.assertIn(CanonicalAspect.CUSTOMER_SUPPORT, tags)


class ThirdPartyAttributionTests(unittest.TestCase):
    """Rows 3, 31: praise/complaints about PolicyBazaar must not credit the insurer."""

    def test_policybazaar_support_praise_not_insurer_support(self):
        text = "policy bazaar gives the best support to their customers."
        tags = tag_from_keywords(text, "Star Health")
        self.assertNotIn(CanonicalAspect.CUSTOMER_SUPPORT, tags)

    def test_policybazaar_fraud_contrast_not_insurer_transparency(self):
        text = (
            "Trustworthy website I rarely trust the online purchasing because of the "
            "possibility of fraud but Policybazaar has built my trust up."
        )
        tags = tag_from_keywords(text, "Care Health Insurance")
        self.assertNotIn(CanonicalAspect.TRANSPARENCY, tags)

    def test_insurer_fraud_complaint_still_tags_transparency(self):
        text = "Fraudulent company – No real customer support. This company is fraudulent."
        tags = tag_from_keywords(text, "Care Health Insurance")
        self.assertIn(CanonicalAspect.TRANSPARENCY, tags)


class CashlessClaimsVsHospitalTests(unittest.TestCase):
    """Rows 14, 20, 44: cashless approval/facility → Claims, not Hospital Network."""

    def test_cashless_hospitalization_claim_approval_is_claims_not_hospital(self):
        text = (
            "Dear Care Health Insurance Team, I would like to express my sincere gratitude "
            "to Care Health Insurance for approving my cashless hospitalization claim and "
            "extending timely financial support during a very critical phase of my life."
        )
        tags = tag_from_keywords(text, "Care Health Insurance")
        self.assertIn(CanonicalAspect.CLAIMS, tags)
        self.assertNotIn(CanonicalAspect.HOSPITAL_NETWORK, tags)

    def test_cashless_treatment_approval_is_claims_not_hospital(self):
        text = "Approval for the cashless treatment is awesome."
        tags = tag_from_keywords(text, "Niva Bupa Health")
        self.assertIn(CanonicalAspect.CLAIMS, tags)
        self.assertNotIn(CanonicalAspect.HOSPITAL_NETWORK, tags)

    def test_cashless_facility_without_network_is_claims_not_hospital(self):
        text = (
            "They make effort to solve the issue on priority basis and able to satisfy all "
            "his customers and provide cashless facility and actually care about people."
        )
        tags = tag_from_keywords(text, "Care Health Insurance")
        self.assertIn(CanonicalAspect.CLAIMS, tags)
        self.assertNotIn(CanonicalAspect.HOSPITAL_NETWORK, tags)

    def test_network_hospitals_offering_cashless_stays_hospital(self):
        text = (
            "Cashless Hospital Network: One of the standout features is its extensive "
            "network of hospitals offering cashless treatment, which means policyholders "
            "can avail of services without the hassle of upfront payments."
        )
        tags = tag_from_keywords(text, "Niva Bupa Health")
        self.assertIn(CanonicalAspect.HOSPITAL_NETWORK, tags)

    def test_portal_cashless_hospital_listing_stays_hospital(self):
        text = (
            "When I need claim, I go to choithram hospital in indore which its portal "
            "show cashless hospital but choithram hospital staff told me star health "
            "policy holder Go out."
        )
        tags = tag_from_keywords(text, "Star Health")
        self.assertIn(CanonicalAspect.HOSPITAL_NETWORK, tags)


class TransparencyNegationTests(unittest.TestCase):
    """Row 31: fraud/scam with negation or contrast must not auto-tag Transparency."""

    def test_not_fraud_skipped(self):
        text = "This is not fraud and the insurer was transparent throughout."
        reasons = guarded_keyword_tags(text, "Star Health")
        self.assertNotIn(CanonicalAspect.TRANSPARENCY, reasons)

    def test_possibility_of_fraud_but_policybazaar_skipped(self):
        text = (
            "I rarely trust online purchasing because of the possibility of fraud but "
            "Policybazaar has built my trust up."
        )
        tags = tag_from_keywords(text, "Niva Bupa Health")
        self.assertNotIn(CanonicalAspect.TRANSPARENCY, tags)


class PricingValueTighteningTests(unittest.TestCase):
    """Rows 22, 28, 40: bare cost needs price context; claim-rejection hospital expense does not."""

    def test_bare_cost_without_price_context_not_pricing(self):
        text = (
            "Free health check up coupons - I always use this once in a year and I always "
            "take home visit option for all medical tests at free of cost."
        )
        tags = tag_from_keywords(text, "ICICI Lombard Health")
        self.assertNotIn(CanonicalAspect.PRICING_VALUE, tags)

    def test_claim_rejection_hospital_expense_not_pricing(self):
        text = (
            "Because of their rejection I had to bear the cost of entire hospitalization "
            "which amounted upto 68327-/- rupees."
        )
        tags = tag_from_keywords(text, "ICICI Lombard Health")
        self.assertIn(CanonicalAspect.CLAIMS, tags)
        self.assertNotIn(CanonicalAspect.PRICING_VALUE, tags)

    def test_premium_phrase_still_pricing(self):
        text = "And even its premium is also low as compared to other companies."
        tags = tag_from_keywords(text, "HDFC ERGO Health")
        self.assertIn(CanonicalAspect.PRICING_VALUE, tags)

    def test_cost_with_premium_context_still_pricing(self):
        text = (
            "I was paying premium for 2 years. The cost of communication and time is "
            "much more than the claim amount I applied for."
        )
        tags = tag_from_keywords(text, "HDFC ERGO Health")
        self.assertIn(CanonicalAspect.PRICING_VALUE, tags)


class ValidationRowRegressionMap(unittest.TestCase):
    """Document expected improvements on previously failing validation rows."""

    CASES = {
        3: {
            "text": "policy bazaar gives the best support to their customers.",
            "company": "Star Health",
            "removed": {CanonicalAspect.CUSTOMER_SUPPORT},
        },
        14: {
            "text": (
                "approving my cashless hospitalization claim and extending timely "
                "financial support"
            ),
            "company": "Care Health Insurance",
            "removed": {CanonicalAspect.HOSPITAL_NETWORK},
            "kept": {CanonicalAspect.CLAIMS},
        },
        20: {
            "text": "Approval for the cashless treatment is awesome.",
            "company": "Niva Bupa Health",
            "removed": {CanonicalAspect.HOSPITAL_NETWORK},
            "kept": {CanonicalAspect.CLAIMS},
        },
        21: {
            "text": "Plan Name: Health Companion Agent Code: BPW01735",
            "company": "Niva Bupa Health",
            "removed": {CanonicalAspect.CUSTOMER_SUPPORT},
        },
        27: {
            "text": "Plan Name: HEALTH OPTIMA Agent Code: BPW01473",
            "company": "Star Health",
            "removed": {CanonicalAspect.CUSTOMER_SUPPORT},
        },
        28: {
            "text": (
                "Because of their rejection I had to bear the cost of entire "
                "hospitalization which amounted upto 68327-/- rupees."
            ),
            "company": "ICICI Lombard Health",
            "removed": {CanonicalAspect.PRICING_VALUE},
            "kept": {CanonicalAspect.CLAIMS},
        },
        31: {
            "text": (
                "Trustworthy website I rarely trust the online purchasing because of the "
                "possibility of fraud but Policybazaar has built my trust up."
            ),
            "company": "Care Health Insurance",
            "removed": {CanonicalAspect.TRANSPARENCY},
        },
        33: {
            "text": "Plan Name: Heartbeat Silver Agent Code: BPW01735",
            "company": "Niva Bupa Health",
            "removed": {CanonicalAspect.CUSTOMER_SUPPORT},
        },
        39: {
            "text": "Plan Name: Health Companion Gold Agent Code: BPW01735",
            "company": "Niva Bupa Health",
            "removed": {CanonicalAspect.CUSTOMER_SUPPORT},
        },
        44: {
            "text": "provide cashless facility and actually care about people.",
            "company": "Care Health Insurance",
            "removed": {CanonicalAspect.HOSPITAL_NETWORK},
            "kept": {CanonicalAspect.CLAIMS},
        },
    }

    def test_validation_row_improvements(self):
        for row_no, case in self.CASES.items():
            with self.subTest(validation_row=row_no):
                tags = tag_from_keywords(case["text"], case["company"])
                for aspect in case.get("removed", set()):
                    self.assertNotIn(
                        aspect,
                        tags,
                        msg=f"row {row_no}: expected {aspect.value} removed",
                    )
                for aspect in case.get("kept", set()):
                    self.assertIn(
                        aspect,
                        tags,
                        msg=f"row {row_no}: expected {aspect.value} kept",
                    )


if __name__ == "__main__":
    unittest.main()
