#!/usr/bin/env python3

from unittest.mock import patch

import pytest

from src.gait.scratchpad import Scratchpad, ScratchpadInMemory


class TestScratchpadAsync:
    def test_scratchpad_async_abstract_methods(
            self,
    ):
        """Test that Scratchpad cannot be instantiated directly."""
        with pytest.raises(TypeError):
            Scratchpad()

    def test_scratchpad_async_instance_class_method(
            self,
    ):
        """Test Scratchpad.instance() returns ScratchpadInMemory instance."""
        instance = Scratchpad.instance()
        assert isinstance(instance, ScratchpadInMemory)


class TestScratchpadInMemory:
    def test_scratchpad_async_inmemory_initialization_with_no_data(
            self,
    ):
        """Test ScratchpadInMemory can be initialized without data."""
        scratchpad = ScratchpadInMemory()
        assert scratchpad is not None
        assert scratchpad._scratchpad == {}

    def test_scratchpad_async_inmemory_initialization_with_data(
            self,
    ):
        """Test ScratchpadInMemory can be initialized with initial data."""
        initial_data = {"key1": "value1", "key2": 42}
        scratchpad = ScratchpadInMemory(initial_data)
        assert scratchpad._scratchpad == initial_data

    @pytest.mark.asyncio
    async def test_async_context_manager(
            self,
    ):
        """Test ScratchpadInMemory works as async context manager."""
        async with ScratchpadInMemory() as scratchpad:
            assert isinstance(scratchpad, ScratchpadInMemory)
            scratchpad["test"] = "value"
            assert scratchpad["test"] == "value"

    @pytest.mark.asyncio
    async def test_async_dict_method(
            self,
    ):
        """Test __dict__ method returns the internal dictionary."""
        scratchpad = ScratchpadInMemory({"key1": "value1", "key2": 42})
        result = scratchpad.to_dict()
        assert result == {"key1": "value1", "key2": 42}

    def test_async_iter_method(
            self,
    ):
        """Test __iter__ method returns iterator."""
        scratchpad = ScratchpadInMemory({"key1": "value1", "key2": 42})
        iter_result = scratchpad.__iter__()
        assert hasattr(iter_result, '__next__')

    @pytest.mark.asyncio
    async def test_async_iteration(
            self,
    ):
        """Test iteration over scratchpad keys."""
        test_data = {"key1": "value1", "key2": 42, "key3": [1, 2, 3]}
        scratchpad = ScratchpadInMemory(test_data)

        collected_keys = sorted(scratchpad)
        expected_keys = sorted(test_data.keys())

        assert collected_keys == expected_keys

    def test_getattr_method(
            self,
    ):
        """Test __getattr__ method returns values from scratchpad."""
        scratchpad = ScratchpadInMemory({"test_attr": "test_value"})
        assert scratchpad.__getattr__("test_attr") == "test_value"
        with pytest.raises(AttributeError):
            scratchpad.__getattr__("nonexistent")

    def test_setattr_method(
            self,
    ):
        """Test __setattr__ method sets values in scratchpad."""
        scratchpad = ScratchpadInMemory()
        scratchpad.__setattr__("test_attr", "test_value")
        assert scratchpad._scratchpad["test_attr"] == "test_value"

    def test_setattr_method_with_internal_attribute(
            self,
    ):
        """Test __setattr__ handles _scratchpad attribute specially."""
        scratchpad = ScratchpadInMemory()
        new_dict = {"new_key": "new_value"}
        scratchpad.__setattr__("_scratchpad", new_dict)
        assert scratchpad._scratchpad is new_dict

    def test_getitem_method(
            self,
    ):
        """Test __getitem__ method returns values from scratchpad."""
        scratchpad = ScratchpadInMemory({"key1": "value1"})
        assert scratchpad["key1"] == "value1"
        with pytest.raises(KeyError):
            _ = scratchpad["nonexistent"]

    def test_setitem_method(
            self,
    ):
        """Test __setitem__ method sets values in scratchpad."""
        scratchpad = ScratchpadInMemory()
        scratchpad["test_key"] = "test_value"
        assert scratchpad._scratchpad["test_key"] == "test_value"

    @pytest.mark.asyncio
    async def test_get_method_with_existing_key(
            self,
    ):
        """Test get method returns value for existing key."""
        scratchpad = ScratchpadInMemory({"existing_key": "existing_value"})
        result = await scratchpad.get_async("existing_key")
        assert result == "existing_value"

    @pytest.mark.asyncio
    async def test_get_method_with_nonexistent_key(
            self,
    ):
        """Test get method returns None for nonexistent key."""
        scratchpad = ScratchpadInMemory()
        result = await scratchpad.get_async("nonexistent_key")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_method_with_default_value(
            self,
    ):
        """Test get method returns default for nonexistent key."""
        scratchpad = ScratchpadInMemory()
        default_value = "default"
        result = await scratchpad.get_async("nonexistent_key", default_value)
        assert result == default_value

    @pytest.mark.asyncio
    async def test_reset_method(
            self,
    ):
        """Test reset method clears the scratchpad."""
        scratchpad = ScratchpadInMemory({"key1": "value1", "key2": "value2"})
        await scratchpad.reset_async()
        assert scratchpad._scratchpad == {}

    @pytest.mark.asyncio
    async def test_close_method(
            self,
    ):
        """Test close method clears the scratchpad."""
        scratchpad = ScratchpadInMemory({"key1": "value1", "key2": "value2"})
        await scratchpad.close_async()
        assert scratchpad._scratchpad == {}

    @pytest.mark.asyncio
    async def test_multiple_operations(
            self,
    ):
        """Test multiple operations work together correctly."""
        scratchpad = ScratchpadInMemory()

        # Set some values
        scratchpad["key1"] = "value1"
        scratchpad.__setattr__("key2", "value2")

        # Get values
        assert await scratchpad.get_async("key1") == "value1"
        assert scratchpad["key2"] == "value2"

        # Check dictionary representation
        data = scratchpad.to_dict()
        assert data == {"key1": "value1", "key2": "value2"}

        # Test iteration (yields keys)
        keys = sorted(scratchpad)
        assert keys == ["key1", "key2"]

    @pytest.mark.asyncio
    async def test_async_context_manager_cleanup(
            self,
    ):
        """Test async context manager calls close on exit."""
        scratchpad = ScratchpadInMemory({"initial": "data"})

        async with scratchpad:
            scratchpad["temp"] = "value"
            assert scratchpad["temp"] == "value"

        # After exiting context, scratchpad should be cleared
        assert scratchpad._scratchpad == {}

    def test_del_method_with_running_loop(
            self,
    ):
        """Test __del__ method handles cleanup when called."""
        scratchpad = ScratchpadInMemory({"test": "data"})

        # This should not raise an exception
        # ScratchpadInMemory.__del__ is synchronous and calls close()
        scratchpad.__del__()

        # Verify that data was cleared
        assert scratchpad._scratchpad == {}

    def test_del_method_with_stopped_loop(
            self,
    ):
        """Test __del__ method clears scratchpad."""
        scratchpad = ScratchpadInMemory({"test": "data"})

        # This should not raise an exception
        # ScratchpadInMemory.__del__ is synchronous and calls close()
        scratchpad.__del__()

        # Verify that data was cleared
        assert scratchpad._scratchpad == {}

    def test_del_method_with_runtime_error(
            self,
    ):
        """Test __del__ method handles RuntimeError gracefully."""
        scratchpad = ScratchpadInMemory({"test": "data"})

        # Mock asyncio to raise RuntimeError
        with patch('asyncio.get_event_loop', side_effect=RuntimeError):
            # This should not raise an exception
            scratchpad.__del__()

    @pytest.mark.asyncio
    async def test_empty_scratchpad_operations(
            self,
    ):
        """Test operations on empty scratchpad."""
        scratchpad = ScratchpadInMemory()

        # Test getting from empty scratchpad
        assert await scratchpad.get_async("key") is None
        assert await scratchpad.get_async("key", "default") == "default"
        with pytest.raises(KeyError):
            _ = scratchpad["key"]

        # Test iteration over empty scratchpad
        items = []
        for item in scratchpad:
            items.append(item)
        assert items == []

        # Test dict representation of empty scratchpad
        assert scratchpad.to_dict() == {}

    @pytest.mark.asyncio
    async def test_none_values(
            self,
    ):
        """Test scratchpad can handle None values."""
        scratchpad = ScratchpadInMemory()
        scratchpad["none_key"] = None

        assert scratchpad["none_key"] is None
        assert await scratchpad.get_async("none_key") is None
        assert await scratchpad.get_async("none_key", "default") is None

    @pytest.mark.asyncio
    async def test_complex_data_types(
            self,
    ):
        """Test scratchpad can handle complex data types."""
        complex_data = {
            "list": [1, 2, 3],
            "dict": {"nested": "value"},
            "tuple": (1, 2, 3),
            "set": {1, 2, 3}
        }

        scratchpad = ScratchpadInMemory()

        for key, value in complex_data.items():
            scratchpad[key] = value

        for key, expected_value in complex_data.items():
            assert scratchpad[key] == expected_value
            assert await scratchpad.get_async(key) == expected_value
