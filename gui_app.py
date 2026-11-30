"""Smart Campus AI - Integrated monochrome GUI."""

import tkinter as tk
from tkinter import ttk, messagebox

import sys
import subprocess
from pathlib import Path

from main import run_pipeline
from ann_visualizer import ANNVisualizer
from campus_map import CampusMap

from csp.scheduler import reset_bookings
from input.preprocessing import KNOWN_ROLES
from search.campus_graph import NODE_COORDINATES


# ==========================================================
# COLORS AND REQUEST SETTINGS
# ==========================================================

BACKGROUND = "#f0f0f0"
WHITE = "#ffffff"
BLACK = "#171717"
CHARCOAL = "#404040"
GRAY = "#737373"
BORDER = "#d4d4d4"
LIGHT_GRAY = "#e5e5e5"

REQUEST_TYPES = [
    "Navigation_Only",
    "Eligibility_Check",
    "Booking_or_Scheduling",
    "Urgent_Service_Request",
    "Full_Service_Request"
]

ROLES = ["student", "instructor", "staff"]

CATEGORIES = [
    "AI_Lab_Support",
    "Viva",
    "Access",
    "Maintenance"
]

LOCATIONS = sorted(NODE_COORDINATES)

SLOTS = ["1", "2", "3", "4"]

GROUP_IDS = [
    "G1", "G2", "G3",
    "G4", "G5", "G6"
]


FIELDS_BY_TYPE = {
    "Navigation_Only": [
        "current_location",
        "destination"
    ],

    "Eligibility_Check": [
        "query"
    ],

    "Booking_or_Scheduling": [
        "category",
        "preferred_slot",
        "group_id",
        "current_location"
    ],

    "Urgent_Service_Request": [
        "category",
        "current_location",
        "severity",
        "time_sensitivity",
        "crowd_level",
        "preferred_slot",
        "distance",
        "eligibility_claim",
        "wants_directions"
    ],

    "Full_Service_Request": [
        "category",
        "current_location",
        "preferred_slot",
        "severity",
        "time_sensitivity",
        "crowd_level",
        "distance",
        "eligibility_claim",
        "description_note"
    ]
}


OPTIONAL_BY_TYPE = {
    "Booking_or_Scheduling": [
        "group_id",
        "current_location"
    ],

    "Urgent_Service_Request": [
        "preferred_slot",
        "distance"
    ],

    "Full_Service_Request": [
        "description_note",
        "distance"
    ]
}


FIELD_SETTINGS = {
    "current_location": (
        "Current location", "choice", LOCATIONS
    ),

    "destination": (
        "Destination", "choice", LOCATIONS
    ),

    "query": (
        "Logic query", "text", None
    ),

    "category": (
        "Category", "choice", CATEGORIES
    ),

    "preferred_slot": (
        "Preferred slot", "choice", SLOTS
    ),

    "group_id": (
        "Group ID", "choice", GROUP_IDS
    ),

    "severity": (
        "Severity (1-10)", "number", (1, 10)
    ),

    "time_sensitivity": (
        "Time sensitivity (1-10)", "number", (1, 10)
    ),

    "crowd_level": (
        "Crowd level (1-10)", "number", (1, 10)
    ),

    "distance": (
        "Distance (0-15)", "number", (0, 15)
    ),

    "eligibility_claim": (
        "Eligibility claim", "choice", ["Yes", "No"]
    ),

    "wants_directions": (
        "Need directions?", "choice", ["Yes", "No"]
    ),

    "description_note": (
        "Description", "text", None
    )
}


DEFAULT_VALUES = {
    "current_location": "Hostel",
    "destination": "AI_Lab",
    "category": "AI_Lab_Support",
    "preferred_slot": "2",
    "severity": "8",
    "time_sensitivity": "9",
    "crowd_level": "5",
    "distance": "4",
    "eligibility_claim": "No",
    "wants_directions": "Yes",
    "query": "UsesLab(Ali, Lab1)",
    "description_note": "Need lab assistance."
}


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def configure_styles():
    """Configure the application's monochrome theme."""

    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        ".",
        background=WHITE,
        foreground=BLACK,
        font=("Segoe UI", 10)
    )

    style.configure(
        "TFrame",
        background=WHITE
    )

    style.configure(
        "TLabel",
        background=WHITE,
        foreground=BLACK
    )

    style.configure(
        "TButton",
        background=LIGHT_GRAY,
        foreground=BLACK,
        padding=7
    )

    style.map(
        "TButton",
        background=[("active", BORDER)]
    )

    style.configure(
        "Primary.TButton",
        background=BLACK,
        foreground=WHITE,
        font=("Segoe UI", 10, "bold"),
        padding=9
    )

    style.map(
        "Primary.TButton",
        background=[("active", CHARCOAL)],
        foreground=[("active", WHITE)]
    )

    style.configure(
        "TCombobox",
        fieldbackground=WHITE,
        background=LIGHT_GRAY,
        bordercolor=BORDER,
        padding=3
    )

    style.map(
        "TCombobox",
        fieldbackground=[("readonly", WHITE)],
        foreground=[("readonly", BLACK)]
    )

    style.configure(
        "TEntry",
        fieldbackground=WHITE,
        bordercolor=BORDER,
        padding=4
    )

    style.configure(
        "TSpinbox",
        fieldbackground=WHITE,
        background=LIGHT_GRAY,
        padding=3
    )

    style.configure(
        "TNotebook",
        background=WHITE,
        borderwidth=0
    )

    style.configure(
        "TNotebook.Tab",
        background=LIGHT_GRAY,
        foreground=CHARCOAL,
        padding=(12, 7)
    )

    style.map(
        "TNotebook.Tab",
        background=[("selected", BLACK)],
        foreground=[("selected", WHITE)]
    )

    style.configure(
        "Treeview",
        background=WHITE,
        fieldbackground=WHITE,
        foreground=BLACK,
        rowheight=27
    )

    style.configure(
        "Treeview.Heading",
        background=LIGHT_GRAY,
        foreground=BLACK,
        font=("Segoe UI", 9, "bold")
    )

    style.map(
        "Treeview",
        background=[("selected", CHARCOAL)],
        foreground=[("selected", WHITE)]
    )


def load_known_names():
    """Return names registered in preprocessing."""

    return sorted(KNOWN_ROLES)


def build_raw_request(name, role, request_type, values):
    """Convert the current form values into a request."""

    request = {
        "name": str(name).strip(),
        "role": str(role).strip(),
        "request_type": request_type
    }

    optional = OPTIONAL_BY_TYPE.get(
        request_type,
        []
    )

    for field in FIELDS_BY_TYPE.get(
        request_type,
        []
    ):

        value = str(
            values.get(field, "")
        ).strip()

        if not value and field in optional:
            continue

        request[field] = value

    return request


def format_priority(priority):
    """Format ANN results for the details tab."""

    confidence = priority.get("confidence")

    confidence_text = (
        f"{float(confidence) * 100:.0f}%"
        if confidence is not None
        else "N/A"
    )

    return (
        f"Perceptron: "
        f"{priority.get('binary_priority', 'N/A')}\n"
        f"MLP: "
        f"{priority.get('final_priority', 'N/A')}\n"
        f"Pipeline confidence (rounded): "
        f"{confidence_text}"
    )


def format_eligibility(eligibility):
    """Format eligibility and proof information."""

    return (
        f"Allowed: {eligibility.get('allowed')}\n"
        f"Entailed: {eligibility.get('entailed')}\n"
        f"Status: {eligibility.get('status', 'N/A')}\n"
        f"{eligibility.get('explanation', '')}"
    )


def format_assignment(assignment):
    """Format CSP scheduling information."""

    if assignment.get("decision") == "rejected":

        return (
            "Scheduling rejected.\n"
            + assignment.get("notes", "")
        )

    return (
        f"Room: {assignment.get('room', 'N/A')}\n"
        f"Slot: {assignment.get('slot', 'N/A')}\n"
        f"{assignment.get('notes', '')}"
    )


def format_route(route):
    """Format actual campus navigation results."""

    path = " -> ".join(
        route.get("path", [])
    )

    return (
        f"Algorithm: {route.get('algorithm_used', 'N/A')}\n"
        f"Cost: {route.get('cost', 'N/A')}\n"
        f"Steps: {route.get('steps', 'N/A')}\n"
        f"Path: {path}"
    )


def build_sections(result):
    """Return sections for modules that executed."""

    sections = []

    builders = [
        ("priority", "ANN Priority", format_priority),
        ("eligibility", "Logic / Knowledge Base", format_eligibility),
        ("assignment", "CSP Scheduling", format_assignment),
        ("route", "Search / Navigation", format_route)
    ]

    for key, title, formatter in builders:

        part = result.get(key)

        if isinstance(part, dict) and part:

            sections.append((
                title,
                formatter(part),
                True
            ))

    return sections


def get_route_path(result):
    """Return the actual calculated route."""

    route = result.get("route") or {}

    path = route.get("path", [])

    return path if isinstance(path, list) else []


def get_decision_reason(result):
    """Identify the failing stage from actual pipeline results."""

    decision = result.get("decision", "error")

    eligibility = result.get("eligibility") or {}
    assignment = result.get("assignment") or {}

    message = str(
        result.get("message", "")
    )

    if decision == "error":

        return "Request error - see Detailed Results."

    if decision != "rejected":

        return "Request processing completed."

    if eligibility and not eligibility.get("allowed"):

        return "Rejected by Logic / KB: eligibility not proven."

    if assignment.get("decision") == "rejected":

        return "Rejected by CSP: no feasible assignment."

    if "Scheduling failed" in message:

        return "Rejected by CSP: scheduling failed."

    if "No route could be found" in message:

        return "Rejected by Search: no route found."

    return "Request rejected - see Detailed Results."


# ==========================================================
# MAIN APPLICATION
# ==========================================================

class SmartCampusApp:
    """Main integrated Smart Campus AI application."""

    def __init__(self, root):
        """Initialize the application window."""

        self.root = root

        root.title("Smart Campus AI - Service Desk")
        root.geometry("1350x850")
        root.minsize(1050, 680)
        root.configure(bg=BACKGROUND)

        try:

            root.state("zoomed")

        except tk.TclError:

            pass

        configure_styles()

        self.known_names = load_known_names()

        self.name_var = tk.StringVar(
            value=self.known_names[0]
        )

        self.role_var = tk.StringVar(
            value=KNOWN_ROLES[self.known_names[0]]
        )

        self.type_var = tk.StringVar(
            value="Full_Service_Request"
        )

        self.field_vars = {
            field: tk.StringVar(
                value=DEFAULT_VALUES.get(field, "")
            )
            for field in FIELD_SETTINGS
        }

        self.demo_process = None
        self.route_path = []

        self.build_layout()

        self.show_fields_for_type()

        self.clear_results()

    def build_layout(self):
        """Create the header and application body."""

        header = tk.Frame(
            self.root,
            bg=BLACK
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="Smart Campus AI",
            bg=BLACK,
            fg=WHITE,
            font=("Segoe UI", 19, "bold")
        ).pack(
            side="left",
            padx=18,
            pady=10
        )

        # Always visible demonstration button.
        tk.Button(
            header,
            text="AI Module Demonstration",
            bg=WHITE,
            fg=BLACK,
            activebackground=LIGHT_GRAY,
            activeforeground=BLACK,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
            command=self.open_module_demo
        ).pack(
            side="right",
            padx=15,
            pady=8
        )

        self.status_label = tk.Label(
            self.root,
            text="Ready.",
            bg=WHITE,
            fg=GRAY,
            anchor="w",
            padx=12,
            pady=4
        )

        self.status_label.pack(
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
            0, minsize=365
        )

        body.columnconfigure(
            1, weight=1
        )

        body.rowconfigure(
            0, weight=1
        )

        self.build_input_panel(body)

        self.build_dashboard(body)

    def build_input_panel(self, parent):
        """Create a scrollable form with fixed action buttons."""

        holder = ttk.Frame(
            parent,
            padding=8
        )

        holder.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 10)
        )

        ttk.Label(
            holder,
            text="New Request",
            font=("Segoe UI", 14, "bold")
        ).pack(
            anchor="w",
            pady=(3, 8)
        )

        # Fixed footer: these buttons never scroll away.
        actions = ttk.Frame(holder)

        actions.pack(
            side="bottom",
            fill="x",
            pady=(8, 0)
        )

        ttk.Button(
            actions,
            text="Submit Request",
            style="Primary.TButton",
            command=self.submit
        ).pack(fill="x", pady=3)

        ttk.Button(
            actions,
            text="Clear Results",
            command=self.clear_results
        ).pack(fill="x", pady=3)

        ttk.Button(
            actions,
            text="Reset Demo Bookings",
            command=self.reset_demo_bookings
        ).pack(fill="x", pady=3)

        # Scrollable input area only.
        scroll_holder = ttk.Frame(holder)

        scroll_holder.pack(
            fill="both",
            expand=True
        )

        self.form_canvas = tk.Canvas(
            scroll_holder,
            width=345,
            height=1,
            bg=WHITE,
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            scroll_holder,
            orient="vertical",
            command=self.form_canvas.yview
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.form_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.form_canvas.configure(
            yscrollcommand=scrollbar.set
        )

        form = ttk.Frame(
            self.form_canvas,
            padding=5
        )

        window = self.form_canvas.create_window(
            (0, 0),
            window=form,
            anchor="nw"
        )

        form.bind(
            "<Configure>",
            lambda event: self.form_canvas.configure(
                scrollregion=self.form_canvas.bbox("all")
            )
        )

        self.form_canvas.bind(
            "<Configure>",
            lambda event: self.form_canvas.itemconfigure(
                window,
                width=event.width
            )
        )

        form.columnconfigure(
            1, weight=1
        )

        ttk.Label(
            form,
            text="Name"
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=4
        )

        name_box = ttk.Combobox(
            form,
            textvariable=self.name_var,
            values=self.known_names,
            width=18
        )

        name_box.grid(
            row=0,
            column=1,
            sticky="ew",
            pady=4
        )

        name_box.bind(
            "<<ComboboxSelected>>",
            self.update_role
        )

        ttk.Label(
            form,
            text="Role"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            pady=4
        )

        ttk.Combobox(
            form,
            textvariable=self.role_var,
            values=ROLES,
            state="readonly",
            width=18
        ).grid(
            row=1,
            column=1,
            sticky="ew",
            pady=4
        )

        ttk.Label(
            form,
            text="Request type"
        ).grid(
            row=2,
            column=0,
            sticky="w",
            pady=4
        )

        type_box = ttk.Combobox(
            form,
            textvariable=self.type_var,
            values=REQUEST_TYPES,
            state="readonly",
            width=18
        )

        type_box.grid(
            row=2,
            column=1,
            sticky="ew",
            pady=4
        )

        type_box.bind(
            "<<ComboboxSelected>>",
            self.show_fields_for_type
        )

        ttk.Separator(form).grid(
            row=3,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=8
        )

        self.fields_frame = ttk.Frame(form)

        self.fields_frame.grid(
            row=4,
            column=0,
            columnspan=2,
            sticky="ew"
        )

        self.fields_frame.columnconfigure(
            1, weight=1
        )

        self.root.bind_all(
            "<MouseWheel>",
            self.on_mousewheel
        )

    def update_role(self, event=None):
        """Select the registered role for a known user."""

        name = self.name_var.get()

        if name in KNOWN_ROLES:

            self.role_var.set(
                KNOWN_ROLES[name]
            )

    def show_fields_for_type(self, event=None):
        """Display fields required by the current request type."""

        for widget in self.fields_frame.winfo_children():

            widget.destroy()

        request_type = self.type_var.get()

        optional = OPTIONAL_BY_TYPE.get(
            request_type,
            []
        )

        for row, field in enumerate(
            FIELDS_BY_TYPE[request_type]
        ):

            label, kind, choices = FIELD_SETTINGS[field]

            variable = self.field_vars[field]

            ttk.Label(
                self.fields_frame,
                text=label
            ).grid(
                row=row,
                column=0,
                sticky="w",
                padx=(0, 6),
                pady=4
            )

            if kind == "choice":

                values = (
                    [""] + choices
                    if field in optional
                    else choices
                )

                widget = ttk.Combobox(
                    self.fields_frame,
                    textvariable=variable,
                    values=values,
                    state="readonly",
                    width=18
                )

            elif kind == "number":

                widget = ttk.Spinbox(
                    self.fields_frame,
                    textvariable=variable,
                    from_=choices[0],
                    to=choices[1],
                    width=18
                )

            else:

                widget = ttk.Entry(
                    self.fields_frame,
                    textvariable=variable,
                    width=18
                )

            widget.grid(
                row=row,
                column=1,
                sticky="ew",
                pady=4
            )

        self.form_canvas.yview_moveto(0)

    def on_mousewheel(self, event):
        """Scroll the input form without affecting input controls."""

        widget = event.widget

        if widget.winfo_class() in (
            "TCombobox",
            "TSpinbox"
        ):

            return

        while widget is not None:

            if widget is self.form_canvas:

                self.form_canvas.yview_scroll(
                    int(-event.delta / 120),
                    "units"
                )

                return

            widget = getattr(
                widget,
                "master",
                None
            )

    def build_dashboard(self, parent):
        """Create the decision dashboard and result tabs."""

        right = ttk.Frame(parent)

        right.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        self.banner = tk.Label(
            right,
            text="Ready for a request",
            bg=LIGHT_GRAY,
            fg=BLACK,
            font=("Segoe UI", 13, "bold"),
            pady=6
        )

        self.banner.pack(fill="x")

        self.reason_label = ttk.Label(
            right,
            text="",
            foreground=CHARCOAL,
            wraplength=650,
            font=("Segoe UI", 9)
        )

        self.reason_label.pack(
            anchor="w",
            padx=8,
            pady=(4, 0)
        )

        self.id_label = ttk.Label(
            right,
            text=" ",
            foreground=GRAY,
            font=("Segoe UI", 8)
        )

        self.id_label.pack(
            anchor="w",
            padx=8,
            pady=3
        )

        summary = ttk.Frame(right)

        summary.pack(
            fill="x",
            padx=5,
            pady=5
        )

        for column in range(3):

            summary.columnconfigure(
                column,
                weight=1,
                uniform="cards"
            )

        self.priority_label = self.create_summary_card(
            summary, 0, "MLP Priority"
        )

        self.confidence_label = self.create_summary_card(
            summary, 1, "Confidence"
        )

        self.eligibility_label = self.create_summary_card(
            summary, 2, "Eligibility"
        )

        self.visual_tabs = ttk.Notebook(right)

        self.visual_tabs.pack(
            fill="both",
            expand=True,
            padx=5,
            pady=5
        )

        # Graphical campus map.
        self.campus_map = CampusMap(
            self.visual_tabs
        )

        self.map_tab = self.campus_map

        self.visual_tabs.add(
            self.map_tab,
            text="Campus Map"
        )

        # Neural network visualization.
        self.ann_visualizer = ANNVisualizer(
            self.visual_tabs
        )

        self.visual_tabs.add(
            self.ann_visualizer,
            text="ANN Visualizer"
        )

        # Final response and module explanations.
        self.results_tab = ttk.Frame(
            self.visual_tabs
        )

        self.visual_tabs.add(
            self.results_tab,
            text="Detailed Results"
        )

        scrollbar = ttk.Scrollbar(
            self.results_tab
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.results_text = tk.Text(
            self.results_tab,
            bg=WHITE,
            fg=BLACK,
            font=("Segoe UI", 10),
            wrap="word",
            relief="flat",
            padx=12,
            pady=12,
            yscrollcommand=scrollbar.set
        )

        self.results_text.pack(
            fill="both",
            expand=True
        )

        scrollbar.config(
            command=self.results_text.yview
        )

        self.results_text.tag_configure(
            "heading",
            font=("Segoe UI", 12, "bold")
        )

        self.results_text.config(
            state="disabled"
        )

    def create_summary_card(self, parent, column, title):
        """Create a compact result summary card."""

        card = tk.Frame(
            parent,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=9,
            pady=5
        )

        card.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=3
        )

        tk.Label(
            card,
            text=title,
            bg=WHITE,
            fg=GRAY,
            font=("Segoe UI", 9)
        ).pack(anchor="w")

        value = tk.Label(
            card,
            text="--",
            bg=WHITE,
            fg=BLACK,
            font=("Segoe UI", 14, "bold")
        )

        value.pack(anchor="w")

        return value

    def set_status(self, message):
        """Update the status bar."""

        self.status_label.config(
            text=message
        )

    def open_module_demo(self):
        """Launch the independent demonstration process."""

        try:

            path = (
                Path(__file__).resolve().parent
                / "module_demo.py"
            )

            if not path.is_file():

                raise FileNotFoundError(
                    "Create module_demo.py in the project root."
                )

            if (
                self.demo_process is not None
                and self.demo_process.poll() is None
            ):

                messagebox.showinfo(
                    "Module Demo",
                    "The module demonstration is already open."
                )

                return

            self.demo_process = subprocess.Popen(
                [sys.executable, str(path)],
                cwd=str(path.parent)
            )

        except Exception as error:

            messagebox.showerror(
                "Module Demo Error",
                str(error)
            )

    def reset_demo_bookings(self):
        """Restore the original in-memory demonstration bookings."""

        confirmed = messagebox.askyesno(
            "Reset Demo Bookings",
            "Reset all bookings in this service-desk session "
            "to the original demonstration state?"
        )

        if confirmed:

            reset_bookings()

            self.clear_results()

            self.set_status(
                "Original demonstration bookings restored."
            )

    def submit(self):
        """Run the existing integrated AI pipeline."""

        values = {
            key: variable.get()
            for key, variable in self.field_vars.items()
        }

        request = build_raw_request(
            self.name_var.get(),
            self.role_var.get(),
            self.type_var.get(),
            values
        )

        trace = {}

        self.ann_visualizer.clear()

        self.set_status("Processing request...")

        self.root.config(cursor="watch")

        self.root.update_idletasks()

        try:

            result = run_pipeline(
                request,
                ann_trace=trace
            )

        except Exception as error:

            trace.clear()

            result = {
                "decision": "error",
                "message": str(error)
            }

        finally:

            self.root.config(cursor="")

        if not isinstance(result, dict):

            result = {
                "decision": "error",
                "message": "Invalid pipeline response."
            }

        self.show_result(
            result,
            trace
        )

        # Keep the actual ANN graph available even if a
        # later module rejected the request.
        if trace and result.get("priority"):

            self.ann_visualizer.show(trace)

        # Show the rejection explanation first.
        if result.get("decision") in (
            "rejected",
            "error"
        ):

            self.visual_tabs.select(
                self.results_tab
            )

        elif trace and result.get("priority"):

            self.visual_tabs.select(
                self.ann_visualizer
            )

        elif result.get("route"):

            self.visual_tabs.select(
                self.map_tab
            )

        else:

            self.visual_tabs.select(
                self.results_tab
            )

        self.set_status(
            "Request processed."
        )

    def show_result(self, result, trace=None):
        """Display actual results and the failing stage."""

        trace = trace or {}

        decision = result.get(
            "decision",
            "error"
        )

        success = decision in (
            "accepted",
            "completed",
            "answered"
        )

        self.banner.config(
            text="FINAL DECISION: " + decision.upper(),
            bg=BLACK if success else LIGHT_GRAY,
            fg=WHITE if success else BLACK
        )

        self.reason_label.config(
            text=get_decision_reason(result)
        )

        self.id_label.config(
            text="Request ID: " + str(
                result.get("request_id", "--")
            )
        )

        priority = result.get("priority") or {}
        eligibility = result.get("eligibility") or {}

        self.priority_label.config(
            text=str(
                priority.get("final_priority", "Not run")
            ).upper()
        )

        # Use the unrounded probability when the trace exists.
        probabilities = trace.get("probabilities")

        if priority and probabilities:

            confidence_text = (
                f"{max(probabilities) * 100:.1f}%"
            )

        elif priority.get("confidence") is not None:

            confidence_text = (
                f"{priority['confidence'] * 100:.0f}%"
            )

        else:

            confidence_text = "--"

        self.confidence_label.config(
            text=confidence_text
        )

        if eligibility:

            if self.type_var.get() == "Eligibility_Check":

                eligibility_text = str(
                    eligibility.get("status", "Unknown")
                ).replace("_", " ").title()

            else:

                eligibility_text = (
                    "Allowed"
                    if eligibility.get("allowed")
                    else "Denied"
                )

        else:

            eligibility_text = "Not run"

        self.eligibility_label.config(
            text=eligibility_text
        )

        self.results_text.config(
            state="normal"
        )

        self.results_text.delete("1.0", "end")

        self.results_text.insert(
            "end",
            "Final Response\n",
            "heading"
        )

        self.results_text.insert(
            "end",
            str(result.get("message", "")) + "\n\n"
        )

        for title, content, _ in build_sections(result):

            self.results_text.insert(
                "end",
                title + "\n",
                "heading"
            )

            self.results_text.insert(
                "end",
                content + "\n\n"
            )

        self.results_text.config(
            state="disabled"
        )

        self.results_text.yview_moveto(0)

        self.draw_map(
            get_route_path(result)
        )

    def draw_map(self, path):
        """Display the actual integrated navigation route."""

        self.route_path = list(path)

        self.campus_map.show_route(
            self.route_path,
            weighted=True
        )

    def clear_results(self):
        """Clear visible results without resetting bookings."""

        self.banner.config(
            text="Ready for a request",
            bg=LIGHT_GRAY,
            fg=BLACK
        )

        self.reason_label.config(text="")

        self.id_label.config(text=" ")

        for label in [
            self.priority_label,
            self.confidence_label,
            self.eligibility_label
        ]:

            label.config(text="--")

        self.results_text.config(
            state="normal"
        )

        self.results_text.delete("1.0", "end")

        self.results_text.insert(
            "end",
            "Submit a request to view the AI results."
        )

        self.results_text.config(
            state="disabled"
        )

        self.ann_visualizer.clear()

        self.draw_map([])

        self.visual_tabs.select(
            self.map_tab
        )

        self.set_status("Ready.")


def main():
    """Launch the Smart Campus AI application."""

    root = tk.Tk()

    SmartCampusApp(root)

    root.mainloop()


if __name__ == "__main__":
    main()