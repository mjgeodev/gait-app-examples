#!/usr/bin/env python3

from unittest.mock import patch

import pytest

from gait.monad import (Empty, Option, Some, empty, option, safe, some)


class TestOption:
    def test_option_abstract_methods(
            self,
    ):
        """Test that Option cannot be instantiated directly."""
        with pytest.raises(TypeError):
            Option()


class TestSome:
    def test_some_initialization_with_valid_value(
            self,
    ):
        """Test Some can be initialized with a valid value."""
        some_instance = Some(42)
        assert some_instance is not None
        assert some_instance.get() == 42

    def test_some_initialization_with_none_raises_error(
            self,
    ):
        """Test Some raises ValueError when initialized with None."""
        with pytest.raises(ValueError, match="Some cannot contain None. Use Empty instead."):
            Some(None)

    def test_some_is_some_returns_true(
            self,
    ):
        """Test Some.is_some() returns True."""
        some_instance = Some("test")
        assert some_instance.is_some() is True

    def test_some_is_empty_returns_false(
            self,
    ):
        """Test Some.is_empty() returns False."""
        some_instance = Some("test")
        assert some_instance.is_empty() is False

    def test_some_get_returns_value(
            self,
    ):
        """Test Some.get() returns the contained value."""
        value = "test_value"
        some_instance = Some(value)
        assert some_instance.get() == value

    def test_some_get_or_else_returns_value(
            self,
    ):
        """Test Some.get_or_else() returns the contained value, not the default."""
        some_instance = Some("original")
        result = some_instance.get_or_else("default")
        assert result == "original"

    def test_some_or_else_returns_self(
            self,
    ):
        """Test Some.or_else() returns self, not the alternative."""
        some_instance = Some("original")
        alternative = Some("alternative")
        result = some_instance.or_else(alternative)
        assert result is some_instance

    def test_some_map_with_valid_function(
            self,
    ):
        """Test Some.map() applies function to contained value."""
        some_instance = Some(5)
        result = some_instance.map(lambda
            x: x * 2)
        assert isinstance(result, Some)
        assert result.get() == 10

    def test_some_map_with_function_returning_none(
            self,
    ):
        """Test Some.map() returns Empty when function returns None."""
        some_instance = Some(5)
        result = some_instance.map(lambda
            x: None)
        assert isinstance(result, Empty)

    @patch('gait.monad.logger')
    def test_some_map_with_exception_logs_and_returns_empty(
            self,
            mock_logger,
    ):
        """Test Some.map() logs exception and returns Empty when function raises."""
        some_instance = Some(5)

        def failing_function(
                x,
        ):
            raise ValueError("Test exception")

        result = some_instance.map(failing_function)

        assert isinstance(result, Empty)
        mock_logger.exception.assert_called_once()
        args, kwargs = mock_logger.exception.call_args
        assert args[0] == "Exception in Some.map: %s"
        assert isinstance(args[1], ValueError)
        assert str(args[1]) == "Test exception"

    def test_some_flat_map_with_valid_function(
            self,
    ):
        """Test Some.flat_map() applies function that returns Option."""
        some_instance = Some(5)
        result = some_instance.flat_map(lambda
            x: Some(x * 2))
        assert isinstance(result, Some)
        assert result.get() == 10

    def test_some_flat_map_with_function_returning_empty(
            self,
    ):
        """Test Some.flat_map() with function returning Empty."""
        some_instance = Some(5)
        result = some_instance.flat_map(lambda
            x: Empty())
        assert isinstance(result, Empty)

    @patch('gait.monad.logger')
    def test_some_flat_map_with_exception_logs_and_returns_empty(
            self,
            mock_logger,
    ):
        """Test Some.flat_map() logs exception and returns Empty when function raises."""
        some_instance = Some(5)

        def failing_function(
                x,
        ):
            raise ValueError("Test exception")

        result = some_instance.flat_map(failing_function)

        assert isinstance(result, Empty)
        mock_logger.exception.assert_called_once()
        args, kwargs = mock_logger.exception.call_args
        assert args[0] == "Exception in Some.flat_map: %s"
        assert isinstance(args[1], ValueError)
        assert str(args[1]) == "Test exception"

    def test_some_filter_with_true_predicate(
            self,
    ):
        """Test Some.filter() returns self when predicate is true."""
        some_instance = Some(5)
        result = some_instance.filter(lambda
            x: x > 0)
        assert result is some_instance

    def test_some_filter_with_false_predicate(
            self,
    ):
        """Test Some.filter() returns Empty when predicate is false."""
        some_instance = Some(5)
        result = some_instance.filter(lambda
            x: x < 0)
        assert isinstance(result, Empty)

    @patch('gait.monad.logger')
    def test_some_filter_with_exception_logs_and_returns_empty(
            self,
            mock_logger,
    ):
        """Test Some.filter() logs exception and returns Empty when predicate raises."""
        some_instance = Some(5)

        def failing_predicate(
                x,
        ):
            raise ValueError("Test exception")

        result = some_instance.filter(failing_predicate)

        assert isinstance(result, Empty)
        mock_logger.exception.assert_called_once()
        args, kwargs = mock_logger.exception.call_args
        assert args[0] == "Exception in Some.filter: %s"
        assert isinstance(args[1], ValueError)
        assert str(args[1]) == "Test exception"

    def test_some_bool_conversion(
            self,
    ):
        """Test Some evaluates to True in boolean context."""
        some_instance = Some("test")
        assert bool(some_instance) is True

    def test_some_iteration(
            self,
    ):
        """Test Some is iterable and yields its value."""
        some_instance = Some("test")
        values = list(some_instance)
        assert values == ["test"]

    def test_some_equality(
            self,
    ):
        """Test Some equality comparison."""
        some1 = Some(42)
        some2 = Some(42)
        some3 = Some(43)
        empty_instance = Empty()

        assert some1 == some2
        assert some1 != some3
        assert some1 != empty_instance
        assert some1 != "not_a_monad"

    def test_some_hash(
            self,
    ):
        """Test Some is hashable and hash is consistent."""
        some1 = Some(42)
        some2 = Some(42)
        some3 = Some(43)

        assert hash(some1) == hash(some2)
        assert hash(some1) != hash(some3)

    def test_some_repr(
            self,
    ):
        """Test Some string representation."""
        some_instance = Some(42)
        assert repr(some_instance) == "Some(42)"


class TestEmpty:
    def test_empty_is_singleton(
            self,
    ):
        """Test Empty follows singleton pattern."""
        empty1 = Empty()
        empty2 = Empty()
        assert empty1 is empty2

    def test_empty_is_some_returns_false(
            self,
    ):
        """Test Empty.is_some() returns False."""
        empty_instance = Empty()
        assert empty_instance.is_some() is False

    def test_empty_is_empty_returns_true(
            self,
    ):
        """Test Empty.is_empty() returns True."""
        empty_instance = Empty()
        assert empty_instance.is_empty() is True

    def test_empty_get_raises_error(
            self,
    ):
        """Test Empty.get() raises ValueError."""
        empty_instance = Empty()
        with pytest.raises(ValueError, match="Cannot get value from Empty"):
            empty_instance.get()

    def test_empty_get_or_else_returns_default(
            self,
    ):
        """Test Empty.get_or_else() returns the default value."""
        empty_instance = Empty()
        result = empty_instance.get_or_else("default")
        assert result == "default"

    def test_empty_or_else_returns_alternative(
            self,
    ):
        """Test Empty.or_else() returns the alternative Option."""
        empty_instance = Empty()
        alternative = Some("alternative")
        result = empty_instance.or_else(alternative)
        assert result is alternative

    def test_empty_map_returns_empty(
            self,
    ):
        """Test Empty.map() always returns Empty."""
        empty_instance = Empty()
        result = empty_instance.map(lambda
            x: x * 2)
        assert isinstance(result, Empty)

    def test_empty_flat_map_returns_empty(
            self,
    ):
        """Test Empty.flat_map() always returns Empty."""
        empty_instance = Empty()
        result = empty_instance.flat_map(lambda
            x: Some(x * 2))
        assert isinstance(result, Empty)

    def test_empty_filter_returns_empty(
            self,
    ):
        """Test Empty.filter() always returns Empty."""
        empty_instance = Empty()
        result = empty_instance.filter(lambda
            x: True)
        assert isinstance(result, Empty)

    def test_empty_bool_conversion(
            self,
    ):
        """Test Empty evaluates to False in boolean context."""
        empty_instance = Empty()
        assert bool(empty_instance) is False

    def test_empty_iteration(
            self,
    ):
        """Test Empty is iterable and yields no values."""
        empty_instance = Empty()
        values = list(empty_instance)
        assert values == []

    def test_empty_equality(
            self,
    ):
        """Test Empty equality comparison."""
        empty1 = Empty()
        empty2 = Empty()
        some_instance = Some(42)

        assert empty1 == empty2
        assert empty1 != some_instance
        assert empty1 != "not_a_monad"

    def test_empty_hash(
            self,
    ):
        """Test Empty is hashable."""
        empty1 = Empty()
        empty2 = Empty()

        assert hash(empty1) == hash(empty2)

    def test_empty_repr(
            self,
    ):
        """Test Empty string representation."""
        empty_instance = Empty()
        assert repr(empty_instance) == "Empty"


class TestConvenienceFunctions:
    def test_some_function(
            self,
    ):
        """Test some() convenience function."""
        result = some(42)
        assert isinstance(result, Some)
        assert result.get() == 42

    def test_empty_function(
            self,
    ):
        """Test empty() convenience function."""
        result = empty()
        assert isinstance(result, Empty)

    def test_option_function_with_valid_value(
            self,
    ):
        """Test option() function with non-None value."""
        result = option(42)
        assert isinstance(result, Some)
        assert result.get() == 42

    def test_option_function_with_none(
            self,
    ):
        """Test option() function with None value."""
        result = option(None)
        assert isinstance(result, Empty)


class TestSafeDecorator:
    def test_safe_decorator_with_successful_function(
            self,
    ):
        """Test safe decorator with function that succeeds."""

        @safe
        def successful_function(
                x,
        ):
            return x * 2

        result = successful_function(5)
        assert isinstance(result, Some)
        assert result.get() == 10

    def test_safe_decorator_with_function_returning_none(
            self,
    ):
        """Test safe decorator with function that returns None."""

        @safe
        def none_returning_function(
                x,
        ):
            return None

        result = none_returning_function(5)
        assert isinstance(result, Empty)

    @patch('gait.monad.logger')
    def test_safe_decorator_with_failing_function(
            self,
            mock_logger,
    ):
        """Test safe decorator with function that raises exception."""

        @safe
        def failing_function(
                x,
        ):
            raise ValueError("Test exception")

        result = failing_function(5)

        assert isinstance(result, Empty)
        mock_logger.exception.assert_called_once()
        args, kwargs = mock_logger.exception.call_args
        assert args[0] == "Exception in safe wrapper for %s: %s"
        assert args[1] == "failing_function"
        assert isinstance(args[2], ValueError)
        assert str(args[2]) == "Test exception"

    def test_safe_decorator_preserves_function_metadata(
            self,
    ):
        """Test safe decorator preserves original function metadata."""

        @safe
        def test_function(
                x,
        ):
            """Test docstring."""
            return x

        assert test_function.__name__ == "test_function"
        assert test_function.__doc__ == "Test docstring."

    def test_safe_decorator_with_multiple_arguments(
            self,
    ):
        """Test safe decorator works with functions that take multiple arguments."""

        @safe
        def multi_arg_function(
                a,
                b,
                c=None,
        ):
            return a + b + (c or 0)

        result = multi_arg_function(1, 2, c=3)
        assert isinstance(result, Some)
        assert result.get() == 6

    def test_safe_decorator_with_keyword_arguments(
            self,
    ):
        """Test safe decorator works with keyword arguments."""

        @safe
        def keyword_function(
                **kwargs,
        ):
            return sum(kwargs.values())

        result = keyword_function(a=1, b=2, c=3)
        assert isinstance(result, Some)
        assert result.get() == 6


class TestMonadLaws:
    """Test that the monad implementation follows monad laws."""

    def test_left_identity_law(
            self,
    ):
        """Test left identity: some(a).flat_map(f) == f(a)"""

        def f(
                x,
        ):
            return Some(x * 2)

        a = 5
        left = some(a).flat_map(f)
        right = f(a)

        assert left == right

    def test_right_identity_law(
            self,
    ):
        """Test right identity: m.flat_map(some) == m"""
        m = Some(5)
        result = m.flat_map(some)

        assert result == m

    def test_associativity_law(
            self,
    ):
        """Test associativity: m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))"""

        def f(
                x,
        ):
            return Some(x * 2)

        def g(
                x,
        ):
            return Some(x + 1)

        m = Some(5)
        left = m.flat_map(f).flat_map(g)
        right = m.flat_map(lambda
            x: f(x).flat_map(g))

        assert left == right

    def test_functor_identity_law(
            self,
    ):
        """Test functor identity: m.map(lambda x: x) == m"""
        m = Some(5)
        result = m.map(lambda
            x: x)

        assert result == m

    def test_functor_composition_law(
            self,
    ):
        """Test functor composition: m.map(f).map(g) == m.map(lambda x: g(f(x)))"""

        def f(
                x,
        ):
            return x * 2

        def g(
                x,
        ):
            return x + 1

        m = Some(5)
        left = m.map(f).map(g)
        right = m.map(lambda
            x: g(f(x)))

        assert left == right


class TestChaining:
    """Test chaining operations with monads."""

    def test_successful_chain(
            self,
    ):
        """Test chaining operations when all succeed."""
        result = (some(5)
                  .map(lambda
            x: x * 2)
                  .filter(lambda
            x: x > 5)
                  .flat_map(lambda
            x: some(x + 1)))

        assert isinstance(result, Some)
        assert result.get() == 11

    def test_chain_with_filter_failure(
            self,
    ):
        """Test chaining where filter fails."""
        result = (some(5)
                  .map(lambda
            x: x * 2)
                  .filter(lambda
            x: x > 20)  # This will fail
                  .flat_map(lambda
            x: some(x + 1)))

        assert isinstance(result, Empty)

    def test_chain_with_empty_start(
            self,
    ):
        """Test chaining starting with Empty."""
        result = (empty()
                  .map(lambda
            x: x * 2)
                  .filter(lambda
            x: x > 5)
                  .flat_map(lambda
            x: some(x + 1)))

        assert isinstance(result, Empty)
