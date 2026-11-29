from input.preprocessing import (
    preprocess_request,
    is_error_result,
    find_canonical,
    REQUEST_TYPES,
    VALID_ROLES,
    KNOWN_ROLES,
    read_number,
    CATEGORIES,
    LOCATIONS,
    REQUIRED_FIELDS,
    OPTIONAL_FIELDS,
    MIN_SLOT,
    MAX_SLOT,
    MIN_SCORE,
    MAX_SCORE,
)


def make_question(field_name, required):
    """Build a field prompt with its range and optional status."""
    questions = {
        "preferred_slot": "Preferred slot (" + str(MIN_SLOT) + "-" + str(MAX_SLOT) + ")",
        "severity": "Severity (" + str(MIN_SCORE) + "-" + str(MAX_SCORE) + ")",
        "time_sensitivity": "Time sensitivity (" + str(MIN_SCORE) + "-" + str(MAX_SCORE) + ")",
        "crowd_level": "Crowd level (" + str(MIN_SCORE) + "-" + str(MAX_SCORE) + ")",
        "group_id": "Group id (G1-G6)",
        "query": "Query like Predicate(arg1, arg2), e.g. UsesLab(DrKhan, Lab1) or Eligible(Ali, AI)",
        "description_note": "Short note",
    }
    text = questions.get(field_name, field_name)
    if not required:
        text = text + " [optional, press Enter to skip]"
    return text + ": "


def choose_option(label, options, required=True, aliases=None):
    """Read a numbered or named choice and retry this field after a typo."""
    print(f"\n{label}")
    numbered = {str(i): option for i, option in enumerate(options, 1)}
    for number, option in numbered.items():
        print(f"  {number:>2}. {option.replace('_', ' ')}")
    prompt = f"Enter 1-{len(options)} or a name"
    if not required:
        prompt += ", or press Enter to skip"
    while True:
        answer = input(prompt + ": ").strip()
        if not answer and not required:
            return ""
        choice = numbered.get(answer) or find_canonical(answer, options)
        if not choice and aliases:
            choice = aliases.get(find_canonical(answer, aliases))
        if choice:
            return choice
        print("Please choose one of the listed options.")


def numeric_input(field, required, low, high, prompt):
    """Retry a single numeric field using the shared validation rules."""
    while True:
        value = input(prompt).strip()
        errors = []
        read_number({field: value}, field, required, errors, low, high)
        if not errors:
            return value
        print(errors[0])


def collect_request():
    """Collect only the fields needed for the selected service."""
    raw = {}
    raw["name"] = input("Name (e.g. Ali): ").strip()
    raw["role"] = choose_option("Role", VALID_ROLES)

    request_type = choose_option("Request type", REQUEST_TYPES)
    raw["request_type"] = request_type

    known = find_canonical(raw["name"], KNOWN_ROLES)
    if known and request_type != "Navigation_Only":
        while raw["role"] != KNOWN_ROLES[known]:
            print(f"{known} is registered as {KNOWN_ROLES[known]}. Please check the role.")
            raw["role"] = choose_option("Role", VALID_ROLES)

    required_list = REQUIRED_FIELDS[request_type]
    for field_name in required_list + OPTIONAL_FIELDS[request_type]:
        required = field_name in required_list
        if field_name == "category":
            raw[field_name] = choose_option("Category", CATEGORIES, required,
                                            {"Viva_Scheduling": "Viva", "Access_Request": "Access"})
        elif field_name in ("current_location", "destination"):
            label = field_name.replace("_", " ").capitalize()
            raw[field_name] = choose_option(label, LOCATIONS, required)
        elif field_name in ("preferred_slot", "severity", "time_sensitivity", "crowd_level"):
            low, high = (MIN_SLOT, MAX_SLOT) if field_name == "preferred_slot" else (MIN_SCORE, MAX_SCORE)
            raw[field_name] = numeric_input(field_name, required, low, high, make_question(field_name, required))
        else:
            raw[field_name] = input(make_question(field_name, required)).strip()
    if request_type in ("Urgent_Service_Request", "Full_Service_Request"):
        raw["distance"] = numeric_input("distance", False, 0, 15,
                                       "Estimated travel cost to service area (0-15, Enter for 4): ")
        raw["eligibility_claim"] = choose_option("Do you believe you are eligible?", ["yes", "no"])
    if request_type == "Urgent_Service_Request":
        raw["wants_directions"] = choose_option("Directions to the assigned room?", ["yes", "no"])
    return raw


def get_valid_request_from_user():
    """Collect and validate requests until one succeeds or input ends."""
    while True:
        try:
            raw = collect_request()
        except (KeyboardInterrupt, EOFError):
            print("\nInput cancelled.")
            return None

        result = preprocess_request(raw)
        if not is_error_result(result):
            return result

        print("\nYour request has problems:")
        for error_text in result["errors"]:
            print("  - " + error_text)
        print("Please try again.\n")


if __name__ == "__main__":
    final_request = get_valid_request_from_user()
    print("\nCanonical request:")
    print(final_request)
