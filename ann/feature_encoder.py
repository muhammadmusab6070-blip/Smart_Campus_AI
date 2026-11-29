# Converts campus requests into numeric features for ANN
import numpy as np

# Fixed feature order in the project
FEATURE_ORDER = [
    "Role",
    "RequestType",
    "Severity",
    "TimeSensitivity",
    "CrowdLevel",
    "Distance",
    "Eligibility",
]

# Standard numeric encodings defined in the project specification
ROLE_ENCODING = {
    "student": 0,
    "instructor": 1,
    "staff": 2,
}

REQUEST_TYPE_ENCODING = {
    "AI_Lab_Support": 0,
    "Viva_Scheduling": 1,
    "Access_Request": 2,
    "Maintenance": 3,
    "Emergency_Help": 4,
}

# Maximum expected value per feature (used to scale inputs into [0.0, 1.0])
FEATURE_MAX_VALUES = np.array([2.0, 4.0, 10.0, 10.0, 10.0, 15.0, 1.0], dtype=float)

# Default estimated distance when a request does not provide one explicitly
DEFAULT_DISTANCE = 4.0


def _lookup_case_insensitive(mapping, raw_value, field_name):

    # look up a key ignoring case and extra spaces
    # raises ValueError if the value is missing or not supported

    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError(f"Field '{field_name}' must be a non-empty string.")

    cleaned_value = raw_value.strip().replace(" ", "_")
    for key, encoded_number in mapping.items():
        if key.lower() == cleaned_value.lower():
            return encoded_number

    supported = ", ".join(mapping.keys())
    raise ValueError(
        f"Invalid {field_name} '{raw_value}'. Supported values: {supported}"
    )


def _validate_range(value, field_name, min_value, max_value):
    # validates a numeric value within the allowed range otherwise raise error

    if isinstance(value, bool):
        raise ValueError(f"Field '{field_name}' must be a number, not a boolean.")

    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Field '{field_name}' must be a valid number, got '{value}'."
        ) from exc

    if numeric_value < min_value or numeric_value > max_value:
        raise ValueError(
            f"Field '{field_name}' must be between {min_value} and {max_value}, "
            f"got {numeric_value}."
        )
    return numeric_value


def _parse_eligibility(request):
    """
    Extract and convert the eligibility flag to 1 (True) or 0 (False).
    Checks 'eligibility' first, then falls back to 'eligibility_claim'.
    """
    if "eligibility" in request and request["eligibility"] is not None:
        raw_flag = request["eligibility"]
    elif "eligibility_claim" in request and request["eligibility_claim"] is not None:
        raw_flag = request["eligibility_claim"]
    else:
        return 1

    if isinstance(raw_flag, bool):
        return 1 if raw_flag else 0

    if isinstance(raw_flag, (int, float)) and raw_flag in (0, 1):
        return int(raw_flag)

    if isinstance(raw_flag, str):
        cleaned = raw_flag.strip().lower()
        if cleaned in ("true", "1", "yes"):
            return 1
        if cleaned in ("false", "0", "no"):
            return 0

    raise ValueError(
        f"Field 'eligibility' must be a boolean (True/False), got '{raw_flag}'."
    )


def encode_request(request):
    """
    Convert a structured request dictionary into the 7-element numeric feature vector
    in the fixed order: [Role, RequestType, Severity, TimeSensitivity, CrowdLevel,
    Distance, Eligibility].
    """
    if not isinstance(request, dict):
        raise TypeError("Request must be a Python dictionary.")

    # 1. Role
    role_code = _lookup_case_insensitive(
        ROLE_ENCODING, request.get("role", ""), "role"
    )

    # 2. RequestType (standard REQUEST dicts store service category under 'category',
    #    while standalone ANN examples may store it under 'request_type')
    raw_category = request.get("category")
    raw_request_type = request.get("request_type")
    if isinstance(raw_category, str) and raw_category.strip():
        service_type_value = raw_category
    else:
        service_type_value = raw_request_type or ""

    service_type_value = {"Viva": "Viva_Scheduling", "Access": "Access_Request"}.get(service_type_value, service_type_value)
    request_type_code = _lookup_case_insensitive(
        REQUEST_TYPE_ENCODING, service_type_value, "category/request_type"
    )

    # 3. Severity (1 to 10)
    severity = _validate_range(request.get("severity"), "severity", 1, 10)

    # 4. TimeSensitivity (1 to 10)
    time_sensitivity = _validate_range(
        request.get("time_sensitivity"), "time_sensitivity", 1, 10
    )

    # 5. CrowdLevel (1 to 10)
    crowd_level = _validate_range(request.get("crowd_level"), "crowd_level", 1, 10)

    # 6. Distance (optional in standard REQUEST template; defaults to DEFAULT_DISTANCE)
    raw_distance = request.get("distance")
    if raw_distance is None or raw_distance == "":
        distance = DEFAULT_DISTANCE
    else:
        distance = _validate_range(raw_distance, "distance", 0, 50)

    # 7. Eligibility (True -> 1, False -> 0)
    eligibility_code = _parse_eligibility(request)

    return [
        float(role_code),
        float(request_type_code),
        severity,
        time_sensitivity,
        crowd_level,
        distance,
        float(eligibility_code),
    ]


def normalize_features(feature_vector):
    """
    Scale a 7-element raw feature vector (or 2D batch of vectors) into [0.0, 1.0]
    so the Perceptron and MLP train reliably across features with different ranges.
    """
    features_array = np.asarray(feature_vector, dtype=float)
    if features_array.shape[-1] != len(FEATURE_ORDER):
        raise ValueError(
            f"Expected {len(FEATURE_ORDER)} features in order {FEATURE_ORDER}, "
            f"got {features_array.shape[-1]}."
        )

    normalized = features_array / FEATURE_MAX_VALUES
    return np.clip(normalized, 0.0, 1.0)