from __future__ import annotations

import json
import re
from collections import ChainMap

from ..agent import Agent
from ..dialog import Dialog
from ..flow import Node
from ..observer import Observer
from ..router import Routes
from ..scratchpad import Scratchpad
from ..skills import Skills


class ChatRouter(Node):
    """Entry point node that semantically routes user queries to relevant domains.

    ChatRouter uses an LLM to classify user queries against a set of predefined
    routes (domains/intents). It extracts a JSON routing decision and returns
    the appropriate action to control flow execution.

    The router can classify queries into specific semantic routes or mark them
    as having no matching route, allowing fallback to the general chat agent.
    """

    _ROUTE_PATTERN = re.compile(r"(\{.*?\})\s*(.*)", re.DOTALL)

    def __init__(
            self,
            routes: Routes,
            skills: Skills,
            **kwargs,
    ) -> None:
        """Initialize ChatRouter with route definitions and LLM configuration.

        Constructs LLM instructions using Mustache templating to list
        available routes for classification.

        :param routes: Routes collection for semantic classification.
        :param skills: Skills collection to load the ChatRouter skill from.
        :param kwargs: Additional arguments passed to the Agent.
        """
        super().__init__()
        skill = skills[self.__class__.__name__]
        instructions = skill.render(
            dict(
                routes=[
                    _with_default_description(route)
                    for route in routes
                ],
                no_route=Node.DEFAULT
            )
        )
        params = ChainMap(
            skill.frontmatter,
            kwargs,
        )
        self.agent = Agent(
            instructions=instructions,
            temperature=0.0,
            **params,
        )

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Route the user query to a semantic route or to fallback handling.

        Sends the prompt to the LLM for route classification, expects a JSON
        response containing the routing decision, and extracts the route action.
        The message portion of the response is stored for user feedback.

        :param scratchpad: Session state containing the user prompt and dialog.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Actions routing constant indicating the next processing step.
        """
        if not dialog:
            dialog = Dialog.instance()
        dialog += scratchpad.prompt
        resp = self.agent(
            dialog,
            scratchpad=scratchpad,
            observer=observer
        )
        match = self._ROUTE_PATTERN.search(
            resp.content.replace("```", "")
        )
        if match:
            doc = json.loads(match.group(1))
            scratchpad.message = match.group(2)
            return doc.get("route", Node.DEFAULT)
        else:
            return Node.DEFAULT


def _with_default_description(
        route,
):
    """Return a route dict with a default description for rendering.

    Does not mutate the original Route object.
    """
    d = route.model_dump()
    if d.get("description") is None:
        d["description"] = route.name.replace("-", " ").title()
    return d
