"""Reusable graphical campus map for Smart Campus AI."""

import tkinter as tk
from tkinter import ttk

from search.campus_graph import (
    NODE_COORDINATES,
    CAMPUS_WEIGHTED_GRAPH
)


class CampusMap(ttk.Frame):
    """Display the actual campus graph and calculated routes."""

    def __init__(self, parent):
        """Initialize the campus map interface."""

        super().__init__(parent)

        self.path = []
        self.source = None
        self.destination = None
        self.weighted = True

        self.show_weights = tk.BooleanVar(value=True)

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", padx=10, pady=5)

        ttk.Label(
            toolbar,
            text="Campus Navigation",
            font=("Segoe UI", 12, "bold")
        ).pack(side="left")

        ttk.Checkbutton(
            toolbar,
            text="Show edge costs",
            variable=self.show_weights,
            command=self.redraw
        ).pack(side="right")

        self.canvas = tk.Canvas(
            self,
            bg="#fafafa",
            width=500,
            height=260,
            highlightthickness=1,
            highlightbackground="#d4d4d4"
        )

        self.canvas.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5
        )

        self.legend = ttk.Label(
            self,
            text="S = Source | D = Destination | Bold line = Route",
            foreground="#525252"
        )

        self.legend.pack(pady=3)

        self.canvas.bind(
            "<Configure>",
            self.redraw
        )

    def show_route(
        self,
        path,
        weighted=True,
        source=None,
        destination=None
    ):
        """Display the actual route returned by Search."""

        self.path = list(path or [])

        self.weighted = weighted

        self.source = (
            source
            or (self.path[0] if self.path else None)
        )

        self.destination = (
            destination
            or (self.path[-1] if self.path else None)
        )

        self.redraw()

    def clear(self):
        """Remove the highlighted route."""

        self.show_route([])

    def get_position(self, node, width, height):
        """Convert campus coordinates into canvas coordinates."""

        x, y = NODE_COORDINATES[node]

        padding_x = 65
        padding_y = 45

        usable_width = max(
            width - padding_x * 2,
            1
        )

        usable_height = max(
            height - padding_y * 2,
            1
        )

        return (
            padding_x + x * usable_width / 10,
            padding_y + (5 - y) * usable_height / 5
        )

    def redraw(self, event=None):
        """Redraw the complete campus graph and highlighted path."""

        canvas = self.canvas
        canvas.delete("all")

        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 100 or height < 100:
            return

        # Subtle background grid.
        for x in range(0, width, 30):

            canvas.create_line(
                x, 0, x, height,
                fill="#eeeeee"
            )

        for y in range(0, height, 30):

            canvas.create_line(
                0, y, width, y,
                fill="#eeeeee"
            )

        # Calculate actual node positions.
        positions = {}

        for node in NODE_COORDINATES:

            positions[node] = self.get_position(
                node,
                width,
                height
            )

        # Identify the actual edges used in the returned path.
        route_edges = set()

        for first, second in zip(
            self.path,
            self.path[1:]
        ):

            route_edges.add(
                frozenset((first, second))
            )

        drawn_edges = set()
        edge_labels = []

        # Draw all graph connections.
        for source, neighbors in CAMPUS_WEIGHTED_GRAPH.items():

            for destination, weight in neighbors:

                edge = frozenset(
                    (source, destination)
                )

                if edge in drawn_edges:
                    continue

                drawn_edges.add(edge)

                x1, y1 = positions[source]
                x2, y2 = positions[destination]

                highlighted = edge in route_edges

                canvas.create_line(
                    x1, y1,
                    x2, y2,
                    fill=(
                        "#171717"
                        if highlighted
                        else "#bdbdbd"
                    ),
                    width=(
                        4 if highlighted else 1
                    )
                )

                edge_labels.append((
                    (x1 + x2) / 2,
                    (y1 + y2) / 2,
                    weight if self.weighted else 1,
                    highlighted
                ))

        # Redraw route connections above normal graph edges.
        for first, second in zip(
            self.path,
            self.path[1:]
        ):

            if first not in positions or second not in positions:
                continue

            x1, y1 = positions[first]
            x2, y2 = positions[second]

            canvas.create_line(
                x1, y1,
                x2, y2,
                fill="#171717",
                width=4
            )

        # Display actual edge costs.
        if self.show_weights.get():

            for x, y, weight, highlighted in edge_labels:

                canvas.create_rectangle(
                    x - 9, y - 9,
                    x + 9, y + 9,
                    fill="#ffffff",
                    outline=""
                )

                canvas.create_text(
                    x, y,
                    text=str(weight),
                    fill=(
                        "#171717"
                        if highlighted
                        else "#737373"
                    ),
                    font=("Segoe UI", 8, "bold")
                )

        # Draw campus locations above all connections.
        for node, position in positions.items():

            x, y = position

            fill = "#e5e5e5"
            outline = "#737373"
            text_color = "#171717"
            marker = ""
            radius = 9

            if node in self.path:

                fill = "#525252"
                outline = "#171717"

            if node == self.source:

                fill = "#171717"
                outline = "#171717"
                text_color = "#ffffff"
                radius = 13
                marker = "S"

            if node == self.destination:

                fill = "#ffffff"
                outline = "#171717"
                text_color = "#171717"
                radius = 13

                marker = (
                    "S/D"
                    if node == self.source
                    else "D"
                )

            canvas.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                fill=fill,
                outline=outline,
                width=2
            )

            if marker:

                canvas.create_text(
                    x, y,
                    text=marker,
                    fill=text_color,
                    font=("Segoe UI", 8, "bold")
                )

            label_y = y + radius + 13

            canvas.create_text(
                x,
                label_y,
                text=node.replace("_", "\n"),
                fill="#171717",
                font=("Segoe UI", 8),
                justify="center"
            )

        # Update the map description.
        if self.path:

            self.legend.config(
                text=(
                    "S = Source | D = Destination | "
                    "Bold line = Calculated route"
                )
            )

        elif self.source and self.destination:

            self.legend.config(
                text="No path found between the selected locations."
            )

        else:

            self.legend.config(
                text="Campus graph - No route selected."
            )