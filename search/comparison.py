# run all 9 search algorithms between two locations
# compare path cost, steps, nodes expanded, and execution time

from search.algorithms import (
    a_star,
    bfs,
    bidirectional_bfs,
    dfs,
    dls,
    greedy_best_first,
    ids,
    rbfs,
    ucs,
)
from search.campus_graph import (
    CAMPUS_UNWEIGHTED_GRAPH,
    CAMPUS_WEIGHTED_GRAPH,
    validate_node,
)


def compare_algorithms(source, destination):
    # Run all 9 search algorithms and return a list of result dictionaries

    valid_source = validate_node(source, CAMPUS_WEIGHTED_GRAPH)
    valid_destination = validate_node(destination, CAMPUS_WEIGHTED_GRAPH)

    results = [
        bfs(CAMPUS_UNWEIGHTED_GRAPH, valid_source, valid_destination),
        dfs(CAMPUS_UNWEIGHTED_GRAPH, valid_source, valid_destination),
        dls(CAMPUS_UNWEIGHTED_GRAPH, valid_source, valid_destination, limit=5),
        ids(CAMPUS_UNWEIGHTED_GRAPH, valid_source, valid_destination),
        bidirectional_bfs(CAMPUS_UNWEIGHTED_GRAPH, valid_source, valid_destination),
        ucs(CAMPUS_WEIGHTED_GRAPH, valid_source, valid_destination),
        greedy_best_first(CAMPUS_WEIGHTED_GRAPH, valid_source, valid_destination),
        a_star(CAMPUS_WEIGHTED_GRAPH, valid_source, valid_destination),
        rbfs(CAMPUS_WEIGHTED_GRAPH, valid_source, valid_destination),
    ]
    return results


def print_comparison_table(source, destination):
    # run and display search algorithm results in a comparison table

    results = compare_algorithms(source, destination)
    print(f"\n=== Search Algorithm Comparison: {source} -> {destination} ===")
    header = (
        f"{'Algorithm':<24} | {'Cost':<5} | {'Steps':<5} | "
        f"{'Expanded':<8} | {'Time (ms)':<9} | Path"
    )
    print(header)
    print("-" * len(header) + "-" * 30)

    for entry in results:
        path_text = " -> ".join(entry["path"]) if entry["path"] else "No path found"
        print(
            f"{entry['algorithm_used']:<24} | {entry['cost']:<5} | "
            f"{entry['steps']:<5} | {entry['nodes_expanded']:<8} | "
            f"{entry['execution_time_ms']:<9.4f} | {path_text}"
        )


if __name__ == "__main__":
    print_comparison_table("Hostel", "AI_Lab")