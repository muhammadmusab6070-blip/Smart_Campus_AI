def is_bad(module_output):
    """Check whether a module reported an error or returned invalid output."""
    if not isinstance(module_output, dict):
        return True
    return module_output.get("error") is True


def make_final(request_id, decision, message):
    """Initialize the shared response structure."""
    return {
        "request_id": request_id,
        "decision": decision,
        "priority": {},
        "eligibility": {},
        "assignment": {},
        "route": {},
        "message": message,
    }


def build_validation_error_response(error_result):
    """Format field corrections for a request that failed validation."""
    message = "Please check your entries."
    if isinstance(error_result, dict):
        details = error_result.get("errors", [])
        if len(details) > 0:
            message += "\n" + "\n".join(details)
    return make_final("", "error", message)


def generate_response(request, results):
    """Combine the executed stages into one decision and explanation."""
    try:
        if not isinstance(request, dict) or not isinstance(results, dict):
            return make_final("", "error", "Cannot build a response: invalid request or results.")

        request_id = request.get("request_id", "")
        router = results.get("router", {})
        if isinstance(router, dict) and router.get("error") is True:
            return make_final(request_id, "error",
                              "Request could not be routed. " + str(router.get("message", "")))

        final = make_final(request_id, "accepted", "")
        parts = []
        rejected = False

        if "priority" in results:
            priority = results["priority"]
            if is_bad(priority):
                parts.append("Priority could not be predicted.")
            else:
                final["priority"] = priority
                parts.append("Priority: " + str(priority.get("final_priority", "unknown"))
                             + " (confidence " + str(priority.get("confidence", "?")) + ").")

        if "logic" in results:
            logic = results["logic"]
            if is_bad(logic):
                parts.append("Eligibility could not be checked, so the request was stopped.")
                rejected = True
            else:
                final["eligibility"] = logic
                explanation = str(logic.get("explanation", ""))
                if logic.get("allowed") is True:
                    parts.append("Eligibility: allowed. " + explanation)
                else:
                    parts.append("Eligibility: denied. " + explanation)
                    rejected = True

        if not rejected and "csp" in results:
            csp = results["csp"]
            if is_bad(csp):
                parts.append("Scheduling failed, so no room or slot was assigned.")
                rejected = True
            elif csp.get("decision") != "accepted":
                final["assignment"] = {"decision": csp.get("decision", "rejected"),
                                       "notes": csp.get("notes", "")}
                parts.append("No feasible assignment. " + str(csp.get("notes", "")))
                rejected = True
            else:
                final["assignment"] = {
                    "room": csp.get("assigned_room", ""),
                    "slot": csp.get("assigned_slot", ""),
                    "destination": csp.get("destination", ""),
                    "notes": csp.get("notes", ""),
                }
                parts.append("Assigned room " + str(csp.get("assigned_room", ""))
                             + " at slot " + str(csp.get("assigned_slot", "")) + ".")

        if not rejected and "search" in results:
            search = results["search"]
            if is_bad(search) or not search.get("path"):
                parts.append("No route could be found.")
                rejected = True
            else:
                final["route"] = search
                parts.append("Route (" + str(search.get("algorithm_used", "unknown")) + "): "
                             + " -> ".join(search["path"])
                             + ", cost " + str(search.get("cost", "?")) + ".")

        if rejected:
            final["decision"] = "rejected"
        else:
            keys_for_module = {"ANN": "priority", "Logic_KB": "logic",
                               "CSP": "csp", "Search": "search"}
            pipeline = []
            if isinstance(router, dict):
                pipeline = router.get("selected_pipeline", [])
            for module_name in pipeline:
                key = keys_for_module.get(module_name, "")
                if key not in results:
                    parts.append("Missing output from module " + module_name + ".")
                    final["decision"] = "error"

        if request.get("request_type") == "Navigation_Only" and final["decision"] == "accepted":
            final["decision"] = "completed"
        if request.get("request_type") == "Eligibility_Check":
            status = final["eligibility"].get("status")
            if status in ("proven", "not_proven", "proven_false"):
                final["decision"] = "answered"
            elif status in ("invalid_query", "inconsistent"):
                final["decision"] = "error"

        final["message"] = "\n".join(parts)
        if final["message"] == "":
            final["message"] = "No module output was available."
            final["decision"] = "error"
        return final

    except Exception as problem:
        return make_final("", "error", "Unexpected error while building response: " + str(problem))
