from __future__ import annotations

from pydantic import BaseModel


class RouteScore(BaseModel):
    """The route name and the score, output of a router.

    :param name: The name of the route.
    :type name: str
    :param score: The similarity score of the route.
    :type score: float
    """

    name: str | None = None
    score: float | None = None

    def __str__(
            self,
    ) -> str:
        """Return a string representation of the route score.
        """
        if self.score is not None:
            return f"RouteScore(name={self.name}, score={self.score:+.3f})"
        return f"RouteScore(name={self.name}, score={self.score})"
