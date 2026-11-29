import unittest

from csp.scheduler import reset_bookings
from main import run_pipeline


class PipelineTests(unittest.TestCase):
    def test_request_types(self):
        """Verify request types."""
        cases = [
            ("Navigation_Only", {}, {"route"}),
            ("Eligibility_Check", {}, {"eligibility"}),
            ("Booking_or_Scheduling", {"current_location": ""}, {"eligibility", "assignment"}),
            ("Urgent_Service_Request", {"category": "Access_Request"}, {"priority", "eligibility", "assignment", "route"}),
            ("Full_Service_Request", {"category": "Viva_Scheduling"}, {"priority", "eligibility", "assignment", "route"}),
        ]
        self.addCleanup(reset_bookings)
        for kind, overrides, expected in cases:
            with self.subTest(kind=kind):
                reset_bookings()
                request = dict(name="Ali", role="student", request_type=kind,
                               category="AI_Lab_Support", preferred_slot=2,
                               query="Eligible(Ali, AI)", current_location="Hostel",
                               destination="Library", severity=8, time_sensitivity=9,
                               crowd_level=5)
                result = run_pipeline({**request, **overrides})
                decision = {"Navigation_Only": "completed", "Eligibility_Check": "answered"}.get(kind, "accepted")
                self.assertEqual(result["decision"], decision, result["message"])
                modules = ("priority", "eligibility", "assignment", "route")
                self.assertEqual({key for key in modules if result[key]}, expected)
                if result["route"]:
                    target = result["assignment"].get("destination", "Library")
                    self.assertEqual(result["route"]["path"][-1], target)

    def test_denial_stops_booking_and_navigation(self):
        """Verify denial stops booking and navigation."""
        result = run_pipeline(dict(name="Sara", role="student", request_type="Booking_or_Scheduling",
                                   category="AI_Lab_Support", preferred_slot=2, current_location="Hostel"))
        self.assertEqual(result["decision"], "rejected")
        self.assertFalse(result["assignment"])
        self.assertFalse(result["route"])

    def test_invalid_input(self):
        """Verify invalid input."""
        self.assertEqual(run_pipeline({})["decision"], "error")

    def test_urgent_without_directions(self):
        """An urgent assignment can finish without a route."""
        self.addCleanup(reset_bookings)
        result = run_pipeline(dict(name="Ali", role="student", request_type="Urgent_Service_Request",
                                   category="Access", current_location="Hostel", severity=8,
                                   time_sensitivity=9, crowd_level=5, wants_directions=False))
        self.assertEqual(result["decision"], "accepted")
        self.assertTrue(result["assignment"])
        self.assertFalse(result["route"])

    def test_known_role_conflict(self):
        """Reject a mismatched campus role before running service modules."""
        result = run_pipeline(dict(name="Bilal", role="student", request_type="Booking_or_Scheduling",
                                   category="Maintenance", preferred_slot=2))
        self.assertEqual(result["decision"], "error")
        self.assertIn("registered as staff", result["message"])

    def test_negative_query_is_answered(self):
        """An answered query may have a negative result."""
        result = run_pipeline(dict(name="Hamza", role="student", request_type="Eligibility_Check",
                                   query="UsesLab(Hamza, Lab1)"))
        self.assertEqual(result["decision"], "answered")
        self.assertFalse(result["eligibility"]["entailed"])

    def test_claim_and_distance_reach_encoder(self):
        """Preserve pre-assignment estimates and claims through preprocessing."""
        from input.preprocessing import preprocess_request
        from ann.feature_encoder import encode_request
        raw = dict(name="Ali", role="student", request_type="Full_Service_Request",
                   category="AI_Lab_Support", current_location="Hostel", preferred_slot=2,
                   severity=8, time_sensitivity=9, crowd_level=5)
        for distance, claim in [(4, True), (7, False)]:
            vector = encode_request(preprocess_request({**raw, "distance": distance, "eligibility_claim": claim}))
            self.assertEqual(vector, [0, 0, 8, 9, 5, distance, int(claim)])

    def test_slot_typo_retries_only_slot(self):
        """Keep the entered booking details when the preferred slot is mistyped."""
        from unittest.mock import patch
        from input.input_handler import collect_request
        with patch("builtins.input", side_effect=["Ali", "student", "3", "1", "5", "2", "", ""]), patch("builtins.print"):
            request = collect_request()
        self.assertEqual(request["preferred_slot"], "2")
        self.assertEqual(request["name"], "Ali")
