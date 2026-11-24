# unit tests Search & Navigation module

import unittest

from search.algorithms import (
    a_star,
    bfs,
    find_route,
    ucs,
)
from search.campus_graph import CAMPUS_WEIGHTED_GRAPH
from search.comparison import compare_algorithms


class TestSearchModule(unittest.TestCase):
    # tests covering BFS, UCS, A*, comparison algorithms, and edge cases

    def test_operational_astar_hostel_to_ai_lab(self):
        # Verify A* the route of Hostel to AI_Lab with cost 6 and step 3

        result = find_route("Hostel", "AI_Lab", graph_mode="weighted")
        self.assertEqual(
            result,
            {
                "algorithm_used": "A*",
                "path": ["Hostel", "Cafeteria", "Science_Block", "AI_Lab"],
                "cost": 6,
                "steps": 3,
            },
        )

    def test_operational_ucs_fallback(self):
        # verify UCS fallback finds the exact same minimum cost on weighted graph

        result = find_route("Hostel", "AI_Lab", graph_mode="weighted", use_heuristic=False)
        self.assertEqual(result["algorithm_used"], "UCS")
        self.assertEqual(result["cost"], 6)
        self.assertEqual(result["path"][0], "Hostel")
        self.assertEqual(result["path"][-1], "AI_Lab")

    def test_operational_bfs_unweighted(self):
        # verify BFS is selected for unweighted mode and returns fewest steps
        result = find_route("Hostel", "AI_Lab", graph_mode="unweighted")
        self.assertEqual(result["algorithm_used"], "BFS")
        self.assertEqual(result["steps"], 3)
        self.assertEqual(result["cost"], 3)

    def test_same_source_and_destination(self):
        # verify source == destination returns 0 cost and 0 steps
        result = find_route("AI_Lab", "AI_Lab", graph_mode="weighted")
        self.assertEqual(result["path"], ["AI_Lab"])
        self.assertEqual(result["cost"], 0)
        self.assertEqual(result["steps"], 0)

    def test_unreachable_node_in_disconnected_graph(self):
        # verify unreachable goal returns empty path gracefully
        disconnected_graph = {
            "A": [("B", 1)],
            "B": [("A", 1)],
            "C": [],
        }
        self.assertEqual(bfs(disconnected_graph, "A", "C")["path"], [])
        self.assertEqual(ucs(disconnected_graph, "A", "C")["path"], [])
        self.assertEqual(a_star(disconnected_graph, "A", "C", heuristic_fn=lambda n, g: 0)["path"], [])

    def test_invalid_node_and_mode_raise_value_error(self):
        # verify invalid campus nodes and graph modes raise clear ValueError

        with self.assertRaises(ValueError):
            find_route("Unknown_Place", "AI_Lab")
        with self.assertRaises(ValueError):
            find_route("Hostel", "AI_Lab", graph_mode="invalid_mode")

    def test_all_nine_comparison_algorithms(self):
        # verify all 9 comparison algorithms complete and reach AI_Lab from Hostel
        results = compare_algorithms("Hostel", "AI_Lab")
        self.assertEqual(len(results), 9)
        for entry in results:
            self.assertTrue(len(entry["path"]) >= 2, f"{entry['algorithm_used']} failed")
            self.assertEqual(entry["path"][0], "Hostel")
            self.assertEqual(entry["path"][-1], "AI_Lab")
        # Also ensure CAMPUS_WEIGHTED_GRAPH has all 13 nodes
        self.assertEqual(len(CAMPUS_WEIGHTED_GRAPH), 13)


if __name__ == "__main__":
    unittest.main()