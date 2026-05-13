import json
import re

from .flow.flow_base import Node
from .flow.flow_repr import EdgeRepr, FlowRepr, NodeRepr


class CanvasToNode:

    @staticmethod
    def canvas_to_node(
            canvas_path: str,
    ) -> Node:
        _PATTERN = re.compile(r"^([^:]+):(.+)$", re.IGNORECASE)
        _START = "START:"
        _PARAMETERS = "PARAMETERS"

        with open(canvas_path, mode="r", encoding="utf-8") as fp:
            canvas = json.load(fp)

        start_count = sum(
            1
            for n in canvas["nodes"]
            if n["text"].strip() and n["text"].strip().split("\n")[0].strip().startswith(_START)
        )
        param_count = sum(
            1
            for n in canvas["nodes"]
            if n["text"].strip() and n["text"].strip().split("\n")[0].strip() == _PARAMETERS
        )
        assert start_count == 1, f"Expected 1 START node, got {start_count}"
        assert param_count <= 1, f"Expected 0 or 1 PARAMETERS node, got {param_count}"

        flow_param = {}
        start_name = None
        nodes = {}

        for node in canvas["nodes"]:
            node_id = node["id"]
            text = node["text"].strip()
            if not text:
                continue

            lines = text.split("\n")
            name, *rest = lines
            name = name.strip()

            is_start = name.startswith(_START)
            if is_start:
                name = name[len(_START):]

            param = {}
            for line in rest:
                match = _PATTERN.findall(line)
                if match:
                    key, val = match[0]
                    param[key.strip()] = val.strip()

            cls_path = param.pop("cls_path", f"gait.{name}")
            whl_path = param.pop("whl_path", None)

            if name == _PARAMETERS:
                flow_param = param
            else:
                nodes[node_id] = NodeRepr(name=name, cls_path=cls_path, param=param, whl_path=whl_path)
                if is_start:
                    start_name = name

        edges = []
        for edge in canvas["edges"]:
            orig_node = nodes[edge["fromNode"]]
            dest_node = nodes[edge["toNode"]]
            action = edge.get("label", None)
            if action:
                action = action.replace("\n", "").strip()
            edges.append(EdgeRepr(orig=orig_node.name, dest=dest_node.name, action=action))

        flow_repr = FlowRepr(
            nodes=list(nodes.values()),
            edges=edges,
            param=flow_param,
            start=start_name,
        )
        return flow_repr.to_node()
