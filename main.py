"""Run the Smart Campus service desk from the CLI or a Python caller."""

from shutil import get_terminal_size
from textwrap import fill

from ann.priority_model import predict_priority
from core.request_router import select_pipeline
from core.response_generator import build_validation_error_response, generate_response
from csp.scheduler import schedule_request
from input.input_handler import collect_request
from input.preprocessing import preprocess_request, is_error_result
from logic.eligibility import check_eligibility
from search.algorithms import find_route


def run_pipeline(request):
    """Validate one raw request and return its combined service decision."""
    request = preprocess_request(request)
    if is_error_result(request):
        return build_validation_error_response(request)

    router = select_pipeline(request)
    results = {"router": router}

    if router["needs_ann"]:
        results["priority"] = predict_priority(request)
    if router["needs_logic"]:
        results["logic"] = check_eligibility(request)
        if not results["logic"].get("allowed"):
            return generate_response(request, results)

    destination = request["destination"]
    if router["needs_csp"]:
        assignment = schedule_request(request, results.get("priority"))
        results["csp"] = assignment
        if assignment["decision"] != "accepted":
            return generate_response(request, results)
        destination = assignment["destination"]

    if router["needs_search"]:
        results["search"] = find_route(request["current_location"], destination)
    return generate_response(request, results)


def main():
    """Handle requests until the user chooses to finish."""
    try:
        while True:
            result = run_pipeline(collect_request())
            if result["request_id"] or result["decision"] != "error":
                print("\nRequest summary")
                print("---------------")
                if result["request_id"]:
                    print(f"Request ID: {result['request_id']}")
                print(f"Decision:   {result['decision'].upper()}")
            width = min(80, get_terminal_size().columns)
            for index, line in enumerate(result["message"].splitlines()):
                if index == 0 or result["decision"] != "error":
                    print()
                print(fill(line, width=width, subsequent_indent="  "))

            while True:
                answer = input("\nSubmit another request? (y/n): ").strip().lower()
                if answer in ("n", "no"):
                    return
                if answer in ("y", "yes"):
                    break
                print("Please enter yes or no.")
    except (EOFError, KeyboardInterrupt):
        print("\nInput cancelled.")


if __name__ == "__main__":
    main()
