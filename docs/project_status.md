# Initial project review before integration

This historical review predates integration. See the README and the submission report for the current implementation.

**29 November 2026 · Local working tree**

The team has implemented and tested each major service-desk component. The main remaining development task is to connect them. The working copy of `main.py` is empty, so the documented launch command cannot collect a request or deliver a decision. The README progress table understates the module work, while its usage example describes an experience the current entry point cannot provide.

## What is done

| Area | Implemented capability | Evidence |
|---|---|---|
| Input | A structured CLI form and preprocessing for five request types, including normalization, required fields, and range checks | `input/`, `tests/test_input.py` |
| Routing | Selects the ordered modules for each type and adds navigation to bookings and urgent requests when a current location is supplied | `core/request_router.py`, `tests/test_router.py` |
| Priority prediction | Seven-feature encoding, a binary Perceptron, and a four-class MLP with reproducible training and evaluation | `ann/`, `tests/test_ann.py` |
| Eligibility | Evaluates requests against knowledge-base facts and rules and explains the outcome | `logic/`, `tests/test_logic.py` |
| Scheduling | Uses backtracking to assign rooms and slots, checks booking conflicts and priority reservations, and explains alternative assignments. New bookings are held in process memory | `csp/scheduler.py`, `tests/test_csp.py` |
| Navigation | Implements BFS, UCS, and A* for routing, with six further algorithms for comparison | `search/`, `tests/test_search.py` |
| Final response | Assembles module results into a decision and message, including validation, eligibility, scheduling, and routing failures | `core/response_generator.py`, `tests/test_response.py` |
| Documentation | Architecture, request pipelines, module ownership, example data, and several module demo screenshots are present | `README.md`, `docs/` |

## Verification

From the repository root, `.\.venv\Scripts\python.exe -m unittest discover tests` ran **71 tests, all passing**. They cover seven module areas. There is no test that submits a request through the shared application entry point. The system Python lacked NumPy, so use the project environment to reproduce the result.

Running `.\.venv\Scripts\python.exe -m ann.priority_model` trained both models on 48 records and evaluated them on the remaining 12. Each correctly classified all 12 for its own prediction task. This measures performance on one small, fixed split. The report should include those sample counts alongside the accuracy.

## What needs to be done

| Order | Work | Completion check |
|---|---|---|
| 1 | Reconcile service categories. The README promises `Viva_Scheduling`, `Access_Request`, and `Emergency_Help`. Preprocessing accepts `Viva` and `Access` and rejects all three documented names. Logic and CSP also use the shorter names. | Agree on the supported services, align the CLI, validation, rules, room mappings, and README, and test each advertised category through the application. |
| 2 | Implement the shared `run_pipeline(request)` and CLI in `main.py`. Preprocess, select the pipeline, and call its modules in order. Pass ANN priority to scheduling. For a scheduled visit, route to the assigned destination. | Running `python main.py` collects a request and displays one final decision. A denied request stops before scheduling and creates no booking. |
| 3 | Add end-to-end tests through the shared function. Cover all five request types, optional navigation, and a rejection. Include an unavailable schedule and a route failure so the final message reflects what actually happened. | The complete suite passes and asserts decisions, assignments, and routes across module boundaries. |
| 4 | Refresh the README tracker and capture an integrated CLI run. Review function comments and error handling against the course checklist. | A teammate can follow the documented setup and reproduce a successful request and an explained rejection. |
| 5 | Prepare the course submission. The repository contains screenshots, but no final Word report, PDF export, or named submission ZIP was found. | Include the required overview, AI concepts, code excerpts, screenshots, completed modules, and run sequence. Package the source as `24F-3036_24F-3041_24F-3116_Project.zip` and have one group member confirm Classroom submission. External submission status was not verified. |

The proposed Streamlit interface is an optional bonus. It can reuse the shared pipeline once the CLI and integration tests pass.
