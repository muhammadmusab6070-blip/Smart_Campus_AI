"""Run the Smart Campus service desk from the CLI or a Python caller."""

from shutil import get_terminal_size
from textwrap import fill

from ann.priority_model import predict_priority
from core.request_router import select_pipeline
from core.response_generator import build_validation_error_response
from core.response_generator import generate_response
from csp.scheduler import schedule_request
from input.input_handler import collect_request
from input.preprocessing import preprocess_request
from input.preprocessing import is_error_result
from logic.eligibility import check_eligibility
from search.algorithms import find_route


def run_pipeline(request, ann_trace=None):
    """Validate a request and optionally collect ANN visualization data."""

    if ann_trace is not None:
        ann_trace.clear()

    request = preprocess_request(request)

    if is_error_result(request):
        return build_validation_error_response(request)

    router = select_pipeline(request)

    results = {
        "router": router
    }

    # ANN Priority Prediction
    if router["needs_ann"]:
        results["priority"] = predict_priority(
            request,
            trace=ann_trace
        )

    # Logic and Eligibility Checking
    if router["needs_logic"]:
        results["logic"] = check_eligibility(request)

        if not results["logic"].get("allowed"):
            return generate_response(request, results)

    destination = request["destination"]

    # CSP Scheduling
    if router["needs_csp"]:

        priority = results.get("priority")

        assignment = schedule_request(
            request,
            priority
        )

        results["csp"] = assignment

        if assignment["decision"] != "accepted":
            return generate_response(request, results)

        destination = assignment["destination"]

    # Search and Navigation
    if router["needs_search"]:

        current_location = request["current_location"]

        results["search"] = find_route(
            current_location,
            destination
        )

    return generate_response(request, results)


def main():
    """Handle requests until the user chooses to finish."""

    try:

        while True:

            request = collect_request()
            result = run_pipeline(request)

            if result["request_id"] or result["decision"] != "error":

                print("\nRequest summary")
                print("---------------")

                if result["request_id"]:
                    print(f"Request ID: {result['request_id']}")

                print(f"Decision:   {result['decision'].upper()}")

            terminal_width = get_terminal_size().columns
            width = min(80, terminal_width)

            lines = result["message"].splitlines()

            for index, line in enumerate(lines):

                if index == 0 or result["decision"] != "error":
                    print()

                formatted_line = fill(
                    line,
                    width=width,
                    subsequent_indent="  "
                )

                print(formatted_line)

            while True:

                answer = input(
                    "\nSubmit another request? (y/n): "
                )

                answer = answer.strip().lower()

                if answer in ("n", "no"):
                    return

                if answer in ("y", "yes"):
                    break

                print("Please enter yes or no.")

    except (EOFError, KeyboardInterrupt):
        print("\nInput cancelled.")


if __name__ == "__main__":
    main()