"""
tests/test_logic.py
Owner: Javeria
Tests for logic/knowledge_base.py and logic/eligibility.py
Run from the project root:  python -m unittest tests.test_logic -v
"""

import unittest

from logic.knowledge_base import build_knowledge_base, ask, parse_query
from logic.eligibility import check_eligibility


class TestLogicModule(unittest.TestCase):

    def test_student_allowed(self):
        """Ali is enrolled in AI, so he may use the lab (rule R2)."""
        request = {"name": "Ali", "request_type": "Full_Service_Request",
                   "category": "AI_Lab_Support"}
        result = check_eligibility(request)
        self.assertTrue(result["allowed"])
        self.assertTrue(result["entailed"])
        self.assertIn("Allowed", result["explanation"])

    def test_instructor_proof_chain(self):
        """DrKhan: Teaches -> Instructor (R3) -> UsesLab (R4)."""
        request = {"name": "DrKhan", "request_type": "Eligibility_Check",
                   "query": "UsesLab(DrKhan, Lab1)"}
        result = check_eligibility(request)
        self.assertTrue(result["entailed"])
        self.assertIn("Teaches(DrKhan, AI)", result["explanation"])
        self.assertIn("R3", result["explanation"])
        self.assertIn("R4", result["explanation"])

    def test_not_proven_is_denied(self):
        """Sara has no enrollment, so UsesLab is not proven -> denied."""
        request = {"name": "Sara", "request_type": "Booking_or_Scheduling",
                   "category": "AI_Lab_Support"}
        result = check_eligibility(request)
        self.assertFalse(result["allowed"])
        self.assertIn("not proven", result["explanation"])

    def test_proven_false_is_denied(self):
        """Hamza is explicitly marked as not allowed in Lab1."""
        request = {"name": "Hamza", "request_type": "Booking_or_Scheduling",
                   "category": "AI_Lab_Support"}
        result = check_eligibility(request)
        self.assertFalse(result["allowed"])
        self.assertIn("explicitly marked as false", result["explanation"])

    def test_unknown_person_is_denied(self):
        """A person who is not in the knowledge base cannot be proven allowed."""
        request = {"name": "Zubair", "request_type": "Urgent_Service_Request",
                   "category": "AI_Lab_Support"}
        result = check_eligibility(request)
        self.assertFalse(result["allowed"])

    def test_inconsistent_knowledge_base(self):
        """A fact that is both true and false must be reported."""
        knowledge_base = build_knowledge_base(
            negative_facts=[("UsesLab", "Ali", "Lab1")])
        answer = ask(knowledge_base, "UsesLab(Ali, Lab1)")
        self.assertEqual(answer["status"], "inconsistent")
        self.assertFalse(answer["entailed"])

    def test_invalid_queries(self):
        """Bad query text must not crash and must be denied."""
        for bad_query in ["UsesLab DrKhan Lab1", "", "UsesLab(DrKhan,)", "UsesLab(?x, Lab1)"]:
            request = {"name": "DrKhan", "request_type": "Eligibility_Check",
                       "query": bad_query}
            result = check_eligibility(request)
            self.assertFalse(result["allowed"])
            self.assertIn("Invalid query", result["explanation"])

    def test_bad_request_input(self):
        """Missing category, unknown category, non-dictionary request."""
        no_category = {"name": "Ali", "request_type": "Full_Service_Request"}
        self.assertFalse(check_eligibility(no_category)["allowed"])
        wrong_category = {"name": "Ali", "request_type": "Full_Service_Request",
                          "category": "Pizza"}
        self.assertFalse(check_eligibility(wrong_category)["allowed"])
        self.assertFalse(check_eligibility("not a dictionary")["allowed"])

    def test_name_cannot_inject_query(self):
        """A tricky name must not change the logic query."""
        request = {"name": "Sara, Lab1)", "request_type": "Booking_or_Scheduling",
                   "category": "AI_Lab_Support"}
        self.assertFalse(check_eligibility(request)["allowed"])

    def test_spelling_is_normalized(self):
        """'ali' and 'Dr Khan' match the names in the knowledge base."""
        request = {"name": "ali", "request_type": "Full_Service_Request",
                   "category": "AI_Lab_Support"}
        self.assertTrue(check_eligibility(request)["allowed"])
        request = {"name": "Dr Khan", "request_type": "Booking_or_Scheduling",
                   "category": "AI_Lab_Support"}
        self.assertTrue(check_eligibility(request)["allowed"])

    def test_staff_maintenance(self):
        """Staff member Bilal may request maintenance (R7, R8)."""
        request = {"name": "Bilal", "request_type": "Booking_or_Scheduling",
                   "category": "Maintenance"}
        self.assertTrue(check_eligibility(request)["allowed"])

    def test_parse_query(self):
        """Query text becomes a tuple."""
        self.assertEqual(parse_query("UsesLab(DrKhan, Lab1)"),
                         ("UsesLab", "DrKhan", "Lab1"))
        with self.assertRaises(ValueError):
            parse_query("UsesLab(DrKhan")


if __name__ == "__main__":
    unittest.main()