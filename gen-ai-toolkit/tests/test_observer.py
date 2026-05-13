#!/usr/bin/env python3

from unittest.mock import Mock, patch

import pytest

from src.gait.observer import (Observer, ObserverNoop)
from src.gait.observer_logging import ObserverLogging
from src.gait.observer_loguru import ObserverLoguru


class TestObserver:
    def test_observer_instance_method(
            self,
    ):
        """Test that Observer.instance() returns ObserverNoop."""
        instance = Observer.instance()
        assert isinstance(instance, ObserverNoop)

    def test_observer_abstract_methods(
            self,
    ):
        """Test that Observer cannot be instantiated directly."""
        with pytest.raises(TypeError):
            Observer()


class TestObserverNoop:
    def test_observer_noop_initialization(
            self,
    ):
        """Test ObserverNoop can be initialized."""
        observer = ObserverNoop()
        assert observer is not None

    def test_observer_noop_on_start(
            self,
    ):
        """Test ObserverNoop.__call__() with start category."""
        observer = ObserverNoop()
        result = observer("Agent started", category="start")
        assert result is None

    def test_observer_noop_on_end(
            self,
    ):
        """Test ObserverNoop.__call__() with end category."""
        observer = ObserverNoop()
        result = observer("Agent ended", category="end")
        assert result is None

    def test_observer_noop_on_iteration(
            self,
    ):
        """Test ObserverNoop.__call__() with iteration category."""
        observer = ObserverNoop()
        result = observer("Iteration 1", category="iteration")
        assert result is None

    def test_observer_noop_on_content(
            self,
    ):
        """Test ObserverNoop.__call__() with content category."""
        observer = ObserverNoop()
        result = observer("test content", category="content")
        assert result is None

    def test_observer_noop_on_function(
            self,
    ):
        """Test ObserverNoop.__call__() with function category."""
        observer = ObserverNoop()
        result = observer("Function: test_func(test_args)", category="function")
        assert result is None

    def test_observer_noop_on_observation(
            self,
    ):
        """Test ObserverNoop.__call__() with observation category."""
        observer = ObserverNoop()
        result = observer("test observation", category="observation")
        assert result is None

    def test_observer_noop_on_exception(
            self,
    ):
        """Test ObserverNoop.__call__() with exception category."""
        observer = ObserverNoop()
        result = observer("test exception", category="exception")
        assert result is None

    def test_observer_noop_on_handoff(
            self,
    ):
        """Test ObserverNoop.__call__() with handoff category."""
        observer = ObserverNoop()
        result = observer("Handoff from Agent A to Agent B", category="handoff")
        assert result is None


class TestObserverLogging:
    def test_observer_logging_initialization(
            self,
    ):
        """Test ObserverLogging can be initialized."""
        observer = ObserverLogging()
        assert observer is not None
        assert observer.logger is not None
        assert observer.logger.name == "ObserverLogging"

    @patch('logging.getLogger')
    def test_observer_logging_on_start(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with start category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("GAIT started.", category="start")

        mock_logger.info.assert_called_once_with("[start     ] GAIT started.")

    @patch('logging.getLogger')
    def test_observer_logging_on_end(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with end category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("GAIT ended after 5 iterations.", category="end")

        mock_logger.info.assert_called_once_with("[end       ] GAIT ended after 5 iterations.")

    @patch('logging.getLogger')
    def test_observer_logging_on_iteration(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with iteration category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("Iteration 3 started.", category="iteration")

        mock_logger.info.assert_called_once_with("[iteration ] Iteration 3 started.")

    @patch('logging.getLogger')
    def test_observer_logging_on_content(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with content category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("test content", category="content")

        mock_logger.info.assert_called_once_with("[content   ] test content")

    @patch('logging.getLogger')
    def test_observer_logging_on_function(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with function category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("Function: test_func(test_args)", category="function")

        mock_logger.info.assert_called_once_with("[function  ] Function: test_func(test_args)")

    @patch('logging.getLogger')
    def test_observer_logging_on_observation(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with observation category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("test observation", category="observation")

        mock_logger.info.assert_called_once_with("[observatio] test observation")

    @patch('logging.getLogger')
    def test_observer_logging_on_exception(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with exception category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("test exception", category="exception")

        mock_logger.exception.assert_called_once_with("test exception")

    @patch('logging.getLogger')
    def test_observer_logging_on_handoff(
            self,
            mock_get_logger,
    ):
        """Test ObserverLogging.__call__() with handoff category."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        observer = ObserverLogging()
        observer("Handoff from agent_from to agent_to.", category="handoff")

        mock_logger.info.assert_called_once_with("[handoff   ] Handoff from agent_from to agent_to.")


class TestObserverLoguru:
    @patch('builtins.__import__')
    def test_observer_loguru_initialization_without_loguru(
            self,
            mock_import,
    ):
        """Test ObserverLoguru raises ImportError when loguru is not available."""
        mock_import.side_effect = ImportError("No module named 'loguru'")

        with pytest.raises(ImportError, match="Please run `pip install loguru` to use ObserverLoguru."):
            ObserverLoguru()

    @patch('builtins.__import__')
    @patch('sys.stderr')
    def test_observer_loguru_initialization_with_loguru(
            self,
            mock_stderr,
            mock_import,
    ):
        """Test ObserverLoguru can be initialized when loguru is available."""
        mock_loguru = Mock()
        mock_logger = Mock()
        mock_loguru.logger = mock_logger

        def mock_import_side_effect(
                name,
                *args,
                **kwargs,
        ):
            if name == 'loguru':
                return mock_loguru
            return __import__(name, *args, **kwargs)

        mock_import.side_effect = mock_import_side_effect

        observer = ObserverLoguru()
        assert observer is not None
        assert observer.logger == mock_logger
        mock_logger.remove.assert_called_once()
        mock_logger.add.assert_called_once()

    @patch('builtins.__import__')
    @patch('sys.stderr')
    def test_observer_loguru_on_start(
            self,
            mock_stderr,
            mock_import,
    ):
        """Test ObserverLoguru.__call__() with start category."""
        mock_loguru = Mock()
        mock_logger = Mock()
        mock_loguru.logger = mock_logger

        def mock_import_side_effect(
                name,
                *args,
                **kwargs,
        ):
            if name == 'loguru':
                return mock_loguru
            return __import__(name, *args, **kwargs)

        mock_import.side_effect = mock_import_side_effect

        observer = ObserverLoguru()
        observer("GAIT started.", category="start")

        mock_logger.info.assert_called_with("[start     ] GAIT started.")

    @patch('builtins.__import__')
    @patch('sys.stderr')
    def test_observer_loguru_on_handoff(
            self,
            mock_stderr,
            mock_import,
    ):
        """Test ObserverLoguru.__call__() with handoff category."""
        mock_loguru = Mock()
        mock_logger = Mock()
        mock_loguru.logger = mock_logger

        def mock_import_side_effect(
                name,
                *args,
                **kwargs,
        ):
            if name == 'loguru':
                return mock_loguru
            return __import__(name, *args, **kwargs)

        mock_import.side_effect = mock_import_side_effect

        observer = ObserverLoguru()
        observer("Handoff from agent_from to agent_to.", category="handoff")

        mock_logger.info.assert_called_with("[handoff   ] Handoff from agent_from to agent_to.")
