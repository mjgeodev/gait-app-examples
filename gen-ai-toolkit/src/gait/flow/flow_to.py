from __future__ import annotations

from typing import Literal

from .flow_base import Node
from .flow_cnode import CNode
from .flow_pnode import PNode


def flow_to_mermaid(
        start_node: Node,
        direction: Literal["LR", "TD"] = "LR",
        display: bool = True,
) -> str | None:
    """Display mermaid Markdown of the internal node structure.

    :param start_node: The starting node.
    :param direction: The direction of the flowchart. The default is "LR" (left to right).
    :param display: Display the flowchart. The default is True.
    :return: The mermaid Markdown string.
    """

    def _node_to_str(
            node_: Node,
    ) -> str:
        if isinstance(node_, (CNode, PNode)):
            return f'{id(node_)}("{node_.__class__.__name__}")'
        return f'{id(node_)}["{node_.__class__.__name__}"]'

    lines = [f"```mermaid\nflowchart {direction}"]
    visited = set()
    stack = [start_node]

    while stack:
        curr_node = stack.pop()
        if curr_node not in visited:
            visited.add(curr_node)
            l_node = _node_to_str(curr_node)
            if isinstance(curr_node, CNode):
                for node in curr_node.nodes:
                    r_node = _node_to_str(node)
                    lines.append(f'{l_node} <-.-> {r_node}')
                    if node not in visited:
                        stack.append(node)
            for action, next_node in curr_node.get_action_node_items():
                r_node = _node_to_str(next_node)
                if action == Node.DEFAULT:
                    lines.append(f'{l_node} --> {r_node}')
                else:
                    lines.append(f'{l_node} -- "{action}" --> {r_node}')
                stack.append(next_node)

    if len(visited) == 1:
        lines.append(_node_to_str(start_node))

    lines.append("```")
    mmd = "\n".join(lines)
    if display:
        from IPython.display import Markdown, display as ipy_display
        ipy_display(Markdown(mmd))
    return mmd


def flow_to_nodes_edges(
        start_node: Node,
) -> tuple[list[Node], list[tuple[Node, str, Node]]]:
    """Extract nodes and edges from a flow starting at a given node.

    :param start_node: The starting node.
    :return: A tuple of (nodes_list, edges_list) where nodes_list is a list of all Node
             instances encountered and edges_list is a list of tuples (source_node, action, target_node)
             representing directed edges in the flow graph.
    """
    nodes = []
    edges = []
    visited = set()
    stack = [start_node]

    while stack:
        curr_node = stack.pop()
        if curr_node not in visited:
            visited.add(curr_node)
            nodes.append(curr_node)

            # Handle CNode children
            if isinstance(curr_node, CNode):
                for node in curr_node.nodes:
                    edges.append((curr_node, "", node))
                    if node not in visited:
                        stack.append(node)

            # Handle action-based edges
            for action, next_node in curr_node.get_action_node_items():
                edges.append((curr_node, action, next_node))
                if next_node not in visited:
                    stack.append(next_node)

    return nodes, edges
