"""
test_input.py  (Owner: Manal)
Unit tests for input/preprocessing.py. Run from the project root.
"""

import unittest

from input.preprocessing import preprocess_request, is_error_result


def make_full_service_raw():
    """
    Returns a valid raw Full_Service_Request (messy spelling on purpose).
    """
    return {
        "name": "ali", "role": "Student", "request_type": "full service request",
        "category": "ai lab support", "current_location": "hostel",
        "preferred_slot": "2", "severity": "8", "time_sensitivity": "9",
        "crowd_level": "5", "description_note": "Need help before practical.",
    }


class TestPreprocessing(unittest.TestCase):

    def test_full_service_normalization(self):
        """Names, location and category are normalized."""
        result = preprocess_request(make_full_service_raw())
        self.assertFalse(is_error_result(result))
        self.assertEqual(result["name"], "Ali")
        self.assertEqual(result["role"], "student")
        self.assertEqual(result["request_type"], "Full_Service_Request")
        self.assertEqual(result["category"], "AI_Lab_Support")
        self.assertEqual(result["current_location"], "Hostel")
        self.assertEqual(result["preferred_slot"], 2)
        self.assertEqual(result["severity"], 8)

    def test_navigation_only_valid(self):
        """Navigation needs only two locations; ai lab becomes AI_Lab."""
        raw = {"name": "Guest", "role": "student", "request_type": "Navigation_Only",
               "current_location": "hostel", "destination": "ai lab"}
        result = preprocess_request(raw)
        self.assertFalse(is_error_result(result))
        self.assertEqual(result["destination"], "AI_Lab")

    def test_unknown_name_rejected_for_eligibility(self):
        """A name outside the KB is rejected (not for Navigation_Only)."""
        raw = {"name": "Zubair", "role": "student", "request_type": "Eligibility_Check",
               "query": "Can I use AI_Lab?"}
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_eligibility_valid_drkhan(self):
        """'dr khan' is matched to DrKhan."""
        raw = {"name": "dr khan", "role": "instructor", "request_type": "Eligibility_Check",
               "query": "Can DrKhan use Lab1?"}
        result = preprocess_request(raw)
        self.assertFalse(is_error_result(result))
        self.assertEqual(result["name"], "DrKhan")

    def test_missing_query(self):
        """Eligibility_Check without a query is rejected."""
        raw = {"name": "Ali", "role": "student", "request_type": "Eligibility_Check", "query": ""}
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_bad_slot(self):
        """Slot outside the range is rejected."""
        raw = make_full_service_raw()
        raw["preferred_slot"] = "99"
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_bad_severity_text(self):
        """Non-numeric severity is rejected without crashing."""
        raw = make_full_service_raw()
        raw["severity"] = "very high"
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_unknown_role(self):
        """Verify unknown role."""
        raw = make_full_service_raw()
        raw["role"] = "alien"
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_unknown_location(self):
        """Verify unknown location."""
        raw = make_full_service_raw()
        raw["current_location"] = "Moon"
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_unknown_request_type(self):
        """Verify unknown request type."""
        raw = make_full_service_raw()
        raw["request_type"] = "Pizza_Order"
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_unknown_category(self):
        """Verify unknown category."""
        raw = make_full_service_raw()
        raw["category"] = "Emergency_Help"  # not in the team's 4 categories
        self.assertTrue(is_error_result(preprocess_request(raw)))

    def test_not_a_dictionary(self):
        """Verify not a dictionary."""
        self.assertTrue(is_error_result(preprocess_request("hello")))

    def test_unique_request_ids(self):
        """Verify unique request ids."""
        first = preprocess_request(make_full_service_raw())
        second = preprocess_request(make_full_service_raw())
        self.assertNotEqual(first["request_id"], second["request_id"])


if __name__ == "__main__":
    unittest.main()