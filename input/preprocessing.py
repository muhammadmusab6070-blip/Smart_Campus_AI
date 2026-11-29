import uuid

from logic.knowledge_base import get_default_facts

VALID_ROLES = ["student", "instructor", "staff"]

REQUEST_TYPES = [
    "Navigation_Only",
    "Eligibility_Check",
    "Booking_or_Scheduling",
    "Urgent_Service_Request",
    "Full_Service_Request",
]

CATEGORIES = ["AI_Lab_Support", "Viva", "Access", "Maintenance"]

LOCATIONS = [
    "Main_Gate", "Admin_Block", "Student_Services", "Exam_Hall",
    "Seminar_Room", "Parking", "Library", "AI_Lab", "Bus_Stop",
    "Medical_Center", "Cafeteria", "Science_Block", "Hostel",
]

ROLE_FACTS = {"Student": "student", "Teaches": "instructor", "Staff": "staff"}
KNOWN_ROLES = {fact[1]: ROLE_FACTS[fact[0]] for fact in get_default_facts() if fact[0] in ROLE_FACTS}
KNOWN_USERS = list(KNOWN_ROLES)

# Slots 1-4 match Javeria's CSP scheduler
MIN_SLOT = 1
MAX_SLOT = 4
MIN_SCORE = 1
MAX_SCORE = 10

REQUIRED_FIELDS = {
    "Navigation_Only": ["current_location", "destination"],
    "Eligibility_Check": ["query"],
    "Booking_or_Scheduling": ["category", "preferred_slot"],
    "Urgent_Service_Request": ["category", "current_location", "severity",
                               "time_sensitivity", "crowd_level"],
    "Full_Service_Request": ["category", "current_location", "preferred_slot",
                             "severity", "time_sensitivity", "crowd_level"],
}

OPTIONAL_FIELDS = {
    "Navigation_Only": [],
    "Eligibility_Check": [],
    "Booking_or_Scheduling": ["group_id", "current_location"],
    "Urgent_Service_Request": ["preferred_slot"],
    "Full_Service_Request": ["description_note"],
}


def make_key(text):
    # Text ko lowercase karta hai aur spaces/underscore/hyphen/dot hata deta hai
    text = str(text).strip().lower()
    for character in [" ", "_", "-", "."]:
        text = text.replace(character, "")
    return text


def find_canonical(text, allowed_values):
    # Text ko official spelling se match karta hai, na mile to None
    if text is None:
        return None
    key = make_key(text)
    if key == "":
        return None
    for value in allowed_values:
        if make_key(value) == key:
            return value
    return None


def get_text(raw, field_name):
    # Raw dictionary se ek field ko saaf text bana kar deta hai
    value = raw.get(field_name)
    if value is None:
        return ""
    return str(value).strip()


def make_error(errors):
    # Validation fail hone par error dictionary banata hai
    return {
        "error": True,
        "errors": errors,
        "message": "Validation failed: " + " | ".join(errors),
    }


def is_error_result(result):
    # True deta hai agar result error dictionary hai
    return isinstance(result, dict) and result.get("error") is True


def read_choice(raw, field_name, required, errors, allowed_values):
    # Ek field ko allowed list se match karta hai (location ya category)
    text = get_text(raw, field_name)
    if text == "":
        if required:
            errors.append(field_name + " is required.")
        return ""
    if field_name == "category":
        text = {"vivascheduling": "Viva", "accessrequest": "Access"}.get(make_key(text), text)
    value = find_canonical(text, allowed_values)
    if value is None:
        errors.append("Unknown " + field_name + " '" + text + "'. Allowed: " + ", ".join(allowed_values))
        return ""
    return value


def read_number(raw, field_name, required, errors, low, high):
    # Number field padhta hai aur range check karta hai, khali optional ho to 0
    text = get_text(raw, field_name)
    label = field_name.replace("_", " ").capitalize()
    hint = f"choose a slot from {low} to {high}" if field_name == "preferred_slot" else f"use a whole number from {low} to {high}"
    if text == "":
        if required:
            errors.append(f"{label}: {hint}.")
        return 0
    try:
        number = int(text)
    except ValueError:
        errors.append(f"{label}: {hint}.")
        return 0
    if number < low or number > high:
        errors.append(f"{label}: {hint}.")
        return 0
    return number


def preprocess_request(raw):
    # Raw request ko validate aur normalize karke canonical REQUEST ya error deta hai
    try:
        if not isinstance(raw, dict):
            return make_error(["Request must be a dictionary."])

        errors = []

        request_type = find_canonical(raw.get("request_type"), REQUEST_TYPES)
        if request_type is None:
            return make_error(["Unknown request_type. Allowed: " + ", ".join(REQUEST_TYPES)])

        role = find_canonical(get_text(raw, "role"), VALID_ROLES)
        if role is None:
            errors.append("Unknown role. Allowed: " + ", ".join(VALID_ROLES))
            role = ""

        name = get_text(raw, "name")
        if name == "":
            errors.append("name is required.")
        elif request_type != "Navigation_Only":
            known_name = find_canonical(name, KNOWN_USERS)
            if known_name is None:
                errors.append("Name '" + name + "' is not in the Knowledge Base. Allowed: "
                              + ", ".join(KNOWN_USERS))
            else:
                name = known_name
                if role and role != KNOWN_ROLES[name]:
                    errors.append(f"{name} is registered as {KNOWN_ROLES[name]}. Please check the role.")

        claim_text = get_text(raw, "eligibility_claim").lower()
        eligibility_claim = claim_text in ["yes", "y", "true", "1"]

        request = {
            "request_id": "REQ" + uuid.uuid4().hex[:6].upper(),
            "name": name,
            "role": role,
            "request_type": request_type,
            "category": "",
            "current_location": "",
            "destination": "",
            "preferred_slot": None,
            "severity": 0,
            "time_sensitivity": 0,
            "crowd_level": 0,
            "group_id": "",
            "query": "",
            "eligibility_claim": eligibility_claim,
            "description_note": "",
        }

        if request_type in ("Urgent_Service_Request", "Full_Service_Request"):
            if claim_text not in ("", "yes", "y", "true", "1", "no", "n", "false", "0"):
                errors.append("Eligibility claim: choose yes or no.")
            if get_text(raw, "distance"):
                request["distance"] = read_number(raw, "distance", True, errors, 0, 15)
        if request_type == "Urgent_Service_Request":
            directions = get_text(raw, "wants_directions").lower()
            if directions not in ("", "true", "false", "yes", "no", "y", "n", "1", "0"):
                errors.append("Directions: choose yes or no.")
            request["wants_directions"] = directions not in ("false", "no", "n", "0")

        required_list = REQUIRED_FIELDS[request_type]
        all_fields = required_list + OPTIONAL_FIELDS[request_type]

        for field_name in all_fields:
            required = field_name in required_list
            if field_name == "current_location" or field_name == "destination":
                request[field_name] = read_choice(raw, field_name, required, errors, LOCATIONS)
            elif field_name == "category":
                request[field_name] = read_choice(raw, field_name, required, errors, CATEGORIES)
            elif field_name == "preferred_slot":
                slot_value = read_number(raw, field_name, required, errors, MIN_SLOT, MAX_SLOT)
                if slot_value == 0:
                    slot_value = None
                request[field_name] = slot_value
            elif field_name in ["severity", "time_sensitivity", "crowd_level"]:
                request[field_name] = read_number(raw, field_name, required, errors, MIN_SCORE, MAX_SCORE)
            else:
                text = get_text(raw, field_name)
                if text == "" and required:
                    errors.append(field_name + " is required.")
                if field_name == "group_id":
                    text = text.upper()
                request[field_name] = text

        if len(errors) > 0:
            return make_error(errors)
        return request

    except Exception as problem:
        return make_error(["Unexpected error: " + str(problem)])
