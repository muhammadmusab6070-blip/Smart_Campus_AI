"""
gui_app.py
Simple Tkinter user interface for the Smart Campus AI service desk.

What it does
  1. Shows ONE form. The fields change when the request type changes
     (the same fields the CLI asks for).
  2. Sends the form data to main.run_pipeline(), the SAME function the CLI
     uses. So Input, Router, ANN, Logic/KB, CSP, Search and the Final
     Response all run exactly as in the command-line version.
  3. Shows the final decision, message, priority, eligibility, assignment,
     route and a small campus map with the route highlighted.

Run from the project root:  python gui_app.py
Tkinter is part of Python, so nothing needs to be installed.
"""

import tkinter as tk
from tkinter import ttk

from main import run_pipeline

# If preprocess_request() complains about numbers, change this to False.
# True  = numbers are sent as text, exactly like input() gives them in the CLI.
# False = numbers (slot, severity, ...) are sent as integers.
SEND_NUMBERS_AS_TEXT = True

REQUEST_TYPES = ["Navigation_Only", "Eligibility_Check", "Booking_or_Scheduling",
                 "Urgent_Service_Request", "Full_Service_Request"]
ROLES = ["student", "instructor", "staff"]
CATEGORIES = ["AI_Lab_Support", "Viva", "Access", "Maintenance"]
SLOTS = ["1", "2", "3", "4"]
GROUP_IDS = ["G1", "G2", "G3", "G4", "G5", "G6"]

# Node names and positions copied from the campus graph picture in PROJECT.pdf.
NODE_POSITIONS = {
    "Main_Gate": (0, 4), "Parking": (2, 4), "Admin_Block": (3, 5),
    "Student_Services": (6, 5), "Exam_Hall": (8, 5), "Seminar_Room": (10, 4),
    "Library": (6, 2), "AI_Lab": (9, 2), "Science_Block": (7, 1),
    "Cafeteria": (4, 1), "Hostel": (2, 0), "Medical_Center": (1, 1),
    "Bus_Stop": (0, 1),
}
LOCATIONS = sorted(NODE_POSITIONS)

# Which fields are shown for each request type (same as the CLI form).
FIELDS_BY_TYPE = {
    "Navigation_Only": ["current_location", "destination"],
    "Eligibility_Check": ["query"],
    "Booking_or_Scheduling": ["category", "preferred_slot", "group_id", "current_location"],
    "Urgent_Service_Request": ["category", "current_location", "severity",
                               "time_sensitivity", "crowd_level", "preferred_slot"],
    "Full_Service_Request": ["category", "current_location", "preferred_slot", "severity",
                             "time_sensitivity", "crowd_level", "description_note"],
}

# Fields that may stay empty for a request type.
OPTIONAL_BY_TYPE = {
    "Booking_or_Scheduling": ["group_id", "current_location"],
    "Urgent_Service_Request": ["preferred_slot"],
    "Full_Service_Request": ["description_note"],
}

NUMBER_FIELDS = ["preferred_slot", "severity", "time_sensitivity", "crowd_level"]

# field name -> (label, kind of widget, list of choices)
FIELD_SETTINGS = {
    "current_location": ("Current location", "choice", LOCATIONS),
    "destination": ("Destination", "choice", LOCATIONS),
    "query": ("Logic query", "text", None),
    "category": ("Category", "choice", CATEGORIES),
    "preferred_slot": ("Preferred slot (1-4)", "choice", SLOTS),
    "group_id": ("Group ID", "choice", GROUP_IDS),
    "severity": ("Severity (1-10)", "number", None),
    "time_sensitivity": ("Time sensitivity (1-10)", "number", None),
    "crowd_level": ("Crowd level (1-10)", "number", None),
    "description_note": ("Description note", "text", None),
}

# The form starts with the example request from the project handout.
DEFAULT_VALUES = {
    "current_location": "Hostel", "destination": "AI_Lab", "category": "AI_Lab_Support",
    "preferred_slot": "2", "severity": "8", "time_sensitivity": "9", "crowd_level": "5",
    "query": "UsesLab(DrKhan, Lab1)",
    "description_note": "Need urgent help before practical evaluation.",
}

DECISION_COLORS = {"accepted": "#1b7f3b", "completed": "#1b7f3b", "answered": "#1b7f3b",
                   "rejected": "#b3261e", "error": "#b3261e"}
HEADER_COLOR = "#1f3a5f"
ACCENT_COLOR = "#2563eb"


def load_known_names():
    """
    Returns the names that exist in the Knowledge Base, so the name box can
    suggest them. If the list cannot be read, a small default list is used.
    """
    try:
        from logic.knowledge_base import get_default_facts
        names = set()
        for fact in get_default_facts():
            if fact[0] in ("Student", "Staff", "Teaches"):
                names.add(fact[1])
        if len(names) > 0:
            return sorted(names)
    except Exception:
        pass
    return ["Ali", "DrKhan", "Sara"]


def build_raw_request(name, role, request_type, values):
    """
    Builds the raw request dictionary from the form values.
    Only the fields that belong to the chosen request type are included.
    Empty optional fields are left out. Empty required fields are kept empty
    so that preprocessing can show its normal validation message.
    """
    raw = {"name": str(name).strip(), "role": str(role).strip(),
           "request_type": request_type}
    optional_fields = OPTIONAL_BY_TYPE.get(request_type, [])

    for field_name in FIELDS_BY_TYPE.get(request_type, []):
        value = str(values.get(field_name, "")).strip()
        if value == "" and field_name in optional_fields:
            continue
        if (field_name in NUMBER_FIELDS and not SEND_NUMBERS_AS_TEXT
                and value.lstrip("-").isdigit()):
            value = int(value)
        raw[field_name] = value
    return raw


def format_priority(priority):
    """
    Turns the PRIORITY dictionary into readable text.
    """
    lines = []
    if priority.get("binary_priority") is not None:
        lines.append("Perceptron (urgent / not urgent): " + str(priority["binary_priority"]))
    if priority.get("final_priority") is not None:
        lines.append("MLP final priority: " + str(priority["final_priority"]))
    confidence = priority.get("confidence")
    if confidence is not None:
        try:
            lines.append("Confidence: " + format(float(confidence) * 100, ".0f") + "%")
        except (TypeError, ValueError):
            lines.append("Confidence: " + str(confidence))
    return "\n".join(lines)


def format_eligibility(eligibility):
    """
    Turns the eligibility dictionary into readable text.
    """
    lines = []
    if "allowed" in eligibility:
        lines.append("Allowed: " + ("Yes" if eligibility["allowed"] else "No"))
    if "entailed" in eligibility:
        lines.append("Entailed by the knowledge base: " + ("Yes" if eligibility["entailed"] else "No"))
    if eligibility.get("explanation"):
        lines.append(str(eligibility["explanation"]))
    return "\n".join(lines)


def format_assignment(assignment):
    """
    Turns the assignment dictionary into readable text.
    """
    room = assignment.get("room", assignment.get("assigned_room", ""))
    slot = assignment.get("slot", assignment.get("assigned_slot", ""))
    return "Room: " + str(room) + "\nSlot: " + str(slot)


def get_route_path(result):
    """
    Returns the list of places of the route from the final result (or []).
    """
    route = result.get("route")
    if isinstance(route, dict) and isinstance(route.get("path"), list):
        return route["path"]
    return []


def format_route(route):
    """
    Turns the route dictionary into readable text.
    """
    lines = []
    facts = []
    algorithm = route.get("algorithm", route.get("algorithm_used"))
    if algorithm:
        facts.append("Algorithm: " + str(algorithm))
    if route.get("cost") is not None:
        facts.append("Cost: " + str(route["cost"]))
    if route.get("steps") is not None:
        facts.append("Steps: " + str(route["steps"]))
    if len(facts) > 0:
        lines.append("     ".join(facts))
    if route.get("path"):
        lines.append("Path: " + "  ->  ".join(str(place) for place in route["path"]))
    return "\n".join(lines)


def build_sections(result):
    """
    Returns a list of (title, text, is_wide) for every part of the result that
    exists. Parts that were not produced (for example no route) are skipped.
    Short parts (is_wide False) are shown side by side, long parts use a full row.
    """
    sections = []
    builders = [("priority", "Priority (ANN)", format_priority, False),
                ("assignment", "Assignment (CSP)", format_assignment, False),
                ("eligibility", "Eligibility (Logic / KB)", format_eligibility, True),
                ("route", "Route (Search)", format_route, True)]
    for key, title, formatter, is_wide in builders:
        part = result.get(key)
        if isinstance(part, dict) and len(part) > 0:
            sections.append((title, formatter(part), is_wide))
    return sections


class SmartCampusApp:
    """
    The main window of the Smart Campus AI user interface.
    """

    def __init__(self, root):
        """
        Creates the window, the form variables and all widgets.
        """
        self.root = root
        self.known_names = load_known_names()
        root.title("Smart Campus AI - Service Desk")
        root.geometry("1180x780")
        root.minsize(1100, 720)
        try:
            root.state("zoomed")
        except tk.TclError:
            pass

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Accent.TButton", background=ACCENT_COLOR, foreground="white",
                        font=("Segoe UI", 10, "bold"), padding=8)
        style.map("Accent.TButton", background=[("active", "#1d4ed8")])
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))

        self.name_var = tk.StringVar(value=self.known_names[0])
        self.role_var = tk.StringVar(value="student")
        self.type_var = tk.StringVar(value="Full_Service_Request")
        self.field_vars = {}
        for field_name in FIELD_SETTINGS:
            self.field_vars[field_name] = tk.StringVar(value=DEFAULT_VALUES.get(field_name, ""))

        self.build_layout()
        self.fix_form_width()
        self.show_fields_for_type()
        self.clear_results()

    def fix_form_width(self):
        """
        Measures the form for every request type and keeps the left column as
        wide as the widest one. Then the result area never shifts sideways
        when the request type changes.
        """
        widest = 0
        for request_type in REQUEST_TYPES:
            self.type_var.set(request_type)
            self.show_fields_for_type()
            self.root.update_idletasks()
            widest = max(widest, self.form_box.winfo_reqwidth())
        self.type_var.set("Full_Service_Request")
        self.body.columnconfigure(0, minsize=widest + 10)   # +10 = gap next to the form

    def build_layout(self):
        """
        Builds the header, the form (left) and the result area (right).
        """
        header = tk.Frame(self.root, bg=HEADER_COLOR)
        header.pack(fill="x")
        tk.Label(header, text="Smart Campus AI Service Desk", bg=HEADER_COLOR, fg="white",
                 font=("Segoe UI", 16, "bold")).pack(side="left", padx=16, pady=10)
        tk.Label(header, text="Request  ->  Router  ->  ANN / Logic / CSP / Search  ->  one answer",
                 bg=HEADER_COLOR, fg="#c7d2fe", font=("Segoe UI", 10)).pack(side="right", padx=16)

        self.status_label = ttk.Label(self.root, text="Ready.", relief="sunken", anchor="w", padding=4)
        self.status_label.pack(fill="x", side="bottom")

        body = ttk.Frame(self.root, padding=10)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.body = body

        # ---- left side: the form ----
        form_box = ttk.LabelFrame(body, text="New request", padding=12)
        form_box.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.form_box = form_box
        form_box.columnconfigure(0, minsize=175)

        ttk.Label(form_box, text="Name *").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Combobox(form_box, textvariable=self.name_var, values=self.known_names,
                     width=30).grid(row=0, column=1, pady=4)
        ttk.Label(form_box, text="Role *").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(form_box, textvariable=self.role_var, values=ROLES, width=30,
                     state="readonly").grid(row=1, column=1, pady=4)
        ttk.Label(form_box, text="Request type *").grid(row=2, column=0, sticky="w", pady=4)
        type_box = ttk.Combobox(form_box, textvariable=self.type_var, values=REQUEST_TYPES,
                                width=30, state="readonly")
        type_box.grid(row=2, column=1, pady=4)
        type_box.bind("<<ComboboxSelected>>", self.show_fields_for_type)

        ttk.Separator(form_box).grid(row=3, column=0, columnspan=2, sticky="ew", pady=8)
        self.fields_frame = ttk.Frame(form_box)
        self.fields_frame.grid(row=4, column=0, columnspan=2, sticky="ew")
        self.fields_frame.columnconfigure(0, minsize=175)

        button_row = ttk.Frame(form_box)
        button_row.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        ttk.Button(button_row, text="Submit request", style="Accent.TButton",
                   command=self.submit).pack(side="left", fill="x", expand=True)
        ttk.Button(button_row, text="Clear result", command=self.clear_results).pack(side="left", padx=(8, 0))

        ttk.Label(form_box, text="* required field", foreground="#6b7280").grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(10, 0))

        # ---- right side: the result (with scrollbar) ----
        result_holder = ttk.Frame(body)
        result_holder.grid(row=0, column=1, sticky="nsew")
        result_holder.rowconfigure(0, weight=1)
        result_holder.columnconfigure(0, weight=1)
        self.result_holder = result_holder

        page_color = ttk.Style().lookup("TFrame", "background")
        self.result_canvas = tk.Canvas(result_holder, highlightthickness=0,
                                       bg=page_color, yscrollincrement=20)
        result_scrollbar = ttk.Scrollbar(result_holder, orient="vertical",
                                         command=self.result_canvas.yview)
        self.result_canvas.configure(yscrollcommand=result_scrollbar.set)
        self.result_canvas.grid(row=0, column=0, sticky="nsew")
        result_scrollbar.grid(row=0, column=1, sticky="ns")

        result_box = ttk.Frame(self.result_canvas)
        result_window = self.result_canvas.create_window((0, 0), window=result_box, anchor="nw")
        result_box.bind("<Configure>", lambda event: self.result_canvas.configure(
            scrollregion=self.result_canvas.bbox("all")))
        self.result_canvas.bind("<Configure>", lambda event: self.result_canvas.itemconfigure(
            result_window, width=event.width))
        self.root.bind_all("<MouseWheel>", self.on_mousewheel)

        # The map sits directly under the banner. Everything above it has a fixed
        # height, so the map keeps the SAME place and size before and after a result.
        self.banner = tk.Label(result_box, text="", font=("Segoe UI", 15, "bold"), fg="white", pady=6)
        self.banner.pack(fill="x")
        self.id_label = ttk.Label(result_box, text=" ", foreground="#6b7280")
        self.id_label.pack(anchor="w", pady=(2, 2))

        map_box = ttk.LabelFrame(result_box, text="Campus map", padding=6)
        map_box.pack(fill="x")
        self.map_canvas = tk.Canvas(map_box, width=620, height=225, bg="white",
                                    highlightthickness=0)
        self.map_canvas.pack()

        # Message and detail boxes are below the map and may grow freely.
        self.message_label = ttk.Label(result_box, text="", wraplength=600, font=("Segoe UI", 11))
        self.message_label.pack(anchor="w", pady=(6, 4))

        self.details_frame = ttk.Frame(result_box)
        self.details_frame.pack(fill="x")
        self.details_frame.columnconfigure(0, weight=1, uniform="details")
        self.details_frame.columnconfigure(1, weight=1, uniform="details")

    def show_fields_for_type(self, event=None):
        """
        Shows only the fields that belong to the chosen request type.
        Required fields are marked with *, optional ones with (optional).
        """
        for widget in self.fields_frame.winfo_children():
            widget.destroy()

        request_type = self.type_var.get()
        optional_fields = OPTIONAL_BY_TYPE.get(request_type, [])
        row = 0
        for field_name in FIELDS_BY_TYPE[request_type]:
            label_text, kind, choices = FIELD_SETTINGS[field_name]
            is_optional = field_name in optional_fields
            label_text = label_text + (" (optional)" if is_optional else " *")
            variable = self.field_vars[field_name]
            ttk.Label(self.fields_frame, text=label_text).grid(row=row, column=0, sticky="w", pady=4)

            if kind == "choice":
                values = ([""] + choices) if is_optional else choices
                widget = ttk.Combobox(self.fields_frame, textvariable=variable, values=values,
                                      width=30, state="readonly")
            elif kind == "number":
                widget = ttk.Spinbox(self.fields_frame, textvariable=variable, from_=1, to=10, width=29)
            else:
                widget = ttk.Entry(self.fields_frame, textvariable=variable, width=32)
            widget.grid(row=row, column=1, pady=4, sticky="w")
            row += 1

        self.set_status("Fill the form and press 'Submit request'.")
    def on_mousewheel(self, event):
        """
        Scrolls the result area with the mouse wheel, only when the mouse
        is over the result area (so the form drop-downs are not affected).
        """
        try:
            widget = self.root.winfo_containing(event.x_root, event.y_root)
        except KeyError:
            return
        while widget is not None:
            if widget is self.result_holder:
                if self.result_canvas.yview() != (0.0, 1.0):
                    self.result_canvas.yview_scroll(int(-event.delta / 120), "units")
                return
            widget = widget.master
    def set_status(self, text):
        """
        Shows a short message in the status bar.
        """
        self.status_label.config(text=text)

    def submit(self):
        """
        Sends the form to main.run_pipeline() and shows the result.
        Any unexpected error is shown on screen instead of crashing the window.
        """
        values = {name: variable.get() for name, variable in self.field_vars.items()}
        raw_request = build_raw_request(self.name_var.get(), self.role_var.get(),
                                        self.type_var.get(), values)

        self.set_status("Processing request...")
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            result = run_pipeline(raw_request)
        except Exception as error:
            result = {"request_id": "", "decision": "error",
                      "message": "Unexpected error: " + type(error).__name__ + ": " + str(error)}
        finally:
            self.root.config(cursor="")

        self.show_result(result)
        self.set_status("Done.")

    def show_result(self, result):
        """
        Displays decision, message, each result section and the route map.
        """
        if not isinstance(result, dict):
            result = {"decision": "error", "message": str(result)}

        decision = str(result.get("decision", "")).lower()
        self.banner.config(text=(decision.upper() or "NO DECISION"),
                           bg=DECISION_COLORS.get(decision, "#4b5563"))
        request_id = result.get("request_id", "")
        self.id_label.config(text=("Request ID: " + str(request_id)) if request_id else " ")
        self.message_label.config(text=str(result.get("message", "")))

        for widget in self.details_frame.winfo_children():
            widget.destroy()
        sections = build_sections(result)
        short_count = len([section for section in sections if not section[2]])
        next_row = 1 if short_count > 0 else 0
        short_column = 0
        for title, text, is_wide in sections:
            box = ttk.LabelFrame(self.details_frame, text=title, padding=6)
            if is_wide:
                box.grid(row=next_row, column=0, columnspan=2, sticky="ew", pady=3)
                next_row += 1
                wrap = 590
            else:
                span = 2 if short_count == 1 else 1
                box.grid(row=0, column=short_column, columnspan=span, sticky="nsew",
                         padx=(0, 6) if short_column == 0 and span == 1 else 0, pady=3)
                short_column += 1
                wrap = 590 if span == 2 else 280
            ttk.Label(box, text=text, wraplength=wrap, justify="left").pack(anchor="w")

        self.draw_map(get_route_path(result))

    def clear_results(self):
        """
        Empties the result area and shows the plain campus map.
        """
        self.banner.config(text="No request yet", bg="#6b7280")
        self.id_label.config(text=" ")
        self.message_label.config(text="Submit a request to see the answer here.")
        for widget in self.details_frame.winfo_children():
            widget.destroy()
        self.draw_map([])

    def map_point(self, x_value, y_value):
        """
        Converts a campus grid position into canvas pixel coordinates.
        """
        return 40 + x_value * 54, 22 + (5 - y_value) * 33

    def draw_map(self, path):
        """
        Draws all campus places. Places on the route are orange, the start is
        green and the destination is red. The route is drawn as a thick line.
        """
        canvas = self.map_canvas
        canvas.delete("all")

        for first, second in zip(path, path[1:]):
            if first in NODE_POSITIONS and second in NODE_POSITIONS:
                x1, y1 = self.map_point(*NODE_POSITIONS[first])
                x2, y2 = self.map_point(*NODE_POSITIONS[second])
                canvas.create_line(x1, y1, x2, y2, width=5, fill="#f59e0b")

        for place, position in NODE_POSITIONS.items():
            x_pixel, y_pixel = self.map_point(*position)
            color = "#9ca3af"
            if place in path:
                color = "#f59e0b"
            if len(path) > 0 and place == path[0]:
                color = "#16a34a"
            if len(path) > 0 and place == path[-1]:
                color = "#dc2626"
            canvas.create_oval(x_pixel - 8, y_pixel - 8, x_pixel + 8, y_pixel + 8,
                               fill=color, outline="#374151")
            canvas.create_text(x_pixel, y_pixel + 20, text=place.replace("_", "\n"),
                               font=("Segoe UI", 7), fill="#111827")

        if len(path) == 0:
            canvas.create_text(310, 8, text="No route requested", font=("Segoe UI", 8), fill="#6b7280")
        else:
            canvas.create_text(310, 8, text="green = start    orange = route    red = destination",
                               font=("Segoe UI", 8), fill="#6b7280")


def main():
    """
    Opens the window and waits for the user.
    """
    root = tk.Tk()
    SmartCampusApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()