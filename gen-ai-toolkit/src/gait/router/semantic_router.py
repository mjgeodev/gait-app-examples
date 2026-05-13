from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, Field, PrivateAttr

from .route import Route
from .route_score import RouteScore
from ..encoder import Encoder, EncoderLocal
from .router_index import RouterIndex, RouterIndexLocal
from .routes import Routes
from .score_corpus_id import ScoreCorpusId


class SemanticRouter(BaseModel):
    """A semantic router that matches input prompts to predefined routes using embeddings.

    The SemanticRouter uses vector similarity to match user prompts against a collection
    of routes. Each route contains example utterances that are encoded into embeddings
    during initialization. When a prompt is processed, it's encoded and compared against
    all route embeddings to find the best matches.

    :param routes: List of routes or Routes object containing route definitions
    :type routes: list[Route] | Routes
    :param encoder: Encoder for converting text to embeddings
    :type encoder: RouterEncoder
    :param index: Index for efficient similarity search
    :type index: RouterIndex | None
    :param top_k: Number of top similar utterances to retrieve for each query
    :type top_k: int
    :param aggregation: Method to aggregate multiple scores per route ('mean', 'max', 'sum')
    :type aggregation: Literal["mean", "max", "sum"]
    :param aggregation_fn: Custom aggregation function (overrides aggregation parameter)
    :type aggregation_fn: Callable | None
    :param score_threshold: Minimum score threshold for route matching
    :type score_threshold: float | None
    :param encode_and_index: Whether to automatically encode and index utterances
    :type encode_and_index: bool

    .. example::
        >>> from gait.router import SemanticRouter, Route
        >>> routes = [
        ...     Route(name="greeting", utterances=["hello", "hi", "hey"]),
        ...     Route(name="goodbye", utterances=["bye", "goodbye", "see you"])
        ... ]
        >>> router = SemanticRouter(routes=routes)
        >>> result = router("hello there")
        >>> print(result.name)  # "greeting"
    """
    routes: list[Route] | Routes = Field(default_factory=list)
    encoder: Encoder = Field(default_factory=lambda: EncoderLocal(model_name_or_path="all-mpnet-base-v2"))
    index: RouterIndex | None = Field(default_factory=lambda: RouterIndexLocal())
    top_k: int = 5
    aggregation: Literal["mean", "max", "sum"] = "mean"
    aggregation_fn: Callable | None = None
    score_threshold: float | None = None
    encode_and_index: bool = True

    _ROUTE_NAME_WIDTH: int = 10

    _logger: logging.Logger = PrivateAttr(default_factory=lambda: logging.getLogger(__name__))
    # Internal list of exploded route names (parallel to _sentences).
    _route_names: list[str] = PrivateAttr(default_factory=list)
    # Internal list of utterances for logging.
    _sentences: list[str] = PrivateAttr(default_factory=list)
    # O(1) route lookup by name.
    _route_by_name: dict[str, Route] = PrivateAttr(default_factory=dict)

    def model_post_init(
            self,
            __context: Any,
    ) -> None:
        """Initialize the router after Pydantic model creation.
        
        This method is automatically called by Pydantic after the model is instantiated.
        It performs the following initialization steps:
        
        1. Sets up the aggregation function based on the aggregation parameter
        2. Normalizes route data structure (converts Routes object to list)
        3. Optionally encodes utterances and builds the search index
        4. Applies default score thresholds to routes that don't have explicit thresholds
        
        The method handles both automatic encoding/indexing (when encode_and_index=True)
        and deferred encoding scenarios. When automatic encoding is enabled, all route
        utterances are encoded into embeddings and stored in the index for fast similarity
        search.
        
        :param __context: Pydantic validation context (not used in this implementation)
        :type __context: Any
        
        .. note::
            This method modifies the router's internal state and should not be called
            manually. It's automatically invoked during object construction.
        
        :raises ValueError: If an invalid aggregation method is specified
        """
        if self.aggregation_fn is None:
            self.aggregation_fn = {
                "mean": np.mean,
                "max": np.max,
                "sum": np.sum
            }[self.aggregation]

        if isinstance(self.routes, Routes):
            self.routes = list(self.routes.routes)
        else:
            self.routes = list(self.routes)

        score_threshold = self.score_threshold or -1.0
        for route in self.routes:
            self._sentences.extend(route.utterances)
            self._route_names.extend([route.name] * len(route.utterances))
            self._route_by_name[route.name] = route
            if route.score_threshold is None:
                route.score_threshold = score_threshold

        if self.encode_and_index:
            self.index.corpus_embeddings = self.encoder(self._sentences)

    def get_score_thresholds(
            self,
    ) -> dict[str, float]:
        """Get the score thresholds for each route.

        :returns: Dictionary of score thresholds for each route.
        :rtype: dict[str, float]
        """
        return {_.name: _.score_threshold for _ in self.routes}

    def _get_route_by_name(
            self,
            name: str,
    ) -> Route | None:
        """Find a route by its name.

        :param name: The name of the route to find.
        :return: The route if found, None otherwise.
        """
        return self._route_by_name.get(name)

    def _format_route_name(
            self,
            route_name: str,
    ) -> str:
        """Format route name for consistent logging display.
        
        Ensures route names are displayed with consistent width in log messages.
        Long names are truncated with ellipsis, short names are padded with spaces
        to maintain uniform formatting in debug output.
        
        :param route_name: The route name to format for display
        :type route_name: str
        :return: Formatted route name exactly 10 characters wide
        :rtype: str
        
        .. example::
            >>> router._format_route_name("greeting")
            'greeting '
            >>> router._format_route_name("very_long_route_name")
            'very_lo...'
            
        .. note::
            This method is primarily used for internal logging and debugging purposes
            to ensure consistent alignment in console output.
        """
        w = self._ROUTE_NAME_WIDTH
        if len(route_name) > w:
            return route_name[:w - 3] + "..."
        return route_name.ljust(w)

    def _calc_route_score(
            self,
            score_corpus_ids: list[ScoreCorpusId],
            num_route_scores: int = 1,
    ) -> RouteScore | list[RouteScore]:
        """Calculate route_score for a list of score_corpus_ids.

        :param score_corpus_ids: The score_corpus_ids to calculate score for
        :type score_corpus_ids: list[ScoreCorpusId]
        :param num_route_scores: The number of routes to calculate score for
        :type num_route_scores: int
        :return: The calculated route score
        :rtype: RouteScore | list[RouteScore]
        """
        route_dict = {}
        for score_corpus_id in score_corpus_ids:
            # Get route name associated with a corpus_id.
            route_name = self._route_names[score_corpus_id.corpus_id]
            if self._logger.isEnabledFor(logging.INFO):
                self._logger.info(f"{self._format_route_name(route_name)}"
                                  f" {score_corpus_id.score:+.3f}"
                                  f" {self._sentences[score_corpus_id.corpus_id]}")
            # If the score >= route threshold, append it to the route's score list.
            route = self._get_route_by_name(route_name)
            if route and score_corpus_id.score >= route.score_threshold:
                route_dict.setdefault(route_name, []).append(score_corpus_id.score)

        # Apply the aggregation function to each route scores
        # Sort the list is desc aggregate score value for each route.
        route_scores = sorted([RouteScore(
            name=route_name,
            score=self.aggregation_fn(score_list)
        ) for route_name, score_list in route_dict.items() if score_list], key=lambda rs: rs.score, reverse=True)

        if self._logger.isEnabledFor(logging.INFO):
            for route_score in route_scores:
                self._logger.info(f"{self._format_route_name(route_score.name)} agg score: {route_score.score:+.3f}")

        if route_scores:
            return route_scores[0] if num_route_scores == 1 else route_scores[:num_route_scores]
        else:
            return RouteScore()

    def __call__(
            self,
            prompt: str,
            num_route_scores: int = 1,
    ) -> RouteScore | list[RouteScore]:
        """Match a prompt to semantic routes and return the best matching route(s).

        This method encodes the input prompt, compares it against all indexed route
        utterances using vector similarity, aggregates scores per route, and returns
        the highest-scoring route(s) that meet the score threshold.

        The matching process:
        1. Encode the input prompt using the configured encoder
        2. Retrieve top-k most similar utterances from the index
        3. Group similarity scores by route name
        4. Filter out scores below the route's threshold
        5. Aggregate multiple scores per route using the configured aggregation method
        6. Sort routes by aggregated score and return top results

        :param prompt: The input text to match against routes
        :type prompt: str
        :param num_route_scores: Number of top-scoring routes to return. Must be >= 1.
            If 1, returns a single RouteScore object. If > 1, returns a list.
        :type num_route_scores: int
        :return: If num_route_scores=1, returns the best RouteScore (or empty RouteScore
            if no routes meet threshold). If num_route_scores>1, returns list of
            RouteScore objects sorted by score (descending).
        :rtype: RouteScore | list[RouteScore]
        
        .. note::
            If no routes meet the score threshold, returns an empty RouteScore object
            (with name="" and score=0.0) when num_route_scores=1, or an empty list
            when num_route_scores>1.
        
        .. example::
            >>> router = SemanticRouter(routes=[...])
            >>> # Get single best route
            >>> best_route = router("hello world")
            >>> print(f"{best_route.name}: {best_route.score}")
            >>> 
            >>> # Get top 3 routes
            >>> top_routes = router("hello world", num_route_scores=3)
            >>> for route in top_routes:
            ...     print(f"{route.name}: {route.score}")
        """
        if num_route_scores < 1:
            num_route_scores = 1

        if self._logger.isEnabledFor(logging.INFO):
            score_threshold = self.score_threshold or -1.0
            self._logger.info(f"{score_threshold=} {num_route_scores=}")

        query_embedding = self.encoder(prompt)
        score_corpus_ids = self.index(query_embedding, self.top_k)
        return self._calc_route_score(score_corpus_ids[0], num_route_scores)

    def evaluate(
            self,
            x: list[str],
            y_true: list[str],
            accuracy_only: bool = False,
            average: Literal["micro", "macro", "weighted"] = "weighted",
            _query_embeddings=None,
    ) -> dict[str, Any]:
        """Evaluate classification metrics for string-based routing.

        :param x: Input prompts.
        :param y_true: Ground truth labels.
        :param accuracy_only: Whether to return only accuracy.
        :param average: Averaging method for precision/recall.
        :param _query_embeddings: Pre-computed query embeddings (internal use, avoids re-encoding).
        :return: Dict containing metrics (accuracy, precision, recall, confusion_matrix).
        """
        from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score

        query_embeddings = _query_embeddings if _query_embeddings is not None else self.encoder(x)
        score_corpus_ids = self.index(query_embeddings, self.top_k)
        route_score_list = [self._calc_route_score(_) for _ in score_corpus_ids]
        y_pred = [_.name for _ in route_score_list]
        # Convert None to string "None" for sklearn compatibility
        y_true = ["None" if v is None else v for v in y_true]
        y_pred = ["None" if v is None else v for v in y_pred]

        accuracy = accuracy_score(y_true, y_pred)
        if accuracy_only:
            return {
                "accuracy": accuracy,
            }
        labels = sorted([_.name for _ in self.routes])
        # Add "None" to labels if present in predictions or ground truth
        if "None" in y_true or "None" in y_pred:
            if "None" not in labels:
                labels.append("None")

        # Create confusion matrix
        cm = confusion_matrix(y_true, y_pred, labels=labels)

        precision = precision_score(y_true, y_pred,
            labels=labels,
            average=average,
            zero_division=0)

        recall = recall_score(y_true, y_pred,
            labels=labels,
            average=average,
            zero_division=0)

        return {
            "confusion_matrix": cm,
            "labels": labels,
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "y_pred": y_pred,
            "sample_count": len(y_true)
        }

    def optimize(
            self,
            x: list[str],
            y_true: list[str],
            num_trials: int = 300,
            show_progress: bool = False,
            min_threshold: float = 0.0,
            max_threshold: float = 1.0,
            average: Literal["micro", "macro", "weighted"] = "weighted",
            metric: Literal["accuracy", "precision", "recall"] = "accuracy",
            **kwargs,
    ) -> dict[str, Any]:
        """Optimize route score thresholds using Bayesian optimization to maximize classification performance.

        This method uses Optuna's Bayesian optimization framework to automatically find the optimal
        score thresholds for each route that maximize the specified metric (accuracy, precision, or recall).
        The optimization process works by:

        1. **Parameter Space Definition**: For each route, defines a continuous search space between
           min_threshold and max_threshold for the route's score threshold parameter.

        2. **Objective Function**: For each trial, temporarily sets all route thresholds to the
           suggested values, evaluates the router on the provided dataset (x, y_true), and
           returns the specified metric value to be maximized.

        3. **Bayesian Search**: Optuna uses Tree-structured Parzen Estimator (TPE) sampling to
           intelligently explore the parameter space, focusing on regions that show promise
           based on previous trials.

        4. **State Restoration**: After optimization completes, the original route thresholds
           are restored, ensuring the router remains in its initial state.

        The method is particularly useful when you have labeled training data and want to find
        the optimal balance between precision and recall for your specific use case. Higher
        thresholds generally increase precision but may reduce recall, while lower thresholds
        do the opposite.

        :param x: List of input prompts/utterances to use for evaluation during optimization.
            These should be representative of your actual use case data.
        :type x: list[str]
        :param y_true: Ground truth labels corresponding to the input prompts. Should match
            the names of your defined routes, or None for inputs that shouldn't match any route.
        :type y_true: list[str]
        :param num_trials: Number of optimization trials to run. More trials generally lead to
            better results but take longer. Typical values: 100-1000.
        :type num_trials: int
        :param show_progress: Whether to display a progress bar during optimization.
        :type show_progress: bool
        :param min_threshold: Lower bound for threshold optimization. Values closer to 0 allow
            more liberal matching.
        :type min_threshold: float
        :param max_threshold: Upper bound for threshold optimization. Values closer to 1 require
            very high confidence for matching.
        :type max_threshold: float
        :param average: Averaging strategy for multi-class precision/recall calculation.
            - 'micro': Calculate globally by counting total true/false positives
            - 'macro': Calculate for each class independently, then average
            - 'weighted': Calculate for each class, weighted by class frequency
        :type average: Literal["micro", "macro", "weighted"]
        :param metric: The metric to optimize. Choose based on your use case:
            - 'accuracy': Overall correctness (good for balanced datasets)
            - 'precision': Minimize false positives (when wrong matches are costly)
            - 'recall': Minimize false negatives (when missing matches is costly)
        :type metric: Literal["accuracy", "precision", "recall"]
        :param kwargs: Additional keyword arguments to pass to BayesianOptimizer.
        :type kwargs: dict[str, Any]

        :return: Dictionary containing optimization results with the following keys:
            - 'best_score': The best metric value achieved during optimization
            - 'best_thresholds': Dictionary mapping route names to their optimal thresholds
        :rtype: dict[str, Any]
        
        :raises ImportError: If the optuna package is not installed. Install with 'pip install optuna'.
        
        .. note::
            This method temporarily modifies route thresholds during optimization but restores
            the original values afterward. The router's state remains unchanged after completion.
            To apply the optimal thresholds, you must manually set them using the returned values.
        
        .. warning::
            The optimization process can be computationally intensive, especially with large
            datasets or many trials. Consider using a smaller subset of your data for initial
            experiments.
        
        .. example::
            >>> # Prepare evaluation data
            >>> x_eval = ["hello there", "goodbye friend", "what's the weather"]
            >>> y_true = ["greeting", "goodbye", None]  # None for non-matching inputs
            >>> 
            >>> # Optimize for best accuracy with 100 trials
            >>> results = router.optimize(
            ...     x=x_eval, 
            ...     y_true=y_true, 
            ...     num_trials=100,
            ...     metric="accuracy"
            ... )
            >>> 
            >>> # Apply optimal thresholds
            >>> for route_name, threshold in results["best_thresholds"].items():
            ...     route = router._get_route_by_name(route_name)
            ...     if route:
            ...         route.score_threshold = threshold
            >>> 
            >>> print(f"Optimization achieved {results['best_score']:.3f} accuracy")
            
        .. seealso::
            :meth:`evaluate` for evaluation without optimization
            :meth:`get_score_thresholds` for retrieving current thresholds
        """
        # Save the original thresholds.
        orig = [_.score_threshold for _ in self.routes]
        try:
            import optuna

            optuna.logging.disable_default_handler()
            optuna.logging.set_verbosity(optuna.logging.WARNING)

            # Pre-encode query embeddings once to avoid re-encoding every trial.
            query_embeddings = self.encoder(x)

            def _objective(
                    trial,
            ):
                for _route in self.routes:
                    _route.score_threshold = trial.suggest_float(_route.name, min_threshold, max_threshold)
                metrics = self.evaluate(x=x, y_true=y_true, average=average, _query_embeddings=query_embeddings)
                return metrics[metric]

            study = optuna.create_study(direction="maximize", **kwargs)
            study.optimize(_objective, n_trials=num_trials, show_progress_bar=show_progress)
            return {
                "best_score": study.best_trial.value,
                "best_thresholds": study.best_trial.params,
            }
        except ImportError:
            raise ImportError("The optuna package is not installed. Please install it with 'pip install optuna'.")
        finally:
            # Restore the original thresholds.
            for score_threshold, route in zip(orig, self.routes):
                route.score_threshold = score_threshold

    def set_score_thresholds(
            self,
            score_thresholds: dict[str, float],
    ) -> None:
        """Apply optimized score thresholds to their corresponding routes.
        
        This method updates the score thresholds for routes based on a dictionary mapping
        route names to their optimal threshold values. It's typically used to apply the
        results from the :meth:`optimize` method, but can also be used to manually set
        thresholds based on domain knowledge or external optimization processes.
        
        The method performs validation to ensure that:
        1. Only existing routes are updated (unknown route names are silently ignored)
        2. Threshold values are within reasonable bounds [0.0, 1.0]
        3. The router maintains consistency after threshold updates
        
        :param score_thresholds: Dictionary mapping route names to their optimal threshold values.
            Keys should match route names exactly. Values should be floats between 0.0 and 1.0.
        :type score_thresholds: dict[str, float]
        
        :raises ValueError: If any threshold values are outside the valid range [0.0, 1.0]
        :raises TypeError: If best_thresholds is not a dictionary or contains non-numeric values
        
        .. note::
            This method only updates routes that exist in the current router configuration.
            If a route name in best_thresholds doesn't match any existing route, it will
            be silently ignored. This allows for robust threshold application even when
            route configurations have changed since optimization.
        
        .. warning::
            Setting very low thresholds (< 0.1) may result in many false positive matches,
            while very high thresholds (> 0.9) may cause legitimate matches to be rejected.
            Always validate threshold changes against your evaluation dataset.
        
        .. example::
            >>> # Get optimal thresholds from optimization
            >>> results = router.optimize(x_eval, y_true, num_trials=100)
            >>> print(results["best_thresholds"])
            {'greeting': 0.75, 'goodbye': 0.68, 'help': 0.82}
            >>> 
            >>> # Apply the optimal thresholds
            >>> router.set_score_thresholds(results["best_thresholds"])
            >>> 
            >>> # Verify thresholds were applied
            >>> current_thresholds = router.get_score_thresholds()
            >>> print(current_thresholds)
            {'greeting': 0.75, 'goodbye': 0.68, 'help': 0.82}
            
            >>> # Manual threshold setting
            >>> manual_thresholds = {
            ...     'greeting': 0.7,
            ...     'goodbye': 0.6
            ... }
            >>> router.set_score_thresholds(manual_thresholds)
        
        .. seealso::
            :meth:`optimize` for automatic threshold optimization
            :meth:`get_score_thresholds` for retrieving current thresholds
        """
        # Validate input type
        if not isinstance(score_thresholds, dict):
            raise TypeError("best_thresholds must be a dictionary mapping route names to float values")

        # Validate threshold values
        for route_name, threshold in score_thresholds.items():
            if not isinstance(threshold, (int, float)):
                raise TypeError(f"Threshold for route '{route_name}' must be numeric, got {type(threshold)}")
            if not (0.0 <= threshold <= 1.0):
                raise ValueError(f"Threshold for route '{route_name}' must be between 0.0 and 1.0, got {threshold}")

        # Apply thresholds to matching routes
        updated_routes = []
        for route in self.routes:
            if route.name in score_thresholds:
                route.score_threshold = score_thresholds[route.name]
                updated_routes.append(route.name)

        # Log successful updates if logging is enabled
        if self._logger.isEnabledFor(logging.INFO) and updated_routes:
            self._logger.info(f"Updated thresholds for routes: {', '.join(updated_routes)}")
