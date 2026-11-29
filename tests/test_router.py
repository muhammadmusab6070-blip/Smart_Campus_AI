"""
test_router.py  (Owner: Manal)
Unit tests for core/request_router.py. Run from the project root.
"""

import unittest

from core.request_router import select_pipeline, is_router_error


def make_request(request_type, current_location=""):
    """
    Builds a minimal request dictionary for router tests.
    """
    return {"request_id": "REQTEST", "request_type": request_type,
            "current_location": current_location}


class TestRouter(unittest.TestCase):

    def test_navigation_only(self):
        """Verify navigation only."""
        result = select_pipeline(make_request("Navigation_Only", "Hostel"))
        self.assertEqual(result["selected_pipeline"], ["Search"])
        self.assertTrue(result["needs_search"])
        self.assertFalse(result["needs_ann"])
        self.assertFalse(result["needs_logic"])
        self.assertFalse(result["needs_csp"])

    def test_eligibility_check(self):
        """Verify eligibility check."""
        result = select_pipeline(make_request("Eligibility_Check"))
        self.assertEqual(result["selected_pipeline"], ["Logic_KB"])
        self.assertTrue(result["needs_logic"])
        self.assertFalse(result["needs_search"])

    def test_booking_without_location_has_no_search(self):
        """Verify booking without location has no search."""
        result = select_pipeline(make_request("Booking_or_Scheduling"))
        self.assertEqual(result["selected_pipeline"], ["Logic_KB", "CSP"])
        self.assertFalse(result["needs_search"])

    def test_booking_with_location_adds_search(self):
        """Verify booking with location adds search."""
        result = select_pipeline(make_request("Booking_or_Scheduling", "Hostel"))
        self.assertEqual(result["selected_pipeline"], ["Logic_KB", "CSP", "Search"])
        self.assertTrue(result["needs_search"])

    def test_urgent_with_location(self):
        """Verify urgent with location."""
        result = select_pipeline(make_request("Urgent_Service_Request", "Library"))
        self.assertEqual(result["selected_pipeline"], ["ANN", "Logic_KB", "CSP", "Search"])
        self.assertTrue(result["needs_ann"])

    def test_full_service(self):
        """Verify full service."""
        result = select_pipeline(make_request("Full_Service_Request", "Hostel"))
        self.assertEqual(result["selected_pipeline"], ["ANN", "Logic_KB", "CSP", "Search"])
        self.assertTrue(result["needs_ann"])
        self.assertTrue(result["needs_logic"])
        self.assertTrue(result["needs_csp"])
        self.assertTrue(result["needs_search"])

    def test_unsupported_type(self):
        """Verify unsupported type."""
        result = select_pipeline(make_request("Pizza_Order"))
        self.assertTrue(is_router_error(result))
        self.assertIn("Unsupported", result["message"])

    def test_not_a_dictionary(self):
        """Verify not a dictionary."""
        self.assertTrue(is_router_error(select_pipeline("hello")))

    def test_base_pipeline_not_changed(self):
        """Calling the router twice must give the same answer."""
        first = select_pipeline(make_request("Urgent_Service_Request", "Hostel"))
        second = select_pipeline(make_request("Urgent_Service_Request", ""))
        self.assertEqual(first["selected_pipeline"], ["ANN", "Logic_KB", "CSP", "Search"])
        self.assertEqual(second["selected_pipeline"], ["ANN", "Logic_KB", "CSP"])


if __name__ == "__main__":
    unittest.main()