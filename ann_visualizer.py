"""Responsive monochrome ANN visualizer."""

import tkinter as tk
from tkinter import ttk


class ANNVisualizer(ttk.Frame):
    """Display actual MLP and Perceptron prediction data."""

    def __init__(self, parent):
        """Initialize the ANN visualization panel."""

        super().__init__(parent)

        self.trace = None
        self.stage = 0
        self.animation_job = None

        self.model = tk.StringVar(value="MLP")

        self.configure_styles()

        # Toolbar.
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", padx=10, pady=5)

        ttk.Label(
            toolbar,
            text="Neural Network Visualizer",
            font=("Segoe UI", 11, "bold")
        ).pack(side="left")

        ttk.Button(
            toolbar,
            text="Replay",
            command=self.replay
        ).pack(side="right")

        model_box = ttk.Combobox(
            toolbar,
            textvariable=self.model,
            values=["MLP", "Perceptron"],
            state="readonly",
            width=11
        )

        model_box.pack(side="right", padx=6)

        model_box.bind(
            "<<ComboboxSelected>>",
            self.change_model
        )

        # Fixed information and output sections are packed first.
        # This keeps them visible even when the canvas becomes smaller.
        self.info = tk.Label(
            self,
            text="Hover over neurons or connections.",
            bg="#ffffff",
            fg="#525252",
            anchor="w",
            justify="left",
            height=2,
            font=("Segoe UI", 9)
        )

        self.info.pack(
            side="bottom",
            fill="x",
            padx=10,
            pady=3
        )

        self.output_frame = ttk.Frame(self)

        self.output_frame.pack(
            side="bottom",
            fill="x",
            padx=10,
            pady=4
        )

        self.legend = ttk.Label(
            self,
            text="Solid: Positive | Dashed: Negative | Thickness: Weight magnitude",
            foreground="#525252",
            font=("Segoe UI", 8)
        )

        self.legend.pack(
            side="bottom",
            pady=3
        )

        # Responsive graph canvas.
        self.canvas = tk.Canvas(
            self,
            width=500,
            height=220,
            bg="#fafafa",
            highlightthickness=1,
            highlightbackground="#d4d4d4"
        )

        self.canvas.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=4
        )

        self.canvas.bind(
            "<Configure>",
            self.resize_graph
        )

        self.clear()

    def configure_styles(self):
        """Configure monochrome probability bars."""

        style = ttk.Style()

        style.configure(
            "ANN.Horizontal.TProgressbar",
            background="#262626",
            troughcolor="#e5e5e5",
            bordercolor="#d4d4d4",
            lightcolor="#262626",
            darkcolor="#262626",
            thickness=9
        )

    def clear(self):
        """Clear the previous visualization."""

        self.stop_animation()

        self.trace = None
        self.stage = 0

        self.clear_output()
        self.draw_empty()

        self.info.config(
            text="Submit an ANN-based request."
        )

    def clear_output(self):
        """Remove old probability bars and output labels."""

        for widget in self.output_frame.winfo_children():
            widget.destroy()

    def draw_empty(self):
        """Display an empty graph placeholder."""

        self.canvas.delete("all")

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        self.canvas.create_text(
            width / 2,
            height / 2,
            text="No ANN prediction available",
            fill="#737373",
            font=("Segoe UI", 11)
        )

    def resize_graph(self, event=None):
        """Redraw the graph using the available canvas size."""

        if self.trace:

            self.draw_network(self.stage)

        else:

            self.draw_empty()

        self.info.config(
            wraplength=max(
                self.canvas.winfo_width() - 20,
                100
            )
        )

    def show(self, trace):
        """Display actual ANN trace data."""

        self.clear()

        if not trace:
            return

        self.trace = trace

        self.replay()

    def stop_animation(self):
        """Cancel a previously scheduled animation."""

        if self.animation_job is not None:

            self.after_cancel(
                self.animation_job
            )

            self.animation_job = None

    def destroy(self):
        """Cancel animation before closing the widget."""

        self.stop_animation()

        super().destroy()

    def change_model(self, event=None):
        """Switch between MLP and Perceptron."""

        self.replay()

    def replay(self):
        """Replay the forward propagation animation."""

        self.stop_animation()

        self.clear_output()

        if self.trace:

            self.build_output_panel()

            self.animate(0)

    def animate(self, stage):
        """Reveal one network layer at a time."""

        self.animation_job = None

        if not self.trace:
            return

        self.stage = stage

        self.draw_network(stage)

        last_stage = (
            3 if self.model.get() == "MLP" else 1
        )

        if stage < last_stage:

            self.animation_job = self.after(
                450,
                lambda: self.animate(stage + 1)
            )

        else:

            self.update_output_panel()

    def add_hover(self, item, description):
        """Display actual neuron or connection information."""

        self.canvas.tag_bind(
            item,
            "<Enter>",
            lambda event: self.info.config(
                text=description
            )
        )

        self.canvas.tag_bind(
            item,
            "<Leave>",
            lambda event: self.info.config(
                text="Hover over neurons or connections."
            )
        )

    def draw_network(self, stage):
        """Draw the real ANN architecture and trained weights."""

        canvas = self.canvas
        canvas.delete("all")

        if not self.trace:
            return

        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 200 or height < 120:
            return

        trace = self.trace

        input_names = [
            "Role",
            "Request Type",
            "Severity",
            "Time Sensitivity",
            "Crowd Level",
            "Distance",
            "Eligibility Claim"
        ]

        is_mlp = self.model.get() == "MLP"

        if is_mlp:

            layers = [
                trace["normalized_inputs"],
                trace["hidden1"],
                trace["hidden2"],
                trace["probabilities"]
            ]

            weights = trace["mlp_weights"]
            biases = trace["mlp_biases"]

            layer_names = [
                "Input (7)",
                "Tanh (4)",
                "Tanh (3)",
                "Softmax (4)"
            ]

            output_names = trace["class_labels"]

        else:

            layers = [
                trace["normalized_inputs"],
                [trace["perceptron_output"]]
            ]

            weights = [
                [
                    [weight]
                    for weight in trace["perceptron_weights"]
                ]
            ]

            biases = [
                [trace["perceptron_bias"]]
            ]

            layer_names = [
                "Input (7)",
                "Step (1)"
            ]

            output_names = [
                trace["binary_label"]
            ]

        # Draw a subtle grid.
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

        # Responsive spacing based on real canvas dimensions.
        left = min(145, width * 0.25)
        right = width - min(110, width * 0.24)

        gap = (right - left) / (
            len(layers) - 1
        )

        x_positions = [
            left + index * gap
            for index in range(len(layers))
        ]

        top = 40
        bottom = height - 23

        center_y = (top + bottom) / 2

        spacing = min(
            48,
            (bottom - top) / 6
        )

        radius = min(
            17,
            max(5, spacing / 2 - 2),
            gap / 3
        )

        value_font_size = (
            9 if radius >= 15 else 8
        )

        if radius < 11:
            value_font_size = 6

        positions = []

        for layer_index, layer in enumerate(layers):

            start_y = (
                center_y
                - (len(layer) - 1) * spacing / 2
            )

            layer_positions = []

            for neuron_index in range(len(layer)):

                layer_positions.append((
                    x_positions[layer_index],
                    start_y + neuron_index * spacing
                ))

            positions.append(layer_positions)

            canvas.create_text(
                x_positions[layer_index],
                17,
                text=layer_names[layer_index],
                fill="#404040",
                font=("Segoe UI", 9, "bold")
            )

        # Draw connections before drawing neurons.
        for layer_index, matrix in enumerate(weights):

            for source_index, row in enumerate(matrix):

                for target_index, weight in enumerate(row):

                    x1, y1 = positions[
                        layer_index
                    ][source_index]

                    x2, y2 = positions[
                        layer_index + 1
                    ][target_index]

                    active = stage > layer_index

                    if not active:

                        color = "#e0e0e0"

                    elif weight >= 0:

                        color = "#525252"

                    else:

                        color = "#a3a3a3"

                    line = canvas.create_line(
                        x1, y1,
                        x2, y2,
                        fill=color,
                        width=(
                            0.7 + min(abs(weight), 2.5)
                        ),
                        dash=(
                            (4, 3)
                            if weight < 0
                            else ""
                        )
                    )

                    if active:

                        self.add_hover(
                            line,
                            f"Layer {layer_index + 1} | "
                            f"Neuron {source_index + 1} "
                            f"to {target_index + 1} | "
                            f"Weight: {weight:.5f}"
                        )

        # Draw neurons on top of connections.
        for layer_index, layer in enumerate(layers):

            for neuron_index, value in enumerate(layer):

                x, y = positions[
                    layer_index
                ][neuron_index]

                active = layer_index <= stage

                is_output = (
                    layer_index == len(layers) - 1
                )

                text_color = "#171717"

                if not active:

                    fill = "#f5f5f5"
                    outline = "#d4d4d4"

                elif layer_index == 0:

                    fill = "#ffffff"
                    outline = "#404040"

                elif is_output:

                    winner = max(
                        range(len(layer)),
                        key=lambda index: layer[index]
                    )

                    if neuron_index == winner:

                        fill = "#171717"
                        outline = "#171717"
                        text_color = "#ffffff"

                    else:

                        fill = "#f0f0f0"
                        outline = "#a3a3a3"

                elif value >= 0:

                    fill = "#e5e5e5"
                    outline = "#525252"

                else:

                    fill = "#a3a3a3"
                    outline = "#404040"

                neuron = canvas.create_oval(
                    x - radius,
                    y - radius,
                    x + radius,
                    y + radius,
                    fill=fill,
                    outline=outline,
                    width=1.5
                )

                number = canvas.create_text(
                    x,
                    y,
                    text=(
                        f"{value:.2f}"
                        if active
                        else "..."
                    ),
                    fill=text_color,
                    font=(
                        "Segoe UI",
                        value_font_size,
                        "bold"
                    )
                )

                if layer_index == 0:

                    canvas.create_text(
                        x - radius - 6,
                        y,
                        text=input_names[neuron_index],
                        anchor="e",
                        fill="#404040",
                        font=("Segoe UI", 8)
                    )

                    description = (
                        f"{input_names[neuron_index]} | "
                        f"Raw: "
                        f"{trace['raw_inputs'][neuron_index]:.2f} | "
                        f"Normalized: {value:.5f}"
                    )

                else:

                    bias = biases[
                        layer_index - 1
                    ][neuron_index]

                    description = (
                        f"Layer {layer_index + 1} | "
                        f"Neuron {neuron_index + 1} | "
                        f"Activation: {value:.5f} | "
                        f"Bias: {bias:.5f}"
                    )

                if is_output:

                    output_label = (
                        output_names[neuron_index].upper()
                    )

                    if not is_mlp and not active:
                        output_label = "OUTPUT"

                    canvas.create_text(
                        x + radius + 6,
                        y,
                        text=output_label,
                        anchor="w",
                        fill="#404040",
                        font=("Segoe UI", 8, "bold")
                    )

                if active:

                    self.add_hover(
                        neuron,
                        description
                    )

                    self.add_hover(
                        number,
                        description
                    )

    def build_output_panel(self):
        """Create a separate output panel that stays visible."""

        self.clear_output()

        self.output_title = ttk.Label(
            self.output_frame,
            text=(
                "MLP Output Probabilities"
                if self.model.get() == "MLP"
                else "Perceptron Result"
            ),
            font=("Segoe UI", 10, "bold")
        )

        self.output_title.pack(
            anchor="w",
            pady=(0, 4)
        )

        if self.model.get() == "MLP":

            container = ttk.Frame(
                self.output_frame
            )

            container.pack(fill="x")

            container.columnconfigure(
                0, weight=1
            )

            container.columnconfigure(
                1, weight=1
            )

            self.probability_bars = []
            self.probability_labels = []

            # Compact two-column probability layout.
            for index, label in enumerate(
                self.trace["class_labels"]
            ):

                frame = ttk.Frame(
                    container
                )

                frame.grid(
                    row=index // 2,
                    column=index % 2,
                    sticky="ew",
                    padx=5,
                    pady=3
                )

                frame.columnconfigure(
                    1,
                    weight=1
                )

                ttk.Label(
                    frame,
                    text=label.upper(),
                    width=8,
                    font=("Segoe UI", 8)
                ).grid(
                    row=0,
                    column=0
                )

                bar = ttk.Progressbar(
                    frame,
                    maximum=100,
                    value=0,
                    style="ANN.Horizontal.TProgressbar"
                )

                bar.grid(
                    row=0,
                    column=1,
                    sticky="ew",
                    padx=4
                )

                percent = ttk.Label(
                    frame,
                    text="--",
                    width=7,
                    font=("Segoe UI", 8)
                )

                percent.grid(
                    row=0,
                    column=2
                )

                self.probability_bars.append(bar)
                self.probability_labels.append(percent)

        else:

            self.perceptron_result = ttk.Label(
                self.output_frame,
                text="Forward propagation in progress...",
                font=("Segoe UI", 10)
            )

            self.perceptron_result.pack(
                anchor="w"
            )

    def update_output_panel(self):
        """Display actual model output values."""

        if not self.trace:
            return

        if self.model.get() == "MLP":

            for index, probability in enumerate(
                self.trace["probabilities"]
            ):

                percentage = probability * 100

                self.probability_bars[index]["value"] = (
                    percentage
                )

                self.probability_labels[index].config(
                    text=f"{percentage:.1f}%"
                )

            self.output_title.config(
                text=(
                    "MLP Prediction: "
                    + self.trace["final_priority"].upper()
                )
            )

        else:

            self.perceptron_result.config(
                text=(
                    f"Weighted sum: "
                    f"{self.trace['perceptron_sum']:.4f}  |  "
                    f"Bias: "
                    f"{self.trace['perceptron_bias']:.4f}  |  "
                    f"Output: "
                    f"{self.trace['perceptron_output']}  |  "
                    f"Prediction: "
                    f"{self.trace['binary_label'].upper()}"
                )
            )