# Stores the campus map (nodes, coordinates, edge weights),
# validates location names, and computes the heuristic h(n) used in A*, Greedy Best First and RBFS

import math

NODE_COORDINATES = {
    "Main_Gate": (0, 4),
    "Admin_Block": (3, 5),
    "Student_Services": (6, 5),
    "Exam_Hall": (8, 5),
    "Seminar_Room": (10, 4),
    "Parking": (2, 4),
    "Library": (6, 2),
    "AI_Lab": (9, 2),
    "Bus_Stop": (0, 1),
    "Medical_Center": (1, 1),
    "Cafeteria": (4, 1),
    "Science_Block": (7, 1),
    "Hostel": (2, 0),
}

CAMPUS_WEIGHTED_GRAPH = {
    "Main_Gate": [("Admin_Block", 4), ("Parking", 2), ("Bus_Stop", 1), ("Hostel", 5)],
    "Admin_Block": [("Main_Gate", 4), ("Student_Services", 1), ("Exam_Hall", 2)],
    "Student_Services": [("Admin_Block", 1), ("Library", 2)],
    "Exam_Hall": [("Admin_Block", 2), ("Seminar_Room", 1), ("Science_Block", 3)],
    "Seminar_Room": [("Exam_Hall", 1), ("Science_Block", 2)],
    "Parking": [("Main_Gate", 2), ("Bus_Stop", 2), ("Science_Block", 3)],
    "Library": [("Student_Services", 2), ("Cafeteria", 2), ("AI_Lab", 3)],
    "AI_Lab": [("Library", 3), ("Science_Block", 1)],
    "Bus_Stop": [("Main_Gate", 1), ("Parking", 2), ("Medical_Center", 2)],
    "Medical_Center": [("Bus_Stop", 2), ("Hostel", 3)],
    "Cafeteria": [("Hostel", 2), ("Library", 2), ("Science_Block", 3)],
    "Science_Block": [
        ("Parking", 3),
        ("Exam_Hall", 3),
        ("Seminar_Room", 2),
        ("Cafeteria", 3),
        ("AI_Lab", 1),
    ],
    "Hostel": [("Main_Gate", 5), ("Medical_Center", 3), ("Cafeteria", 2)],
}

CAMPUS_UNWEIGHTED_GRAPH = {
    "Main_Gate": ["Admin_Block", "Parking", "Bus_Stop", "Hostel"],
    "Admin_Block": ["Main_Gate", "Student_Services", "Exam_Hall"],
    "Student_Services": ["Admin_Block", "Library"],
    "Exam_Hall": ["Admin_Block", "Seminar_Room", "Science_Block"],
    "Seminar_Room": ["Exam_Hall", "Science_Block"],
    "Parking": ["Main_Gate", "Bus_Stop", "Science_Block"],
    "Library": ["Student_Services", "Cafeteria", "AI_Lab"],
    "AI_Lab": ["Library", "Science_Block"],
    "Bus_Stop": ["Main_Gate", "Parking", "Medical_Center"],
    "Medical_Center": ["Bus_Stop", "Hostel"],
    "Cafeteria": ["Hostel", "Library", "Science_Block"],
    "Science_Block": ["Parking", "Exam_Hall", "Seminar_Room", "Cafeteria", "AI_Lab"],
    "Hostel": ["Main_Gate", "Medical_Center", "Cafeteria"]
}

HEURISTIC_SCALE = 0.3

def validate_node(node_name, graph=CAMPUS_WEIGHTED_GRAPH):

    # Check if the location name is not empty and exists in the graph
    # Accept uppercase or lowercase names and return the original location name
    # Raise ValueError if the location is not found

    if not isinstance(node_name, str) or not node_name.strip():
        raise ValueError("Location name must be a non-empty string.")

    cleaned_name = node_name.strip().replace(" ", "_")
    for valid_node in graph:
        if valid_node.lower() == cleaned_name.lower():
            return valid_node

    available = ", ".join(sorted(graph.keys()))

    raise ValueError("Unknown campus location: " + node_name + ". Valid locations: " + str(available))


def heuristic(node, goal, coordinates=NODE_COORDINATES):
    # Calculate the straight-line distance between the current node and the goal

    if node not in coordinates or goal not in coordinates:
        raise ValueError(f"Coordinates missing for '{node}' or '{goal}'.")

    x1, y1 = coordinates[node]
    x2, y2 = coordinates[goal]
    euclidean_distance = math.hypot(x2 - x1, y2 - y1)

    return round(HEURISTIC_SCALE * euclidean_distance, 4)


def get_edge_weight(source, target, graph=CAMPUS_WEIGHTED_GRAPH):
    # Return the edge weight, 1 for an unweighted graph or raise ValueError if no direct edge exists

    neighbors = graph.get(source, [])
    for entry in neighbors:
        if isinstance(entry, tuple):
            neighbor, weight = entry
            if neighbor == target:
                return weight

        elif entry == target:
            return 1

    raise ValueError("No direct edge between '" + source + "' and '" + target + "'.")


def calculate_path_cost(path, graph=CAMPUS_WEIGHTED_GRAPH):

    # Calculate the total cost along a list of nodes in the given graph.

    if not path or len(path) < 2:
        return 0

    total_cost = 0

    for index in range(len(path) - 1):
        total_cost = total_cost + get_edge_weight(path[index], path[index + 1], graph)

    return total_cost