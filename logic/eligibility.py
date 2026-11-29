"""
logic/eligibility.py
Owner: Javeria (Logic / Knowledge Base module)

Connects the team's request dictionary to the knowledge base.
Main function for the team:  check_eligibility(request)  ->  LOGIC dictionary

LOGIC dictionary keys:
  allowed      True only when the request is explicitly PROVEN allowed
  entailed     True when the query follows from the knowledge base
  explanation  one readable text explaining the decision (includes the
               proof steps when the request is proven)

Policy: only requests that are explicitly proven allowed continue to CSP.
"Not proven" is treated as denied, but it is reported as "not proven",
not as "proven false".
"""

from logic.knowledge_base import build_knowledge_base, ask

# DEMONSTRATION ASSUMPTION: which logic question belongs to which category.
# {name} is replaced by the user's name. Change this table if the team
# agrees on different categories or rules.
CATEGORY_TO_QUERY = {
    "AI_Lab_Support": "UsesLab({name}, Lab1)",
    "Viva": "Eligible({name}, AI)",
    "Access": "UsesLab({name}, Lab1)",
    "Maintenance": "CanRequestMaintenance({name})",
}


def build_query_from_request(request):
    """
    Creates the logic query text for Booking / Urgent / Full service requests
    from the user's name and the request category.
    Raises ValueError if name or category is missing or not supported.
    """
    name = str(request.get("name", "")).strip()
    category = str(request.get("category", "")).strip()

    if name == "":
        raise ValueError("Name is missing, so eligibility cannot be checked.")
    for bad_character in "(),?":
        if bad_character in name:
            raise ValueError("Name contains the illegal character " + bad_character)
    if category not in CATEGORY_TO_QUERY:
        raise ValueError("Unknown category '" + category + "'. Known: "
                         + ", ".join(sorted(CATEGORY_TO_QUERY)))

    return CATEGORY_TO_QUERY[category].format(name=name)


def make_logic_result(status, entailed, query, proof_steps, message):
    """
    Builds the final LOGIC dictionary from the knowledge-base answer.
    """
    allowed = (status == "proven")

    if status == "proven":
        explanation = "Allowed. " + message + " Proof: " + " -> ".join(proof_steps)
    elif status == "not_proven":
        explanation = ("Denied (not proven). " + message
                       + " Only explicitly proven requests may continue.")
    elif status == "proven_false":
        explanation = "Denied. " + message
    else:
        explanation = "Denied. " + message

    return {"status": status, "allowed": allowed, "entailed": entailed, "explanation": explanation}


def check_eligibility(request, knowledge_base=None):
    """
    Checks whether a request is allowed according to the knowledge base.
    - Eligibility_Check: uses request["query"], e.g. "UsesLab(DrKhan, Lab1)"
    - other types: builds the query from request["name"] and request["category"]
    Never crashes: any problem returns allowed=False with an explanation.
    """
    if not isinstance(request, dict):
        return make_logic_result("invalid_query", False, "", [],
                                 "Request must be a dictionary.")

    try:
        if request.get("request_type") == "Eligibility_Check":
            query_text = request.get("query", "")
        else:
            query_text = build_query_from_request(request)
    except ValueError as error:
        return make_logic_result("invalid_query", False, "", [], str(error))

    if knowledge_base is None:
        knowledge_base = build_knowledge_base()

    answer = ask(knowledge_base, query_text)
    return make_logic_result(answer["status"], answer["entailed"], answer["query"],
                             answer["proof_steps"], answer["message"])


if __name__ == "__main__":
    # Small demo. Results come from the DEMO knowledge base in knowledge_base.py.
    demo_requests = [
        {"name": "DrKhan", "request_type": "Eligibility_Check", "query": "UsesLab(DrKhan, Lab1)"},
        {"name": "Ali", "request_type": "Full_Service_Request", "category": "AI_Lab_Support"},
        {"name": "Sara", "request_type": "Booking_or_Scheduling", "category": "AI_Lab_Support"},
        {"name": "Hamza", "request_type": "Booking_or_Scheduling", "category": "AI_Lab_Support"},
    ]
    for demo_request in demo_requests:
        result = check_eligibility(demo_request)
        print(demo_request["name"], "-> allowed =", result["allowed"])
        print("   ", result["explanation"])