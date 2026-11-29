"""
test_response.py  (Owner: Manal)
Unit tests for core/response_generator.py using MOCK outputs (not the teammates' real modules).
"""

import unittest

from core.response_generator import generate_response, build_validation_error_response

REQUEST = {"request_id": "REQTEST"}

MOCK_PRIORITY = {"binary_priority": "urgent", "final_priority": "high", "confidence": 0.87}
MOCK_LOGIC_ALLOWED = {"allowed": True, "entailed": True, "explanation": "Rule R1 satisfied."}
MOCK_LOGIC_DENIED = {"allowed": False, "entailed": False, "explanation": "Missing prerequisite."}
MOCK_CSP_OK = {"decision": "accepted", "assigned_room": "AI_Lab", "assigned_slot": 3,
               "destination": "AI_Lab", "notes": "Preferred slot busy, used 3."}
MOCK_CSP_FAIL = {"decision": "rejected", "assigned_room": "", "assigned_slot": 0,
                 "destination": "", "notes": "No free slot."}
MOCK_SEARCH_OK = {"algorithm_used": "A*", "path": ["Hostel", "AI_Lab"], "cost": 6, "steps": 1}
MOCK_SEARCH_FAIL = {"algorithm_used": "BFS", "path": [], "cost": 0, "steps": 0}

FULL_PIPELINE = ["ANN", "Logic_KB", "CSP", "Search"]


class TestResponse(unittest.TestCase):

    def test_full_success(self):
        """Verify full success."""
        results = {"router": {"selected_pipeline": FULL_PIPELINE}, "priority": MOCK_PRIORITY,
                   "logic": MOCK_LOGIC_ALLOWED, "csp": MOCK_CSP_OK, "search": MOCK_SEARCH_OK}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "accepted")
        self.assertEqual(final["assignment"]["room"], "AI_Lab")
        self.assertEqual(final["assignment"]["slot"], 3)
        self.assertEqual(final["route"]["path"], ["Hostel", "AI_Lab"])
        self.assertEqual(final["priority"]["final_priority"], "high")

    def test_eligibility_denied_stops_pipeline(self):
        """Verify eligibility denied stops pipeline."""
        results = {"router": {"selected_pipeline": FULL_PIPELINE}, "priority": MOCK_PRIORITY,
                   "logic": MOCK_LOGIC_DENIED}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "rejected")
        self.assertEqual(final["assignment"], {})
        self.assertEqual(final["route"], {})
        self.assertIn("denied", final["message"])

    def test_csp_no_solution(self):
        """Verify csp no solution."""
        results = {"router": {"selected_pipeline": FULL_PIPELINE}, "priority": MOCK_PRIORITY,
                   "logic": MOCK_LOGIC_ALLOWED, "csp": MOCK_CSP_FAIL}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "rejected")
        self.assertIn("No feasible assignment", final["message"])

    def test_route_failure(self):
        """Verify route failure."""
        results = {"router": {"selected_pipeline": FULL_PIPELINE}, "priority": MOCK_PRIORITY,
                   "logic": MOCK_LOGIC_ALLOWED, "csp": MOCK_CSP_OK, "search": MOCK_SEARCH_FAIL}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "rejected")
        self.assertIn("No route", final["message"])

    def test_navigation_only_omits_other_modules(self):
        """Verify navigation only omits other modules."""
        results = {"router": {"selected_pipeline": ["Search"]}, "search": MOCK_SEARCH_OK}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "accepted")
        self.assertEqual(final["priority"], {})
        self.assertEqual(final["eligibility"], {})
        self.assertEqual(final["assignment"], {})

    def test_eligibility_only(self):
        """Verify eligibility only."""
        results = {"router": {"selected_pipeline": ["Logic_KB"]}, "logic": MOCK_LOGIC_ALLOWED}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "accepted")
        self.assertTrue(final["eligibility"]["allowed"])

    def test_missing_module_output(self):
        """Router said CSP should run, but results has no csp key."""
        results = {"router": {"selected_pipeline": ["Logic_KB", "CSP"]},
                   "logic": MOCK_LOGIC_ALLOWED}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "error")
        self.assertIn("Missing output from module CSP", final["message"])

    def test_ann_failure_does_not_reject(self):
        """Verify ann failure does not reject."""
        results = {"router": {"selected_pipeline": FULL_PIPELINE},
                   "priority": {"error": True},
                   "logic": MOCK_LOGIC_ALLOWED, "csp": MOCK_CSP_OK, "search": MOCK_SEARCH_OK}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "accepted")
        self.assertIn("Priority could not be predicted", final["message"])

    def test_router_error(self):
        """Verify router error."""
        results = {"router": {"error": True, "message": "Unsupported request type."}}
        final = generate_response(REQUEST, results)
        self.assertEqual(final["decision"], "error")

    def test_validation_error_response(self):
        """Verify validation error response."""
        final = build_validation_error_response({"error": True, "errors": ["bad slot"]})
        self.assertEqual(final["decision"], "error")
        self.assertIn("bad slot", final["message"])

    def test_invalid_inputs_do_not_crash(self):
        """Verify invalid inputs do not crash."""
        self.assertEqual(generate_response("x", "y")["decision"], "error")


if __name__ == "__main__":
    unittest.main()