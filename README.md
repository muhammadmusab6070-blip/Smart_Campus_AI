<div align="center">

# 🎓 Smart Campus AI
### Decision Support and Automation System

*One smart service desk for the whole campus: routing, rules, scheduling and priority prediction in a single connected pipeline.*

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Course](https://img.shields.io/badge/Course-AL2002%20AI%20Lab-blueviolet)
![Semester](https://img.shields.io/badge/Fall-2026-orange)
![Section](https://img.shields.io/badge/Section-5B-green)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

**National University of Computing & Emerging Sciences (FAST-NUCES)**
Department of Software Engineering

</div>

---

## 📑 Table of Contents

1. [Overview](#-overview)
2. [Key Features](#-key-features)
3. [System Architecture](#-system-architecture)
4. [Request Types and Pipelines](#-request-types-and-pipelines)
5. [Modules](#-modules)
6. [Project Structure](#-project-structure)
7. [Getting Started](#-getting-started)
8. [Usage](#-usage)
9. [Data Contracts](#-data-contracts)
10. [Team and Ownership](#-team-and-ownership)
11. [Git Workflow](#-git-workflow)
12. [Testing](#-testing)
13. [Progress Tracker](#-progress-tracker)
14. [Submission Checklist](#-submission-checklist)

---

## 🌟 Overview

Smart Campus AI is a semester capstone project for **AL2002 – Artificial Intelligence Lab**. It models a realistic university service desk where students, instructors and staff submit **structured requests**, and the system decides which AI modules to run, in what order, and returns **one final, explainable response**.

The project combines **classical AI** (Search, Logic / Knowledge Base, Constraint Satisfaction) with **modern AI** (Artificial Neural Networks) inside one modular platform instead of isolated algorithm demos.

> **Core design rule:** the request type decides the pipeline. Not every request uses every module.

---

## ✨ Key Features

- 🧾 **Structured CLI request form** with validation and normalization
- 🧭 **Request Router** that selects the correct module pipeline per request type
- 🧠 **ANN priority prediction** using a Perceptron (binary baseline) and an MLP (final multiclass model)
- 📚 **Logic / Knowledge Base** for eligibility, authorization and entailment with explanations
- 🗓️ **CSP Scheduler** that assigns rooms and slots without conflicts
- 🗺️ **Search and Navigation** with BFS, A\* and UCS as operational algorithms, plus DFS, DLS, IDS, Bidirectional BFS, Greedy Best-First and RBFS for comparison
- 💬 **Final Response Layer** that combines outputs from the executed modules only
- 🚫 **Graceful rejection** at preprocessing, logic, CSP or search stages

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[User Request - CLI Form] --> B[Input and Preprocessing]
    B --> C[Request Router]
    C -->|needs ANN| D[ANN Priority Module]
    C -->|needs Logic| E[Logic / Knowledge Base]
    D --> E
    E --> F{Eligible / Allowed?}
    F -->|No| R[Rejected + Explanation]
    F -->|Yes| G[CSP Scheduler]
    G --> H[Search and Navigation]
    H --> I[Final Response Layer]
    R --> I
```

### Separation of responsibilities

| Responsibility | Module |
|---|---|
| User intent | User input |
| Control flow | Request Router |
| Priority estimation | ANN |
| Permission and rules | Logic / KB |
| Allocation | CSP |
| Navigation | Search |
| Communication | Final Response |

> ⚠️ **Important:** the ANN predicts **priority only**. It never grants permission and never replaces logic-based validation. CSP never runs before Logic / KB approves the request.

---

## 🔀 Request Types and Pipelines

| Request Type | Pipeline |
|---|---|
| `Navigation_Only` | Search |
| `Eligibility_Check` | Logic_KB |
| `Booking_or_Scheduling` | Logic_KB → CSP → *(optional Search)* |
| `Urgent_Service_Request` | ANN → Logic_KB → CSP → *(optional Search)* |
| `Full_Service_Request` | ANN → Logic_KB → CSP → Search |

Every request passes through **Preprocessing** first and ends at the **Final Response** layer.

---

## 🧩 Modules

### 1. Input and Preprocessing
Collects fields one by one through a structured CLI form, validates them (slot range, severity range, known locations, valid request type), normalizes names (for example `ai lab` → `AI_Lab`), and builds the standard request object.

### 2. Request Router
Reads `request_type` and returns the ordered pipeline with flags: `needs_ann`, `needs_logic`, `needs_csp`, `needs_search`. It directs the request but never solves it.

### 3. ANN Priority Module
| Model | Purpose | Output |
|---|---|---|
| Perceptron | Binary baseline | `urgent` / `not_urgent` |
| MLP | Final operational model | `low` / `normal` / `high` / `urgent` |

The MLP priority is used for scheduling. The Perceptron is used for comparison and demonstration.

### 4. Logic / Knowledge Base
Rule-based reasoning engine that checks eligibility, role authorization and entailment, and returns an explanation. It acts as the **gatekeeper** before CSP.

### 5. CSP Scheduler
Assigns slot and room under constraints (no double booking, availability, eligibility prerequisites) using real constraint solving, and explains alternatives when the preferred slot is unavailable.

### 6. Search and Navigation

| Graph type | Algorithm used |
|---|---|
| Unweighted | BFS |
| Weighted with heuristic | A\* |
| Weighted without heuristic | UCS |

Comparison algorithms for demo and report: DFS, DLS, IDS, Bidirectional BFS, Greedy Best-First Search, RBFS.

### 7. Final Response Layer
Combines priority, eligibility, assignment, route and a readable message into one answer, and handles rejection and failure cases.

---

## 📁 Project Structure

```text
Smart_Campus_AI/
├── main.py                  # Shared entry point (integration stage)
├── requirements.txt         # Shared dependencies
├── README.md                # This file
├── .gitignore
│
├── input/                   # Manal
│   ├── __init__.py
│   ├── input_handler.py
│   └── preprocessing.py
│
├── core/                    # Manal
│   ├── __init__.py
│   ├── request_router.py
│   └── response_generator.py
│
├── ann/                     # Musab
│   ├── __init__.py
│   ├── priority_model.py
│   ├── feature_encoder.py
│   └── dataset.csv
│
├── search/                  # Musab
│   ├── __init__.py
│   ├── campus_graph.py
│   ├── algorithms.py
│   └── comparison.py
│
├── logic/                   # Javeria
│   ├── __init__.py
│   ├── knowledge_base.py
│   └── eligibility.py
│
├── csp/                     # Javeria
│   ├── __init__.py
│   └── scheduler.py
│
├── tests/                   # Owner-specific tests
└── docs/                    # Explanations and screenshots
```

> Each member creates their own folders and files. Folder names must match exactly so imports work from the project root.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or newer
- Git
- PyCharm (recommended) or any editor

### Installation

```powershell
# 1. Clone the repository
git clone https://github.com/muhammadmusab6070-blip/Smart_Campus_AI.git
cd Smart_Campus_AI

# 2. Create a virtual environment
python -m venv .venv

# 3. Activate it (Windows PowerShell)
.venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt
```

macOS / Linux activation: `source .venv/bin/activate`

In PyCharm: **Settings → Project → Python Interpreter → Add Interpreter → Existing**, then select the `.venv` you created.

---

## ▶️ Usage

Run the integrated CLI from the project root:

```powershell
python main.py
```

> Until the integration stage, `main.py` is a placeholder that only prints a confirmation message.

### Example CLI session (Full_Service_Request)

```text
Enter Name: Ali
Enter Role (student/instructor/staff): student
Enter Request Type:
1. Navigation_Only
2. Eligibility_Check
3. Booking_or_Scheduling
4. Urgent_Service_Request
5. Full_Service_Request
Enter choice: 5
Enter Category (AI_Lab_Support / Viva_Scheduling / Access_Request / Maintenance / Emergency_Help): AI_Lab_Support
Enter Current Location: Hostel
Enter Preferred Slot (1-4): 2
Enter Severity (1-10): 8
Enter Time Sensitivity (1-10): 9
Enter Crowd Level (1-10): 5
Enter Description Note (optional): Need urgent help before practical evaluation
```

> **Official category list:** `AI_Lab_Support`, `Viva_Scheduling`, `Access_Request`, `Maintenance`, `Emergency_Help`. Logic / KB, CSP and the ANN encoding all use this same list.

### UI Bonus (optional)

After all modules are complete, a Streamlit UI (`ui_app.py`) will be added and run with `streamlit run ui_app.py`. `main.py` will contain a function `run_pipeline(request)` that runs the full pipeline and only returns the FINAL result dictionary (it does not print). The CLI and the UI both call this same function.

---

## 📦 Data Contracts

All modules share the same dictionary formats. Key names must not change without team approval.

<details>
<summary><b>Request object</b></summary>

```python
REQUEST = {
    "request_id": "REQ205",
    "name": "Ali",
    "role": "student",
    "request_type": "Full_Service_Request",
    "category": "AI_Lab_Support",
    "current_location": "Hostel",
    "destination": "",
    "preferred_slot": 2,
    "severity": 8,
    "time_sensitivity": 9,
    "crowd_level": 5,
    "group_id": "",
    "query": "",
    "eligibility_claim": False,
    "description_note": "Need urgent help before practical evaluation."
}
```
</details>

<details>
<summary><b>Router output</b></summary>

```python
ROUTER = {
    "request_id": "REQ205",
    "selected_pipeline": ["ANN", "Logic_KB", "CSP", "Search"],
    "needs_ann": True,
    "needs_logic": True,
    "needs_csp": True,
    "needs_search": True
}
```
</details>

<details>
<summary><b>Module outputs</b></summary>

```python
PRIORITY = {"binary_priority": "", "final_priority": "", "confidence": 0.0}
LOGIC    = {"allowed": False, "entailed": False, "explanation": ""}
CSP      = {"decision": "", "assigned_room": "", "assigned_slot": None,
            "destination": "", "notes": ""}
SEARCH   = {"algorithm_used": "", "path": [], "cost": 0, "steps": 0}
```
</details>

<details>
<summary><b>Final response</b></summary>

```python
FINAL = {
    "request_id": "",
    "decision": "",
    "priority": {},
    "eligibility": {},
    "assignment": {},
    "route": {},
    "message": ""
}
```
</details>

### ANN feature order (fixed)

```text
Role, RequestType, Severity, TimeSensitivity, CrowdLevel, Distance, Eligibility
```

### Agreed function interfaces

| Owner | Function | Returns |
|---|---|---|
| Manal | `collect_request()` | Raw structured request |
| Manal | `preprocess_request(raw)` | Validated request or error |
| Manal | `select_pipeline(request)` | `ROUTER` dictionary |
| Manal | `generate_response(request, results)` | `FINAL` dictionary |
| Musab | `predict_priority(request)` | `PRIORITY` dictionary |
| Musab | `find_route(source, destination, graph_mode="weighted")` | `SEARCH` dictionary |
| Javeria | `check_eligibility(request)` | `LOGIC` dictionary |
| Javeria | `schedule_request(request, priority=None)` | `CSP` dictionary |

---

## 👥 Team and Ownership

| Member | GitHub | Student ID | Owns | Does not edit |
|---|---|---|---|---|
| **Manal** | [@manalshahnawaz](https://github.com/manalshahnawaz) | 24F-3041 | `input/`, `core/` | `ann/`, `search/`, `logic/`, `csp/` |
| **Musab** | [@muhammadmusab6070-blip](https://github.com/muhammadmusab6070-blip) | 24F-3116 | `ann/`, `search/` | `input/`, `core/`, `logic/`, `csp/` |
| **Javeria** | [@JaveriaTariq973](https://github.com/JaveriaTariq973) | 24F-3036 | `logic/`, `csp/` | `input/`, `core/`, `ann/`, `search/` |

Shared files (`main.py`, `requirements.txt`, `README.md`) are edited only at the joint integration stage.

---

## 🔧 Git Workflow

- Everyone pushes directly to the **`main`** branch (no separate branches).
- Each member works **only in their own folders**, so changes never overlap.
- Never edit another member's files without permission.
- **Always pull before you push** so your copy is up to date.

```powershell
git pull origin main                 # 1. get the latest work from teammates
git add .                            # 2. stage your changes
git commit -m "Describe what you did"  # 3. save a commit
git push origin main                 # 4. upload to GitHub
```

If `git push` is rejected, run `git pull origin main` again and then push once more.

If you need a new library, tell the group first so `requirements.txt` stays consistent.

---

## 🧪 Testing

Each member tests their own modules independently with small example inputs before integration.

| Area | Minimum checks |
|---|---|
| Input | Required fields, normalization, bad slot, bad severity, unknown role / location / type |
| Router | All five pipelines, optional search, unsupported type |
| ANN | Feature order, training and evaluation, output labels, fixed random seed |
| Logic | Allowed, denied / unproven, explanation, invalid query |
| CSP | No double booking, preferred slot, alternative slot, impossible schedule |
| Search | BFS, UCS, A\*, comparison algorithms, same node, unreachable, invalid nodes |
| Response | Success, denial, scheduling failure, route failure, omitted modules |
| Integration | One end-to-end example per request type plus one rejection case |

Run a module's tests from the project root, for example:

```powershell
python -m unittest discover tests
```

---

## ✅ Progress Tracker

| Module | Owner | Marks | Status |
|---|---|---|---|
| Input and Preprocessing | Manal | 10 | ⬜ Not started |
| ANN Priority Prediction | Musab | 20 | ⬜ Not started |
| Logic / Knowledge Base | Javeria | 20 | ⬜ Not started |
| CSP Scheduler | Javeria | 15 | ⬜ Not started |
| Search and Navigation | Musab | 15 | ⬜ Not started |
| Final Response and Integration | Manal + team | 10 | ⬜ Not started |
| Documentation and Code Quality | All | 10 | ⬜ Not started |

*Update this table as modules are completed.*

---

## 📬 Submission Checklist

- [ ] Complete source code as a ZIP file
- [ ] File name: `24F-3036_24F-3041_24F-3116_Project.zip`
- [ ] Project report (Word, exported to PDF) with overview, AI concepts, code snippets, screenshots, modules completed and run sequence
- [ ] Comment block at the start of every function
- [ ] Input validation and exception handling everywhere required
- [ ] Submission made by one group member on Google Classroom

---

<div align="center">

Built for **AL2002 – Artificial Intelligence Lab, Fall 2026** · Section 5B

</div>
