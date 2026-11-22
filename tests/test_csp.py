"""
tests/test_csp.py
Owner: Javeria
Tests for csp/scheduler.py
Run from the project root:  python -m unittest tests.test_csp -v
"""

import unittest

from csp.scheduler import schedule_request, reset_bookings, get_bookings

HIGH = {"binary_priority": "urgent", "final_priority": "high", "confidence": 0.87}
NORMAL = {"binary_priority": "not_urgent", "final_priority": "normal", "confidence": 0.7}


def make_request(name="Ali", category="AI_Lab_Support", slot=2,
                 request_type="Full_Service_Request", group_id=""):
    """
    Builds a small request dictionary for the tests.
    """
    return {"name": name, "request_type": request_type, "category": category,
            "preferred_slot": slot, "group_id": group_id}


class TestCspScheduler(unittest.TestCase):

    def setUp(self):
        """Start every test with the demo bookings (Sara has AI_Lab slot 2)."""
        reset_bookings()

    def test_preferred_slot_is_used_when_free(self):
        """Slot 3 is free, so the preferred slot 3 must be assigned."""
        result = schedule_request(make_request(slot=3), HIGH)
        self.assertEqual(result["decision"], "accepted")
        self.assertEqual(result["assigned_room"], "AI_Lab")
        self.assertEqual(result["assigned_slot"], 3)
        self.assertEqual(result["destination"], "AI_Lab")

    def test_alternative_slot_with_explanation(self):
        """Slot 2 is taken by Sara, so the nearest free slot (3) is assigned."""
        result = schedule_request(make_request(slot=2), HIGH)
        self.assertEqual(result["decision"], "accepted")
        self.assertEqual(result["assigned_slot"], 3)
        self.assertIn("Preferred slot 2", result["notes"])
        self.assertIn("already booked", result["notes"])

    def test_no_double_booking(self):
        """Two people who want the same slot must get different slots."""
        first = schedule_request(make_request(name="Ali", slot=3), HIGH)
        second = schedule_request(make_request(name="DrKhan", slot=3), HIGH)
        self.assertEqual(first["assigned_slot"], 3)
        self.assertNotEqual(second["assigned_slot"], 3)
        pairs = [(b["room"], b["slot"]) for b in get_bookings()]
        self.assertEqual(len(pairs), len(set(pairs)))

    def test_impossible_schedule(self):
        """When all AI_Lab slots are used, the request is rejected with reasons."""
        results = []
        for _ in range(4):
            results.append(schedule_request(make_request(slot=3), HIGH))
        self.assertEqual([r["decision"] for r in results[:3]],
                         ["accepted", "accepted", "accepted"])
        last = results[3]
        self.assertEqual(last["decision"], "rejected")
        self.assertIsNone(last["assigned_slot"])
        self.assertEqual(last["assigned_room"], "")
        self.assertIn("No feasible assignment", last["notes"])
        pairs = [(b["room"], b["slot"]) for b in get_bookings()]
        self.assertEqual(len(pairs), len(set(pairs)))

    def test_priority_unlocks_reserved_slot(self):
        """AI_Lab slot 4 is reserved: normal priority cannot use it, high can."""
        normal_result = schedule_request(make_request(slot=4), NORMAL)
        self.assertEqual(normal_result["assigned_slot"], 3)
        reset_bookings()
        high_result = schedule_request(make_request(slot=4), HIGH)
        self.assertEqual(high_result["assigned_slot"], 4)

    def test_priority_formats(self):
        """Priority can be a dictionary, a text, or None (treated as normal)."""
        self.assertEqual(schedule_request(make_request(slot=4), "high")["assigned_slot"], 4)
        reset_bookings()
        self.assertEqual(schedule_request(make_request(slot=4), None)["assigned_slot"], 3)
        reset_bookings()
        result = schedule_request(make_request(slot=4), "super-duper")
        self.assertEqual(result["assigned_slot"], 3)
        self.assertIn("unknown", result["notes"])

    def test_not_eligible_is_never_scheduled(self):
        """Sara is not proven eligible, so no room or slot may be given."""
        before = len(get_bookings())
        result = schedule_request(make_request(name="Sara", slot=1), HIGH)
        self.assertEqual(result["decision"], "rejected")
        self.assertEqual(result["assigned_room"], "")
        self.assertIn("eligibility", result["notes"])
        self.assertEqual(len(get_bookings()), before)

    def test_group_too_big_for_room(self):
        """Group G4 has 5 people but AI_Lab holds 4, so the request is rejected."""
        request = make_request(slot=1, group_id="G4")
        result = schedule_request(request, HIGH)
        self.assertEqual(result["decision"], "rejected")
        self.assertIn("holds 4", result["notes"])

    def test_group_viva_fits_seminar_room(self):
        """Group G4 (5 people) fits the Seminar_Room (capacity 10)."""
        request = make_request(name="DrKhan", category="Viva", slot=2,
                               request_type="Booking_or_Scheduling", group_id="G4")
        result = schedule_request(request, None)
        self.assertEqual(result["decision"], "accepted")
        self.assertEqual(result["assigned_room"], "Seminar_Room")
        self.assertEqual(result["assigned_slot"], 2)

    def test_second_room_used_when_first_is_full(self):
        """Viva can use Exam_Hall too, but it is not open in slot 1."""
        request = make_request(name="DrKhan", category="Viva", slot=1,
                               request_type="Booking_or_Scheduling")
        first = schedule_request(request, None)
        self.assertEqual(first["assigned_room"], "Seminar_Room")
        self.assertEqual(first["assigned_slot"], 1)

    def test_person_cannot_book_same_slot_twice(self):
        """Ali cannot have two bookings in slot 3, even in a different request."""
        schedule_request(make_request(slot=3), HIGH)
        second = schedule_request(make_request(slot=3), HIGH)
        self.assertNotEqual(second["assigned_slot"], 3)

    def test_maintenance_goes_to_admin_block(self):
        """Staff member Bilal gets the Admin_Block for maintenance."""
        request = make_request(name="Bilal", category="Maintenance", slot=2,
                               request_type="Booking_or_Scheduling")
        result = schedule_request(request, None)
        self.assertEqual(result["decision"], "accepted")
        self.assertEqual(result["assigned_room"], "Admin_Block")
        self.assertEqual(result["destination"], "Admin_Block")

    def test_no_preferred_slot(self):
        """Without a preferred slot the earliest feasible slot is assigned."""
        request = make_request(slot=None, request_type="Urgent_Service_Request")
        result = schedule_request(request, HIGH)
        self.assertEqual(result["decision"], "accepted")
        self.assertEqual(result["assigned_slot"], 1)

    def test_bad_inputs_do_not_crash(self):
        """Invalid slot, unknown group, wrong request type, bad request."""
        for bad_slot in [0, 5, 7, -1, "abc", True, 2.5]:
            result = schedule_request(make_request(slot=bad_slot), HIGH)
            self.assertEqual(result["decision"], "rejected")
        unknown_group = make_request(slot=1, group_id="G99")
        self.assertEqual(schedule_request(unknown_group, HIGH)["decision"], "rejected")
        wrong_type = make_request(request_type="Navigation_Only")
        self.assertEqual(schedule_request(wrong_type, HIGH)["decision"], "rejected")
        self.assertEqual(schedule_request("not a dictionary")["decision"], "rejected")
        self.assertEqual(schedule_request({})["decision"], "rejected")

    def test_slot_as_text_digit_is_accepted(self):
        """A slot typed as the text '3' is converted to the number 3."""
        result = schedule_request(make_request(slot="3"), HIGH)
        self.assertEqual(result["assigned_slot"], 3)


if __name__ == "__main__":
    unittest.main()