SMART CAMPUS AI — LOCAL ANN VISUALIZER
Target GitHub main commit: 377b98ce337c873753d18b0e1a0b894801231e01

1. Extract all files into one folder (e.g. ann_visualizer_local).
2. Open a terminal at your local Smart_Campus_AI repository root.
3. Run the check (replace the path with the folder you extracted):
   python "C:/path/to/ann_visualizer_local/install_ann_visualizer.py" . --check
4. Apply the changes:
   python "C:/path/to/ann_visualizer_local/install_ann_visualizer.py" .
5. Run:
   python gui_app.py
6. Submit a Full_Service_Request or Urgent_Service_Request. The ANN tab opens.
   Switch between MLP and Perceptron; hover over nodes/edges; replay the animation.
   Campus Map remains accessible. Other request types clear the ANN visualization.
7. Run tests:
   python -m unittest discover -s tests -p test_ann_visualizer_trace.py -v
   python -m unittest discover -s tests -v

The installer modifies ann/priority_model.py, main.py and gui_app.py, and creates
ann_visualizer.py and tests/test_ann_visualizer_trace.py. It checks expected
code blocks, refuses to overwrite new files that already exist, and compiles
all edits before writing. It is not intended to be run twice. Review your local
changes with git diff and git status. No commit or push is performed.

No new dependencies. Uses Tkinter Canvas and existing NumPy models.
The existing priority dictionary retains its three original keys. The optional
ann_trace is attached separately to the GUI's pipeline result only when ANN ran.
Animation is a replay of already-computed results, not live model training.

Validation performed: syntax compilation, matching code anchors inspected on
GitHub, and headless Tkinter smoke test of the new component using deterministic
fixture model data (not the actual trained dataset). Full repository tests and
integrated GUI launch must be run on your local clone because direct GitHub
cloning was unavailable in the execution environment.
