import time
from wiki_api import get_outgoing_links_cached, get_backlinks_cached, article_exists


MAX_DEPTH = 3
TIMEOUT_SECONDS = 300


def find_path(start, end):
    if not article_exists(start):
        return {"success": False, "reason": "Article not found"}
    if not article_exists(end):
        return {"success": False, "reason": "Article not found"}

    if start == end:
        return {"success": True, "path": [start], "explored_nodes": 0}

    start_time = time.time()
    explored_nodes = 0

    forward_parents = {start: None}
    backward_parents = {end: None}

    forward_frontier = {start}
    backward_frontier = {end}

    for depth in range(1, MAX_DEPTH + 1):
        if time.time() - start_time > TIMEOUT_SECONDS:
            return {
                "success": False,
                "reason": "Search timeout",
                "explored_nodes": explored_nodes,
            }

        # Expand forward frontier
        new_forward = set()
        for node in forward_frontier:
            if time.time() - start_time > TIMEOUT_SECONDS:
                return {
                    "success": False,
                    "reason": "Search timeout",
                    "explored_nodes": explored_nodes,
                }
            links = get_outgoing_links_cached(node)
            explored_nodes += 1
            for link in links:
                if link not in forward_parents:
                    forward_parents[link] = node
                    new_forward.add(link)
                    if link in backward_parents:
                        return _build_result(link, forward_parents, backward_parents, explored_nodes)
        forward_frontier = new_forward

        # Expand backward frontier
        new_backward = set()
        for node in backward_frontier:
            if time.time() - start_time > TIMEOUT_SECONDS:
                return {
                    "success": False,
                    "reason": "Search timeout",
                    "explored_nodes": explored_nodes,
                }
            links = get_backlinks_cached(node)
            explored_nodes += 1
            for link in links:
                if link not in backward_parents:
                    backward_parents[link] = node
                    new_backward.add(link)
                    if link in forward_parents:
                        return _build_result(link, forward_parents, backward_parents, explored_nodes)
        backward_frontier = new_backward

    return {
        "success": False,
        "reason": "No path found within depth limit",
        "explored_nodes": explored_nodes,
    }


def _build_result(meeting, forward_parents, backward_parents, explored_nodes):
    # Trace from meeting point back to start
    forward_path = []
    node = meeting
    while node is not None:
        forward_path.append(node)
        node = forward_parents[node]
    forward_path.reverse()

    # Trace from meeting point forward to end
    node = backward_parents[meeting]
    while node is not None:
        forward_path.append(node)
        node = backward_parents[node]

    return {
        "success": True,
        "path": forward_path,
        "explored_nodes": explored_nodes,
    }
