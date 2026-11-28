from input.preprocessing import (
    preprocess_request,
    is_error_result,
    find_canonical,
    REQUEST_TYPES,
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
    questions = {
        "category": "Category (" + ", ".join(CATEGORIES) + ")",
        "current_location": "Current location (" + ", ".join(LOCATIONS) + ")",
        "destination": "Destination (" + ", ".join(LOCATIONS) + ")",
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


def collect_request():
    raw = {}
    raw["name"] = input("Name (e.g. Ali): ").strip()
    raw["role"] = input("Role (student / instructor / staff): ").strip()

    print("Request types:")
    number = 1
    for type_name in REQUEST_TYPES:
        print("  " + str(number) + ". " + type_name)
        number = number + 1

    choice = input("Choose request type (1-5 or name): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(REQUEST_TYPES):
        choice = REQUEST_TYPES[int(choice) - 1]
    raw["request_type"] = choice

    request_type = find_canonical(choice, REQUEST_TYPES)
    if request_type is None:
        return raw

    required_list = REQUIRED_FIELDS[request_type]
    for field_name in required_list + OPTIONAL_FIELDS[request_type]:
        required = field_name in required_list
        raw[field_name] = input(make_question(field_name, required)).strip()
    return raw


def get_valid_request_from_user():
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