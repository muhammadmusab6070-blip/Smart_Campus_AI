BASE_PIPELINES = {
    "Navigation_Only": ["Search"],
    "Eligibility_Check": ["Logic_KB"],
    "Booking_or_Scheduling": ["Logic_KB", "CSP"],
    "Urgent_Service_Request": ["ANN", "Logic_KB", "CSP"],
    "Full_Service_Request": ["ANN", "Logic_KB", "CSP", "Search"],
}

OPTIONAL_SEARCH_TYPES = ["Booking_or_Scheduling", "Urgent_Service_Request"]


def build_router_error(request_id, message):
    return {
        "error": True,
        "request_id": request_id,
        "selected_pipeline": [],
        "needs_ann": False,
        "needs_logic": False,
        "needs_csp": False,
        "needs_search": False,
        "message": message,
    }


def is_router_error(router_result):
    return isinstance(router_result, dict) and router_result.get("error") is True


def select_pipeline(request):
    try:
        if not isinstance(request, dict):
            return build_router_error("", "Request must be a dictionary.")

        request_id = request.get("request_id", "")
        request_type = request.get("request_type", "")

        if request_type not in BASE_PIPELINES:
            return build_router_error(
                request_id,
                "Unsupported request type '" + str(request_type)
                + "'. Supported types: " + ", ".join(BASE_PIPELINES.keys()))

        pipeline = list(BASE_PIPELINES[request_type])

        current_location = str(request.get("current_location", "")).strip()
        if request_type in OPTIONAL_SEARCH_TYPES and current_location != "":
            pipeline.append("Search")

        return {
            "request_id": request_id,
            "selected_pipeline": pipeline,
            "needs_ann": "ANN" in pipeline,
            "needs_logic": "Logic_KB" in pipeline,
            "needs_csp": "CSP" in pipeline,
            "needs_search": "Search" in pipeline,
        }

    except Exception as problem:
        return build_router_error("", "Unexpected routing error: " + str(problem))