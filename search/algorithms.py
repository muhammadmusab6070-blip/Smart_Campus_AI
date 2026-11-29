# implements 9 search algorithms for campus route finding BFS, A*, and UCS are use for navigation
# DFS, DLS, IDS, Bidirectional BFS, Greedy Best-First, and RBFS are use for comparison
# find_route() function provides a common interface for finding route

from collections import deque
import heapq
import math
import time

from search.campus_graph import (
    CAMPUS_UNWEIGHTED_GRAPH,
    CAMPUS_WEIGHTED_GRAPH,
    calculate_path_cost,
    heuristic,
    validate_node,
)


# helper functions

def _get_neighbors(graph, node):
    # return neighbors with their edge costs for both weighted and unweighted graphs

    result = []

    for entry in graph.get(node, []):
        if isinstance(entry, tuple):
            result.append((entry[0], entry[1]))
        else:
            result.append((entry, 1))

    return result


def _build_result(algorithm_name, path, cost, nodes_expanded, start_time):

    # build a standardized search result dictionary with performance metrics

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)

    if path:
        steps = len(path) - 1
    else:
        steps = 0

    return {
        "algorithm_used": algorithm_name,
        "path": path,
        "cost": cost,
        "steps": steps,
        "nodes_expanded": nodes_expanded,
        "execution_time_ms": elapsed_ms
    }


def bfs(graph, start, goal):
    # BFS: Explores level by level; finds the shortest path in an unweighted graph.
    # Time: O(V + E), Space: O(V)

    start_time = time.perf_counter()
    if start == goal:
        return _build_result("BFS", [start], 0, 0, start_time)

    queue = deque([[start]])
    visited = {start}
    nodes_expanded = 0

    while queue:
        current_path = queue.popleft()
        current_node = current_path[-1]
        nodes_expanded = nodes_expanded + 1

        for neighbor, _ in _get_neighbors(graph, current_node):
            if neighbor in visited:
                continue
            new_path = current_path + [neighbor]
            if neighbor == goal:
                return _build_result("BFS", new_path, len(new_path) - 1, nodes_expanded, start_time)
            visited.add(neighbor)
            queue.append(new_path)

    return _build_result("BFS", [], 0, nodes_expanded, start_time)


def dfs(graph, start, goal):
    # DFS: Explores deeply before backtracking; not guaranteed optimal
    # Time: O(V + E), Space: O(V)

    start_time = time.perf_counter()
    if start == goal:
        return _build_result("DFS", [start], 0, 0, start_time)

    stack = [[start]]
    visited = set()
    nodes_expanded = 0

    while stack:
        current_path = stack.pop()
        current_node = current_path[-1]

        if current_node in visited:
            continue
        visited.add(current_node)
        nodes_expanded += 1

        if current_node == goal:
            cost = calculate_path_cost(current_path, graph)
            return _build_result("DFS", current_path, cost, nodes_expanded, start_time)

        neighbors = _get_neighbors(graph, current_node)
        for neighbor, _ in reversed(neighbors):
            if neighbor not in visited:
                stack.append(current_path + [neighbor])

    return _build_result("DFS", [], 0, nodes_expanded, start_time)


def dls_search(graph, node, goal, path, depth):
    # Recursively searches for the goal within the depth limit and counts visited nodes

    nodes_expanded = 1

    if node == goal:
        return path, nodes_expanded

    if depth == 0:
        return None, nodes_expanded

    for neighbor, cost in _get_neighbors(graph, node):

        if neighbor not in path:

            new_path = path + [neighbor]

            result, count = dls_search(
                graph, neighbor, goal, new_path, depth - 1
            )

            nodes_expanded += count

            if result is not None:
                return result, nodes_expanded

    return None, nodes_expanded


# DLS: Performs DFS up to a fixed depth limit.
# Time: O(b^l), Space: O(l^2) for path copying.

def dls(graph, start, goal, limit=5):

    """Search up to the specified depth and report the route metrics."""
    start_time = time.perf_counter()

    if limit < 0:
        raise ValueError("Depth limit for DLS must be non-negative")

    path, nodes_expanded = dls_search(
        graph, start, goal, [start], limit
    )

    algorithm_name = "DLS (limit=" + str(limit) + ")"

    if path is None:
        path = []
        cost = 0
    else:
        cost = calculate_path_cost(path, graph)

    return _build_result(
        algorithm_name,
        path,
        cost,
        nodes_expanded,
        start_time
    )


def ids(graph, start, goal, max_depth=15):
    # IDS: repeats DLS with increasing depth limits until the goal is found or max_depth is reached

    start_time = time.perf_counter()
    total_expanded = 0

    for depth in range(max_depth + 1):
        dls_result = dls(graph, start, goal, limit=depth)
        total_expanded += dls_result["nodes_expanded"]
        if dls_result["path"]:
            return _build_result(
                "IDS", dls_result["path"], dls_result["cost"], total_expanded, start_time
            )

    return _build_result("IDS", [], 0, total_expanded, start_time)

def reconstruct_meeting_path(meeting_node, forward_parents, backward_parents):
    # Builds the complete path from start to goal through the meeting node

    forward_path = []
    node = meeting_node

    while node is not None:
        forward_path.append(node)
        node = forward_parents[node]

    forward_path.reverse()

    backward_path = []
    node = backward_parents[meeting_node]

    while node is not None:
        backward_path.append(node)
        node = backward_parents[node]

    return forward_path + backward_path

def bidirectional_bfs(graph, start, goal):
    # Bidirectional BFS: Searches from both ends until the searches meet.
    # Time: O(V + E), Space: O(V)

    start_time = time.perf_counter()
    nodes_expanded = 0

    if start == goal:
        return _build_result("Bidirectional BFS", [start], 0, 0, start_time)

    forward_queue = deque([start])
    backward_queue = deque([goal])

    forward_parents = {start: None}
    backward_parents = {goal: None}

    meeting_node = None

    while forward_queue and backward_queue:

        # Search from start
        current = forward_queue.popleft()
        nodes_expanded += 1

        for neighbor, cost in _get_neighbors(graph, current):

            if neighbor not in forward_parents:

                forward_parents[neighbor] = current
                forward_queue.append(neighbor)

                if neighbor in backward_parents:
                    meeting_node = neighbor
                    break

        if meeting_node is not None:
            break

        # Search from goal
        current = backward_queue.popleft()
        nodes_expanded += 1

        for neighbor, cost in _get_neighbors(graph, current):

            if neighbor not in backward_parents:

                backward_parents[neighbor] = current
                backward_queue.append(neighbor)

                if neighbor in forward_parents:
                    meeting_node = neighbor
                    break

        if meeting_node is not None:
            break

    # Build the final path
    if meeting_node is not None:

        path = reconstruct_meeting_path(
            meeting_node, forward_parents, backward_parents
        )

        cost = calculate_path_cost(path, graph)

    else:
        path = []
        cost = 0

    return _build_result(
        "Bidirectional BFS",
        path,
        cost,
        nodes_expanded,
        start_time
    )

def ucs(graph, start, goal):
    # UCS: finds the lowest cost path without using h(n)
    # Time: O((V + E) log V), Space: O(V + E) using a min-heap

    start_time = time.perf_counter()
    if start == goal:
        return _build_result("UCS", [start], 0, 0, start_time)

    priority_queue = [(0, [start])]
    best_costs = {start: 0}
    nodes_expanded = 0

    while priority_queue:
        current_cost, current_path = heapq.heappop(priority_queue)
        current_node = current_path[-1]

        if current_cost > best_costs.get(current_node, math.inf):
            continue

        nodes_expanded += 1
        if current_node == goal:
            return _build_result("UCS", current_path, current_cost, nodes_expanded, start_time)

        for neighbor, edge_weight in _get_neighbors(graph, current_node):
            new_cost = current_cost + edge_weight
            if new_cost < best_costs.get(neighbor, math.inf):
                best_costs[neighbor] = new_cost
                heapq.heappush(priority_queue, (new_cost, current_path + [neighbor]))

    return _build_result("UCS", [], 0, nodes_expanded, start_time)


def greedy_best_first(graph, start, goal, heuristic_fn=heuristic):
    # Greedy BFS: expands the node with the lowest h(n); not guarantee optimal
    # Time: O((V + E) log V), Space: O(V) using a min heap and visited set

    start_time = time.perf_counter()
    if start == goal:
        return _build_result("Greedy Best-First Search", [start], 0, 0, start_time)

    priority_queue = [(heuristic_fn(start, goal), [start])]
    visited = set()
    nodes_expanded = 0

    while priority_queue:
        _, current_path = heapq.heappop(priority_queue)
        current_node = current_path[-1]

        if current_node in visited:
            continue
        visited.add(current_node)
        nodes_expanded += 1

        if current_node == goal:
            cost = calculate_path_cost(current_path, graph)
            return _build_result(
                "Greedy Best-First Search", current_path, cost, nodes_expanded, start_time
            )

        for neighbor, _ in _get_neighbors(graph, current_node):
            if neighbor not in visited:
                heapq.heappush(
                    priority_queue, (heuristic_fn(neighbor, goal), current_path + [neighbor])
                )

    return _build_result("Greedy Best-First Search", [], 0, nodes_expanded, start_time)


def a_star(graph, start, goal, heuristic_fn=heuristic):
    # A*: finds the lowest-cost path using f(n) = g(n) + h(n)
    # Time: O((V + E) log V), Space: O(V + E) using a min-heap and consistent heuristic

    start_time = time.perf_counter()
    if start == goal:
        return _build_result("A*", [start], 0, 0, start_time)

    start_h = heuristic_fn(start, goal)
    priority_queue = [(start_h, 0, [start])]
    best_g_costs = {start: 0}
    nodes_expanded = 0

    while priority_queue:
        _, current_g, current_path = heapq.heappop(priority_queue)
        current_node = current_path[-1]

        if current_g > best_g_costs.get(current_node, math.inf):
            continue

        nodes_expanded += 1
        if current_node == goal:
            return _build_result("A*", current_path, current_g, nodes_expanded, start_time)

        for neighbor, edge_weight in _get_neighbors(graph, current_node):
            tentative_g = current_g + edge_weight
            if tentative_g < best_g_costs.get(neighbor, math.inf):
                best_g_costs[neighbor] = tentative_g
                f_score = tentative_g + heuristic_fn(neighbor, goal)
                heapq.heappush(
                    priority_queue, (f_score, tentative_g, current_path + [neighbor])
                )

    return _build_result("A*", [], 0, nodes_expanded, start_time)


def rbfs(graph, start, goal, heuristic_fn=heuristic):
    # RBFS: recursively explores the best node while tracking alternative f values
    # Time: O(b^m), Space: O(bm)

    start_time = time.perf_counter()
    if start == goal:
        return _build_result("RBFS", [start], 0, 0, start_time)

    nodes_expanded = 0

    def _rbfs_search(current_node, current_path, g_cost, f_value, f_limit):
        """Explore the best successor within the current alternative cost bound."""
        nonlocal nodes_expanded
        nodes_expanded += 1

        if current_node == goal:
            return current_path, g_cost, f_value

        successors = []
        for neighbor, edge_weight in _get_neighbors(graph, current_node):
            if neighbor in current_path:
                continue
            child_g = g_cost + edge_weight
            child_f = max(child_g + heuristic_fn(neighbor, goal), f_value)
            successors.append([child_f, neighbor, child_g])

        if not successors:
            return None, 0, math.inf

        while True:
            successors.sort(key=lambda item: item[0])
            best = successors[0]
            if best[0] > f_limit:
                return None, 0, best[0]

            alternative_f = successors[1][0] if len(successors) > 1 else math.inf
            result_path, result_cost, new_f = _rbfs_search(
                best[1],
                current_path + [best[1]],
                best[2],
                best[0],
                min(f_limit, alternative_f),
            )
            best[0] = new_f
            if result_path is not None:
                return result_path, result_cost, new_f

    found_path, total_cost, _ = _rbfs_search(
        start, [start], 0, heuristic_fn(start, goal), math.inf
    )
    if found_path is None:
        return _build_result("RBFS", [], 0, nodes_expanded, start_time)

    return _build_result("RBFS", found_path, total_cost, nodes_expanded, start_time)


def find_route(source, destination, graph_mode="weighted", use_heuristic=True):
    # Find the campus route using:
    # BFS for unweighted graphs
    # A* for weighted graphs with a heuristic
    # UCS for weighted graphs without a heuristic

    # return the algorithm name, path, cost, and steps

    if not isinstance(graph_mode, str):
        raise ValueError("Parameter 'graph_mode' must be 'weighted' or 'unweighted'.")

    cleaned_mode = graph_mode.strip().lower()
    if cleaned_mode not in ("weighted", "unweighted"):
        raise ValueError(
            f"Invalid graph_mode '{graph_mode}'. Expected 'weighted' or 'unweighted'."
        )

    active_graph = (
        CAMPUS_WEIGHTED_GRAPH if cleaned_mode == "weighted" else CAMPUS_UNWEIGHTED_GRAPH
    )
    valid_source = validate_node(source, active_graph)
    valid_destination = validate_node(destination, active_graph)

    if cleaned_mode == "unweighted":
        full_result = bfs(active_graph, valid_source, valid_destination)
    elif use_heuristic:
        full_result = a_star(active_graph, valid_source, valid_destination)
    else:
        full_result = ucs(active_graph, valid_source, valid_destination)

    return {
        "algorithm_used": full_result["algorithm_used"],
        "path": full_result["path"],
        "cost": full_result["cost"],
        "steps": full_result["steps"],
    }