"""Independent AI module demonstrations for Smart Campus AI."""

import tkinter as tk
from tkinter import ttk
from pprint import pformat

from gui_app import configure_styles

from ann_visualizer import ANNVisualizer
from campus_map import CampusMap

from ann.priority_model import predict_priority

from ann.feature_encoder import (
    ROLE_ENCODING,
    REQUEST_TYPE_ENCODING
)

from logic.knowledge_base import (
    build_knowledge_base,
    ask
)

from logic.eligibility import check_eligibility

from csp.scheduler import (
    schedule_request,
    reset_bookings,
    get_bookings,
    CATEGORY_TO_ROOMS,
    GROUP_SIZES
)

from input.preprocessing import (
    KNOWN_ROLES,
    preprocess_request,
    is_error_result
)

from search import algorithms

from search.comparison import compare_algorithms

from search.campus_graph import (
    CAMPUS_WEIGHTED_GRAPH,
    CAMPUS_UNWEIGHTED_GRAPH,
    validate_node
)


BACKGROUND = "#f0f0f0"
WHITE = "#ffffff"
BLACK = "#171717"
GRAY = "#737373"

LOCATIONS = sorted(CAMPUS_WEIGHTED_GRAPH)

MODULES = [
    "ANN",
    "Logic / KB",
    "CSP",
    "Search"
]


UNWEIGHTED_ALGORITHMS = {
    "BFS": algorithms.bfs,
    "DFS": algorithms.dfs,
    "DLS": algorithms.dls,
    "IDS": algorithms.ids,
    "Bidirectional BFS": algorithms.bidirectional_bfs
}


WEIGHTED_ALGORITHMS = {
    "UCS": algorithms.ucs,
    "Greedy Best-First": algorithms.greedy_best_first,
    "A*": algorithms.a_star,
    "RBFS": algorithms.rbfs
}


SEARCH_ALGORITHMS = (
    ["Automatic (A*)"]
    + list(UNWEIGHTED_ALGORITHMS)
    + list(WEIGHTED_ALGORITHMS)
    + ["Compare All Algorithms"]
)


class ModuleDemo:
    """Independent AI module demonstration window."""

    def __init__(self, root):
        """Initialize the demonstration application."""

        self.root = root

        root.title("Smart Campus AI - Module Demonstration")
        root.geometry("1350x850")
        root.minsize(1050, 680)
        root.configure(bg=BACKGROUND)

        try:

            root.state("zoomed")

        except tk.TclError:

            pass

        configure_styles()

        self.module_var = tk.StringVar(
            value="ANN"
        )

        self.fields = {}

        self.search_results = []

        self.search_source = ""
        self.search_destination = ""

        self.build_layout()

        self.change_module()

    def build_layout(self):
        """Build the demonstration interface."""

        # Header.
        header = tk.Frame(
            self.root,
            bg=BLACK
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="AI Module Demonstration",
            bg=BLACK,
            fg=WHITE,
            font=("Segoe UI", 19, "bold")
        ).pack(
            side="left",
            padx=18,
            pady=12
        )

        tk.Button(
            header,
            text="Close Demonstration",
            bg=WHITE,
            fg=BLACK,
            relief="flat",
            padx=12,
            pady=5,
            command=self.root.destroy
        ).pack(
            side="right",
            padx=15
        )

        self.status = tk.Label(
            self.root,
            text="Ready.",
            bg=WHITE,
            fg=GRAY,
            anchor="w",
            padx=12,
            pady=5
        )

        self.status.pack(
            side="bottom",
            fill="x"
        )

        body = tk.Frame(
            self.root,
            bg=BACKGROUND
        )

        body.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        body.columnconfigure(
            0, minsize=345
        )

        body.columnconfigure(
            1, weight=1
        )

        body.rowconfigure(
            0, weight=1
        )

        # Left module selection and input panel.
        left = ttk.Frame(
            body,
            padding=12
        )

        left.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 10)
        )

        ttk.Label(
            left,
            text="Select AI Module",
            font=("Segoe UI", 14, "bold")
        ).pack(
            anchor="w",
            pady=(0, 8)
        )

        module_box = ttk.Combobox(
            left,
            textvariable=self.module_var,
            values=MODULES,
            state="readonly"
        )

        module_box.pack(fill="x")

        module_box.bind(
            "<<ComboboxSelected>>",
            self.change_module
        )

        ttk.Separator(left).pack(
            fill="x",
            pady=10
        )

        self.description = ttk.Label(
            left,
            text="",
            wraplength=310,
            foreground=GRAY
        )

        self.description.pack(
            anchor="w",
            pady=(0, 8)
        )

        # Fixed action buttons.
        actions = ttk.Frame(left)

        actions.pack(
            side="bottom",
            fill="x"
        )

        ttk.Button(
            actions,
            text="Run Selected Module",
            style="Primary.TButton",
            command=self.run_module
        ).pack(
            fill="x",
            pady=4
        )

        ttk.Button(
            actions,
            text="Clear Results",
            command=self.clear_results
        ).pack(
            fill="x",
            pady=4
        )

        # Scrollable demonstration inputs.
        form_holder = ttk.Frame(left)

        form_holder.pack(
            fill="both",
            expand=True
        )

        self.form_canvas = tk.Canvas(
            form_holder,
            bg=WHITE,
            width=300,
            height=1,
            highlightthickness=0
        )

        form_scrollbar = ttk.Scrollbar(
            form_holder,
            orient="vertical",
            command=self.form_canvas.yview
        )

        form_scrollbar.pack(
            side="right",
            fill="y"
        )

        self.form_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.form_canvas.config(
            yscrollcommand=form_scrollbar.set
        )

        self.form = ttk.Frame(
            self.form_canvas
        )

        form_window = self.form_canvas.create_window(
            (0, 0),
            window=self.form,
            anchor="nw"
        )

        self.form.bind(
            "<Configure>",
            lambda event: self.form_canvas.configure(
                scrollregion=self.form_canvas.bbox("all")
            )
        )

        self.form_canvas.bind(
            "<Configure>",
            lambda event: self.form_canvas.itemconfigure(
                form_window,
                width=event.width
            )
        )

        self.form.columnconfigure(
            1, weight=1
        )

        # Right module results panel.
        right = ttk.Frame(
            body,
            padding=5
        )

        right.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        self.result_title = ttk.Label(
            right,
            text="Module Demonstration",
            font=("Segoe UI", 15, "bold")
        )

        self.result_title.pack(
            anchor="w",
            padx=10,
            pady=7
        )

        self.tabs = ttk.Notebook(right)

        self.tabs.pack(
            fill="both",
            expand=True
        )

        self.build_output_tab()

        # ANN tab.
        self.visualizer = ANNVisualizer(
            self.tabs
        )

        self.tabs.add(
            self.visualizer,
            text="ANN Network"
        )

        # Search visualization tab.
        self.build_search_tab()

    def build_output_tab(self):
        """Create the detailed execution results tab."""

        self.output_tab = ttk.Frame(
            self.tabs
        )

        self.tabs.add(
            self.output_tab,
            text="Execution Results"
        )

        scrollbar = ttk.Scrollbar(
            self.output_tab
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.output = tk.Text(
            self.output_tab,
            bg=WHITE,
            fg=BLACK,
            font=("Consolas", 10),
            wrap="word",
            relief="flat",
            padx=14,
            pady=12,
            yscrollcommand=scrollbar.set
        )

        self.output.pack(
            fill="both",
            expand=True
        )

        scrollbar.config(
            command=self.output.yview
        )

        self.output.config(
            state="disabled"
        )

    def build_search_tab(self):
        """Build the graphical Search demonstration."""

        self.search_tab = ttk.Frame(
            self.tabs
        )

        self.tabs.add(
            self.search_tab,
            text="Search Visualization"
        )

        self.search_tab.columnconfigure(
            0, weight=1
        )

        self.search_tab.rowconfigure(
            2, weight=1
        )

        self.search_summary = ttk.Label(
            self.search_tab,
            text="Run a search algorithm.",
            font=("Segoe UI", 10, "bold"),
            wraplength=600
        )

        self.search_summary.grid(
            row=0,
            column=0,
            sticky="w",
            padx=10,
            pady=6
        )

        # Comparison table.
        self.comparison_frame = ttk.Frame(
            self.search_tab
        )

        self.comparison_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=10,
            pady=5
        )

        self.comparison_frame.columnconfigure(
            0, weight=1
        )

        columns = (
            "algorithm",
            "cost",
            "steps",
            "expanded",
            "time"
        )

        self.comparison_table = ttk.Treeview(
            self.comparison_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=5
        )

        headings = {
            "algorithm": "Algorithm",
            "cost": "Cost",
            "steps": "Steps",
            "expanded": "Expanded",
            "time": "Time (ms)"
        }

        widths = {
            "algorithm": 180,
            "cost": 55,
            "steps": 55,
            "expanded": 75,
            "time": 90
        }

        for column in columns:

            self.comparison_table.heading(
                column,
                text=headings[column]
            )

            self.comparison_table.column(
                column,
                width=widths[column],
                anchor=(
                    "w"
                    if column == "algorithm"
                    else "center"
                )
            )

        self.comparison_table.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        scrollbar = ttk.Scrollbar(
            self.comparison_frame,
            orient="vertical",
            command=self.comparison_table.yview
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.comparison_table.config(
            yscrollcommand=scrollbar.set
        )

        self.comparison_table.bind(
            "<<TreeviewSelect>>",
            self.select_comparison_route
        )

        ttk.Label(
            self.comparison_frame,
            text="Select an algorithm row to display its route.",
            foreground=GRAY
        ).grid(
            row=1,
            column=0,
            sticky="w",
            pady=4
        )

        self.comparison_frame.grid_remove()

        # Actual graphical campus map.
        self.campus_map = CampusMap(
            self.search_tab
        )

        self.campus_map.grid(
            row=2,
            column=0,
            sticky="nsew"
        )

    def add_field(
        self,
        key,
        label,
        default="",
        choices=None,
        limits=None
    ):
        """Create an input field for the selected AI module."""

        row = len(self.fields)

        variable = tk.StringVar(
            value=default
        )

        self.fields[key] = variable

        ttk.Label(
            self.form,
            text=label
        ).grid(
            row=row,
            column=0,
            sticky="w",
            padx=(0, 6),
            pady=5
        )

        if choices is not None:

            widget = ttk.Combobox(
                self.form,
                textvariable=variable,
                values=choices,
                state="readonly",
                width=18
            )

        elif limits is not None:

            widget = ttk.Spinbox(
                self.form,
                textvariable=variable,
                from_=limits[0],
                to=limits[1],
                width=18
            )

        else:

            widget = ttk.Entry(
                self.form,
                textvariable=variable,
                width=18
            )

        widget.grid(
            row=row,
            column=1,
            sticky="ew",
            pady=5
        )

    def change_module(self, event=None):
        """Display inputs and tabs relevant to the chosen module."""

        for widget in self.form.winfo_children():

            widget.destroy()

        self.fields.clear()

        self.clear_results()

        module = self.module_var.get()

        self.result_title.config(
            text=module + " Demonstration"
        )

        # Hide irrelevant visualization tabs.
        self.tabs.select(
            self.output_tab
        )

        self.tabs.hide(
            self.visualizer
        )

        self.tabs.hide(
            self.search_tab
        )

        if module == "ANN":

            self.tabs.add(
                self.visualizer,
                text="ANN Network"
            )

            self.description.config(
                text=(
                    "Execute the trained Perceptron and MLP "
                    "using seven independent input features."
                )
            )

            self.add_field(
                "role",
                "Role",
                "student",
                choices=list(ROLE_ENCODING)
            )

            self.add_field(
                "category",
                "Category",
                "AI_Lab_Support",
                choices=list(REQUEST_TYPE_ENCODING)
            )

            self.add_field(
                "severity",
                "Severity",
                "8",
                limits=(1, 10)
            )

            self.add_field(
                "time_sensitivity",
                "Time sensitivity",
                "9",
                limits=(1, 10)
            )

            self.add_field(
                "crowd_level",
                "Crowd level",
                "5",
                limits=(1, 10)
            )

            self.add_field(
                "distance",
                "Distance (0-15)",
                "4",
                limits=(0, 15)
            )

            self.add_field(
                "eligibility_claim",
                "Eligibility claim",
                "Yes",
                choices=["Yes", "No"]
            )

        elif module == "Logic / KB":

            self.description.config(
                text=(
                    "Execute first-order logic queries and "
                    "inspect actual forward-chaining proofs."
                )
            )

            self.add_field(
                "query",
                "FOL query",
                "UsesLab(Ali, Lab1)"
            )

        elif module == "CSP":

            self.description.config(
                text=(
                    "Demonstrate scheduling constraints. "
                    "Every run uses the original demo bookings "
                    "and checks eligibility first."
                )
            )

            self.add_field(
                "name",
                "Name",
                "Ali",
                choices=sorted(KNOWN_ROLES)
            )

            self.add_field(
                "category",
                "Category",
                "AI_Lab_Support",
                choices=list(CATEGORY_TO_ROOMS)
            )

            self.add_field(
                "preferred_slot",
                "Preferred slot",
                "2",
                choices=["1", "2", "3", "4"]
            )

            self.add_field(
                "group_id",
                "Group ID",
                "",
                choices=[""] + sorted(GROUP_SIZES)
            )

            self.add_field(
                "priority",
                "Demo priority",
                "high",
                choices=[
                    "low",
                    "normal",
                    "high",
                    "urgent"
                ]
            )

        elif module == "Search":

            self.tabs.add(
                self.search_tab,
                text="Search Visualization"
            )

            self.description.config(
                text=(
                    "Run any of the nine search algorithms "
                    "or compare them using the actual campus graph."
                )
            )

            self.add_field(
                "source",
                "Source",
                "Hostel",
                choices=LOCATIONS
            )

            self.add_field(
                "destination",
                "Destination",
                "AI_Lab",
                choices=LOCATIONS
            )

            self.add_field(
                "algorithm",
                "Algorithm",
                "A*",
                choices=SEARCH_ALGORITHMS
            )

        self.form_canvas.yview_moveto(0)

    def write_output(self, text):
        """Display module execution results."""

        self.output.config(
            state="normal"
        )

        self.output.delete(
            "1.0",
            "end"
        )

        self.output.insert(
            "end",
            text
        )

        self.output.config(
            state="disabled"
        )

        self.output.yview_moveto(0)

    def clear_results(self):
        """Clear previous module results and visualizations."""

        self.write_output(
            "Enter inputs and run the selected module."
        )

        self.visualizer.clear()

        self.campus_map.clear()

        self.search_results = []

        self.search_summary.config(
            text="Run a search algorithm."
        )

        for item in self.comparison_table.get_children():

            self.comparison_table.delete(item)

        self.comparison_frame.grid_remove()

        self.tabs.select(
            self.output_tab
        )

        self.status.config(
            text="Ready."
        )

    def run_module(self):
        """Execute only the selected AI demonstration."""

        values = {
            key: variable.get().strip()
            for key, variable in self.fields.items()
        }

        module = self.module_var.get()

        self.clear_results()

        self.status.config(
            text="Executing " + module + "..."
        )

        self.root.config(
            cursor="watch"
        )

        self.root.update_idletasks()

        try:

            if module == "ANN":

                self.run_ann(values)

            elif module == "Logic / KB":

                self.run_logic(values)

            elif module == "CSP":

                self.run_csp(values)

            elif module == "Search":

                self.run_search(values)

            self.status.config(
                text=module + " execution completed."
            )

        except Exception as error:

            self.write_output(
                "Execution error:\n\n" + str(error)
            )

            self.tabs.select(
                self.output_tab
            )

            self.status.config(
                text="Execution failed."
            )

        finally:

            self.root.config(
                cursor=""
            )

    def read_number(self, values, key, minimum, maximum):
        """Validate a numeric demonstration input."""

        try:

            number = int(values[key])

        except (TypeError, ValueError):

            raise ValueError(
                key.replace("_", " ").title()
                + " must be a whole number."
            )

        if not minimum <= number <= maximum:

            raise ValueError(
                key.replace("_", " ").title()
                + f" must be between {minimum} and {maximum}."
            )

        return number

    # ======================================================
    # ANN DEMONSTRATION
    # ======================================================

    def run_ann(self, values):
        """Execute the actual ANN without other AI modules."""

        request = {
            "role": values["role"],
            "category": values["category"],
            "request_type": "Full_Service_Request",

            "severity": self.read_number(
                values, "severity", 1, 10
            ),

            "time_sensitivity": self.read_number(
                values, "time_sensitivity", 1, 10
            ),

            "crowd_level": self.read_number(
                values, "crowd_level", 1, 10
            ),

            "distance": self.read_number(
                values, "distance", 0, 15
            ),

            "eligibility_claim": (
                values["eligibility_claim"] == "Yes"
            )
        }

        trace = {}

        result = predict_priority(
            request,
            trace=trace
        )

        probabilities = trace["probabilities"]

        lines = [
            "ANN DEMONSTRATION",
            "=" * 45,
            "",
            "Input vector:",
            pformat(trace["raw_inputs"]),
            "",
            "Normalized vector:",
            pformat([
                round(value, 4)
                for value in trace["normalized_inputs"]
            ]),
            "",
            "Perceptron prediction:",
            result["binary_priority"],
            "",
            "Weighted sum:",
            str(trace["perceptron_sum"]),
            "",
            "MLP prediction:",
            result["final_priority"],
            "",
            "Confidence:",
            f"{max(probabilities) * 100:.2f}%",
            "",
            "Hidden layer 1:",
            pformat(trace["hidden1"]),
            "",
            "Hidden layer 2:",
            pformat(trace["hidden2"]),
            "",
            "Softmax probabilities:"
        ]

        for label, probability in zip(
            trace["class_labels"],
            probabilities
        ):

            lines.append(
                f"{label}: {probability * 100:.2f}%"
            )

        lines.append(
            "\nLogic, CSP and Search were not executed."
        )

        self.write_output(
            "\n".join(lines)
        )

        self.tabs.select(
            self.visualizer
        )

        self.visualizer.show(
            trace
        )

    # ======================================================
    # LOGIC DEMONSTRATION
    # ======================================================

    def run_logic(self, values):
        """Execute actual knowledge-base inference."""

        knowledge_base = build_knowledge_base()

        result = ask(
            knowledge_base,
            values["query"]
        )

        lines = [
            "LOGIC / KNOWLEDGE BASE",
            "=" * 45,
            "",
            "Query:",
            result["query"],
            "",
            "Status:",
            result["status"].upper(),
            "",
            "Entailed:",
            str(result["entailed"]),
            "",
            "Explanation:",
            result["message"],
            "",
            "Proof steps:"
        ]

        proof_steps = result.get(
            "proof_steps",
            []
        )

        if proof_steps:

            for index, step in enumerate(
                proof_steps,
                start=1
            ):

                lines.append(
                    f"{index}. {step}"
                )

        else:

            lines.append(
                "No proof steps available."
            )

        lines.append(
            "\nANN, CSP and Search were not executed."
        )

        self.write_output(
            "\n".join(lines)
        )

    # ======================================================
    # CSP DEMONSTRATION
    # ======================================================

    def run_csp(self, values):
        """Execute scheduling after the mandatory eligibility check."""

        name = values["name"]

        if name not in KNOWN_ROLES:

            raise ValueError(
                "Unknown campus user."
            )

        raw_request = {
            "name": name,
            "role": KNOWN_ROLES[name],
            "request_type": "Booking_or_Scheduling",
            "category": values["category"],
            "preferred_slot": values["preferred_slot"],
            "group_id": values["group_id"]
        }

        request = preprocess_request(
            raw_request
        )

        if is_error_result(request):

            raise ValueError(
                "\n".join(
                    request.get(
                        "errors",
                        ["Invalid request."]
                    )
                )
            )

        eligibility = check_eligibility(
            request
        )

        if not eligibility["allowed"]:

            self.write_output(
                "CSP DEMONSTRATION\n"
                "========================================\n\n"
                "Eligibility: DENIED\n\n"
                + eligibility["explanation"]
                + "\n\nCSP was not executed."
            )

            return

        # Reset only this independent demo process.
        reset_bookings()

        before = get_bookings()

        # Explicitly user-supplied priority for CSP demonstration.
        priority = {
            "final_priority": values["priority"]
        }

        result = schedule_request(
            request,
            priority
        )

        after = get_bookings()

        lines = [
            "CSP SCHEDULING",
            "=" * 45,
            "",
            "Eligibility: ALLOWED",
            "",
            "Demo priority: " + values["priority"],
            "",
            "Decision: " + result["decision"].upper(),
            "",
            "Assigned room: "
            + str(result["assigned_room"]),
            "",
            "Assigned slot: "
            + str(result["assigned_slot"]),
            "",
            "Constraint explanation:",
            result["notes"],
            "",
            "Bookings before:",
            pformat(before),
            "",
            "Bookings after:",
            pformat(after),
            "",
            "ANN and Search were not executed."
        ]

        self.write_output(
            "\n".join(lines)
        )

    # ======================================================
    # SEARCH DEMONSTRATION
    # ======================================================

    def run_search(self, values):
        """Execute the selected actual search algorithm."""

        source = validate_node(
            values["source"],
            CAMPUS_WEIGHTED_GRAPH
        )

        destination = validate_node(
            values["destination"],
            CAMPUS_WEIGHTED_GRAPH
        )

        selected = values["algorithm"]

        self.search_source = source
        self.search_destination = destination

        if selected == "Compare All Algorithms":

            self.run_search_comparison(
                source,
                destination
            )

            return

        if selected in UNWEIGHTED_ALGORITHMS:

            function = UNWEIGHTED_ALGORITHMS[
                selected
            ]

            result = function(
                CAMPUS_UNWEIGHTED_GRAPH,
                source,
                destination
            )

            weighted = False

        else:

            # Automatic weighted navigation uses A*.
            if selected == "Automatic (A*)":

                selected = "A*"

            function = WEIGHTED_ALGORITHMS[
                selected
            ]

            result = function(
                CAMPUS_WEIGHTED_GRAPH,
                source,
                destination
            )

            weighted = True

        self.show_search_result(
            result,
            weighted
        )

        graph_type = (
            "Weighted"
            if weighted
            else "Unweighted"
        )

        path = (
            " -> ".join(result["path"])
            if result["path"]
            else "No path found"
        )

        lines = [
            "SEARCH DEMONSTRATION",
            "=" * 45,
            "",
            f"Source: {source}",
            f"Destination: {destination}",
            f"Graph type: {graph_type}",
            f"Algorithm: {result['algorithm_used']}",
            "",
            "Path:",
            path,
            "",
            f"Cost: {result['cost']}",
            f"Steps: {result['steps']}",
            f"Nodes expanded: {result['nodes_expanded']}",
            f"Execution time: "
            f"{result['execution_time_ms']:.4f} ms",
            "",
            "ANN, Logic and CSP were not executed."
        ]

        self.write_output(
            "\n".join(lines)
        )

        self.tabs.select(
            self.search_tab
        )

    def show_search_result(self, result, weighted):
        """Draw the actual route and its execution metrics."""

        self.campus_map.show_route(
            result["path"],
            weighted=weighted,
            source=self.search_source,
            destination=self.search_destination
        )

        graph_type = (
            "Weighted"
            if weighted
            else "Unweighted"
        )

        if result["path"]:

            summary = (
                f"{result['algorithm_used']} | "
                f"{graph_type} | "
                f"Cost: {result['cost']} | "
                f"Steps: {result['steps']} | "
                f"Expanded: {result['nodes_expanded']} | "
                f"{result['execution_time_ms']:.4f} ms"
            )

        else:

            summary = (
                f"{result['algorithm_used']} | "
                "No path found | "
                f"Expanded: {result['nodes_expanded']}"
            )

        self.search_summary.config(
            text=summary
        )

    def run_search_comparison(self, source, destination):
        """Execute all nine search algorithms for comparison."""

        results = compare_algorithms(
            source,
            destination
        )

        self.search_results = results

        self.comparison_frame.grid()

        for item in self.comparison_table.get_children():

            self.comparison_table.delete(item)

        lines = [
            "SEARCH ALGORITHM COMPARISON",
            "=" * 55,
            "",
            f"Source: {source}",
            f"Destination: {destination}",
            ""
        ]

        for index, result in enumerate(results):

            # The repository comparison function returns the
            # five unweighted algorithms first, then four weighted.
            weighted = index >= 5

            graph_type = (
                "Weighted"
                if weighted
                else "Unweighted"
            )

            self.comparison_table.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    result["algorithm_used"],
                    result["cost"] if result["path"] else "N/A",
                    result["steps"],
                    result["nodes_expanded"],
                    f"{result['execution_time_ms']:.4f}"
                )
            )

            path = (
                " -> ".join(result["path"])
                if result["path"]
                else "No path found"
            )

            lines.extend([
                result["algorithm_used"],
                "-" * 35,
                "Graph: " + graph_type,
                "Path: " + path,
                "Cost: " + str(
                    result["cost"]
                    if result["path"]
                    else "N/A"
                ),
                "Steps: " + str(result["steps"]),
                "Expanded: "
                + str(result["nodes_expanded"]),
                "Time: "
                + str(result["execution_time_ms"])
                + " ms",
                ""
            ])

        lines.extend([
            "Note:",
            "Unweighted cost counts graph edges.",
            "Weighted cost sums actual edge weights.",
            "These two cost types are not directly comparable."
        ])

        self.write_output(
            "\n".join(lines)
        )

        self.tabs.select(
            self.search_tab
        )

        if results:

            # Initially display the first successful route.
            first_index = next(
                (
                    index
                    for index, result in enumerate(results)
                    if result["path"]
                ),
                0
            )

            self.comparison_table.selection_set(
                str(first_index)
            )

            self.comparison_table.see(
                str(first_index)
            )

            self.show_search_result(
                results[first_index],
                weighted=first_index >= 5
            )

    def select_comparison_route(self, event=None):
        """Display the route of the selected comparison row."""

        selected = self.comparison_table.selection()

        if not selected:
            return

        index = int(
            selected[0]
        )

        if index >= len(self.search_results):
            return

        result = self.search_results[index]

        self.show_search_result(
            result,
            weighted=index >= 5
        )


def main():
    """Launch the independent module demonstration."""

    root = tk.Tk()

    ModuleDemo(root)

    root.mainloop()


if __name__ == "__main__":
    main()