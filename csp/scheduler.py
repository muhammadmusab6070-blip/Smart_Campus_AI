"""
csp/scheduler.py
Owner: Javeria (CSP Scheduler module)

Assigns a ROOM and a SLOT to a request without breaking any constraint.
Main function for the team:  schedule_request(request, priority=None)  ->  CSP dictionary

CSP dictionary keys (same as the team contract):
  decision        "accepted" or "rejected"
  assigned_room   e.g. "AI_Lab" ("" if rejected)
  assigned_slot   1-4 (None if rejected)
  destination     the assigned room, used later by Search ("" if rejected)
  notes           readable explanation (why a slot was moved, why it failed)

How the CSP is modelled
  Variables : slot, room
  Domains   : slot -> the slots 1-4 (tried in the user's preferred order)
              room -> the rooms that fit the request category
  Constraints (all must be true):
    1. room_open        the room is open in that slot (availability)
    2. no_double_book   nobody else booked that room in that slot
    3. capacity         the room is big enough for the group
    4. person_free      the same person has no other booking in that slot
    5. reserved_slot    reserved slots are only for high / urgent priority
  Solver    : backtracking search. It tries a value, checks the constraints,
              goes back and tries the next value when a constraint breaks.

Eligibility: this module asks the Logic / KB module again before scheduling,
so a request that is not proven allowed can never get a room or slot.

ALL ROOMS, SLOTS, GROUPS AND BOOKINGS BELOW ARE DEMONSTRATION DATA.
They are not official university data. Change them in one place (top of file).
"""

from logic.eligibility import check_eligibility

# ----------------------------------------------------------------------
# DEMONSTRATION DATA (configurable)
# ----------------------------------------------------------------------
ALL_SLOTS = [1, 2, 3, 4]
SCHEDULING_REQUEST_TYPES = ["Booking_or_Scheduling", "Urgent_Service_Request",
                            "Full_Service_Request"]
PRIORITY_LEVELS = ["low", "normal", "high", "urgent"]
HIGH_PRIORITY_LEVELS = ["high", "urgent"]

# Rooms are names of nodes in the campus graph, so Search can route to them.
CATEGORY_TO_ROOMS = {
    "AI_Lab_Support": ["AI_Lab"],
    "Viva": ["Seminar_Room", "Exam_Hall"],
    "Access": ["AI_Lab"],
    "Maintenance": ["Admin_Block"],
}

ROOM_CAPACITY = {"AI_Lab": 4, "Seminar_Room": 10, "Exam_Hall": 40, "Admin_Block": 5}

# Slots in which each room is open (availability).
ROOM_OPEN_SLOTS = {
    "AI_Lab": [1, 2, 3, 4],
    "Seminar_Room": [1, 2, 3, 4],
    "Exam_Hall": [2, 3, 4],
    "Admin_Block": [1, 2, 3],
}

# Number of people in each group (used for the capacity constraint).
GROUP_SIZES = {"G1": 3, "G2": 2, "G3": 3, "G4": 5, "G5": 4, "G6": 2}

# (room, slot) pairs that only high / urgent priority requests may use.
RESERVED_FOR_HIGH_PRIORITY = [("AI_Lab", 4)]

# Bookings that already exist when the program starts.
DEMO_EXISTING_BOOKINGS = [
    {"room": "AI_Lab", "slot": 2, "name": "Sara"},
]

# The current list of bookings (changes while the program runs).
BOOKINGS = []

VARIABLES = ["slot", "room"]


def reset_bookings():
    """
    Puts the booking list back to the demo starting state.
    Used at program start and by the tests.
    """
    BOOKINGS.clear()
    for booking in DEMO_EXISTING_BOOKINGS:
        BOOKINGS.append(dict(booking))


def get_bookings():
    """
    Returns a copy of the current booking list.
    """
    return [dict(booking) for booking in BOOKINGS]


reset_bookings()


# ----------------------------------------------------------------------
# Small helper functions
# ----------------------------------------------------------------------
def make_csp_result(decision, room, slot, notes):
    """
    Builds the CSP dictionary in the format agreed by the team.
    """
    return {"decision": decision, "assigned_room": room, "assigned_slot": slot,
            "destination": room, "notes": notes}


def name_key(name):
    """
    Makes names comparable: "Dr Khan" and "drkhan" give the same key.
    """
    return str(name).replace(" ", "").lower()


def get_priority_level(priority):
    """
    Reads the priority given by the ANN module (a PRIORITY dictionary,
    a plain text like "high", or None).
    Returns (level, warning). Unknown or missing priority becomes "normal".
    """
    if priority is None:
        return "normal", ""
    if isinstance(priority, dict):
        level = priority.get("final_priority", "")
    else:
        level = priority
    level = str(level).strip().lower()
    if level in PRIORITY_LEVELS:
        return level, ""
    return "normal", "Priority '" + level + "' is unknown, so 'normal' was used. "


def read_preferred_slot(request):
    """
    Returns the preferred slot as an int (1-4) or None if none was given.
    Raises ValueError if the value is not a valid slot.
    """
    value = request.get("preferred_slot")
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Preferred slot must be a number from 1 to 4.")
    if isinstance(value, str):
        if not value.strip().isdigit():
            raise ValueError("Preferred slot must be a number from 1 to 4.")
        value = int(value.strip())
    if not isinstance(value, int) or value not in ALL_SLOTS:
        raise ValueError("Preferred slot must be in " + str(ALL_SLOTS) + ", got " + str(value) + ".")
    return value


def get_group_size(request):
    """
    Returns how many people the booking is for: 1 if no group_id is given,
    otherwise the size from GROUP_SIZES.
    Raises ValueError for a group_id that is not in GROUP_SIZES.
    """
    group_id = str(request.get("group_id") or "").strip()
    if group_id == "":
        return 1
    if group_id not in GROUP_SIZES:
        raise ValueError("Unknown group_id '" + group_id + "'. Known groups: "
                         + ", ".join(sorted(GROUP_SIZES)))
    return GROUP_SIZES[group_id]


def order_slots(preferred_slot):
    """
    Decides the order in which slots are tried by the solver.
    The preferred slot is first, then the nearest slots. If two slots are
    equally near, the LATER slot is tried first. Without a preferred slot,
    slots are tried from earliest to latest.
    """
    if preferred_slot is None:
        return list(ALL_SLOTS)
    other_slots = [slot for slot in ALL_SLOTS if slot != preferred_slot]
    other_slots.sort(key=lambda slot: (abs(slot - preferred_slot), -slot))
    return [preferred_slot] + other_slots


# ----------------------------------------------------------------------
# Constraints. Each returns "" if satisfied, or a text reason if broken.
# ----------------------------------------------------------------------
def check_room_open(assignment, context):
    """
    Constraint 1 (availability): the room must be open in the chosen slot.
    """
    room = assignment["room"]
    slot = assignment["slot"]
    if slot not in ROOM_OPEN_SLOTS.get(room, []):
        return room + " is not open in slot " + str(slot)
    return ""


def check_no_double_booking(assignment, context):
    """
    Constraint 2: the same room cannot be booked twice in the same slot.
    """
    room = assignment["room"]
    slot = assignment["slot"]
    for booking in context["bookings"]:
        if booking["room"] == room and booking["slot"] == slot:
            return room + " is already booked in slot " + str(slot)
    return ""


def check_capacity(assignment, context):
    """
    Constraint 3 (capacity / group): the room must hold the whole group.
    """
    room = assignment["room"]
    capacity = ROOM_CAPACITY.get(room, 0)
    if capacity < context["group_size"]:
        return (room + " holds " + str(capacity) + " people but this booking is for "
                + str(context["group_size"]))
    return ""


def check_person_free(assignment, context):
    """
    Constraint 4: one person cannot have two bookings in the same slot.
    """
    slot = assignment["slot"]
    for booking in context["bookings"]:
        if booking["slot"] == slot and name_key(booking["name"]) == name_key(context["name"]):
            return context["name"] + " already has a booking in slot " + str(slot)
    return ""


def check_reserved_slot(assignment, context):
    """
    Constraint 5 (priority): reserved slots are only for high / urgent priority.
    """
    room = assignment["room"]
    slot = assignment["slot"]
    if (room, slot) in RESERVED_FOR_HIGH_PRIORITY:
        if context["priority_level"] not in HIGH_PRIORITY_LEVELS:
            return (room + " slot " + str(slot) + " is reserved for high/urgent priority, "
                    "this request is '" + context["priority_level"] + "'")
    return ""


# Each constraint = (variables it needs, function that checks it).
CONSTRAINTS = [
    (["slot", "room"], check_room_open),
    (["slot", "room"], check_no_double_booking),
    (["room"], check_capacity),
    (["slot"], check_person_free),
    (["slot", "room"], check_reserved_slot),
]


# ----------------------------------------------------------------------
# CSP solver
# ----------------------------------------------------------------------
def find_violations(assignment, context):
    """
    Checks every constraint whose variables are already assigned.
    Returns a list of reasons for the broken ones (empty list = consistent).
    """
    reasons = []
    for needed_variables, check_function in CONSTRAINTS:
        if all(variable in assignment for variable in needed_variables):
            reason = check_function(assignment, context)
            if reason != "":
                reasons.append(reason)
    return reasons


def backtrack(assignment, domains, context, stats):
    """
    Backtracking search. Assigns the variables one by one, checks the
    constraints after each step and goes back when a constraint breaks.
    Returns a full assignment dictionary, or None if no solution exists.
    """
    if len(assignment) == len(VARIABLES):
        return dict(assignment)

    variable = VARIABLES[len(assignment)]
    for value in domains[variable]:
        assignment[variable] = value
        stats["tried"] += 1
        if len(find_violations(assignment, context)) == 0:
            solution = backtrack(assignment, domains, context, stats)
            if solution is not None:
                return solution
        del assignment[variable]
    return None


def solve_csp(domains, context):
    """
    Starts the backtracking search.
    Returns (solution or None, number of assignments tried).
    """
    stats = {"tried": 0}
    solution = backtrack({}, domains, context, stats)
    return solution, stats["tried"]


def explain_slot(slot, rooms, context):
    """
    Returns the reasons why 'slot' cannot be used in any of the given rooms.
    """
    reasons = []
    for room in rooms:
        for reason in find_violations({"slot": slot, "room": room}, context):
            if reason not in reasons:
                reasons.append(reason)
    return reasons


# ----------------------------------------------------------------------
# Main function used by the team
# ----------------------------------------------------------------------
def schedule_request(request, priority=None):
    """
    Assigns a room and a slot to a request using a CSP.
    - request : the team's request dictionary
    - priority: PRIORITY dictionary from the ANN module (or None)
    Returns the CSP dictionary. Never crashes: problems give a "rejected" result.
    """
    # Step 1: only scheduling request types use the CSP
    if not isinstance(request, dict):
        return make_csp_result("rejected", "", None, "Request must be a dictionary.")
    request_type = request.get("request_type")
    if request_type not in SCHEDULING_REQUEST_TYPES:
        return make_csp_result("rejected", "", None,
                               "CSP is only used for scheduling requests, not for '"
                               + str(request_type) + "'.")

    # Step 2: CSP must never bypass the Logic / KB gate
    logic_result = check_eligibility(request)
    if not logic_result["allowed"]:
        return make_csp_result("rejected", "", None,
                               "Not scheduled because eligibility was not proven. "
                               + logic_result["explanation"])

    # Step 3: read and validate the CSP inputs
    category = str(request.get("category", "")).strip()
    if category not in CATEGORY_TO_ROOMS:
        return make_csp_result("rejected", "", None,
                               "No rooms are defined for category '" + category + "'.")
    try:
        preferred_slot = read_preferred_slot(request)
        group_size = get_group_size(request)
    except ValueError as error:
        return make_csp_result("rejected", "", None, str(error))

    priority_level, priority_warning = get_priority_level(priority)
    rooms = CATEGORY_TO_ROOMS[category]
    context = {"name": str(request.get("name", "")), "group_size": group_size,
               "priority_level": priority_level, "bookings": BOOKINGS}
    domains = {"slot": order_slots(preferred_slot), "room": rooms}

    # Step 4: solve the CSP
    solution, tried = solve_csp(domains, context)

    # Step 5a: no solution -> explain why
    if solution is None:
        reasons = []
        for slot in ALL_SLOTS:
            for reason in explain_slot(slot, rooms, context):
                if reason not in reasons:
                    reasons.append(reason)
        return make_csp_result("rejected", "", None,
                               "No feasible assignment. " + priority_warning
                               + "Reasons: " + "; ".join(reasons) + ".")

    # Step 5b: solution found -> save the booking and explain the result
    room = solution["room"]
    slot = solution["slot"]
    BOOKINGS.append({"room": room, "slot": slot, "name": context["name"]})

    if preferred_slot is None:
        notes = "No preferred slot was given, so the earliest feasible slot was assigned."
    elif slot == preferred_slot:
        notes = "Preferred slot " + str(preferred_slot) + " is feasible."
    else:
        why = "; ".join(explain_slot(preferred_slot, rooms, context))
        notes = ("Preferred slot " + str(preferred_slot) + " was not possible (" + why
                 + "). Slot " + str(slot) + " is the nearest feasible conflict-free assignment.")
    notes = (priority_warning + notes + " Priority used: " + priority_level
             + ". Backtracking tried " + str(tried) + " partial assignments.")
    return make_csp_result("accepted", room, slot, notes)


if __name__ == "__main__":
    # Small demo. All data comes from the DEMONSTRATION DATA at the top of this file.
    high_priority = {"binary_priority": "urgent", "final_priority": "high", "confidence": 0.87}
    demo_requests = [
        ({"name": "Ali", "request_type": "Full_Service_Request", "category": "AI_Lab_Support",
          "preferred_slot": 2}, high_priority),
        ({"name": "DrKhan", "request_type": "Booking_or_Scheduling", "category": "Viva",
          "preferred_slot": 2, "group_id": "G4"}, None),
        ({"name": "Sara", "request_type": "Booking_or_Scheduling", "category": "AI_Lab_Support",
          "preferred_slot": 1}, None),
    ]
    for demo_request, demo_priority in demo_requests:
        result = schedule_request(demo_request, demo_priority)
        print(demo_request["name"], "->", result["decision"], result["assigned_room"],
              "slot", result["assigned_slot"])
        print("   ", result["notes"])