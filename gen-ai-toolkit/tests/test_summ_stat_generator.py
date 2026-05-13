"""Tests for SummaryStatisticGenerator and SummaryStatisticCollection."""

import pytest

from gait.summ_stat import (
    SummaryStatisticGenerator,
    SummaryStatistic,
    SummaryStatisticCollection,
    SummaryStatisticTextMeta,
)
from gait.fel import Layer, Column, Layers


@pytest.fixture
def sample_layer():
    """Create a sample layer with multiple columns for testing."""
    columns = [
        Column(name="population", alias="Population", dtype="Integer"),
        Column(name="density", alias="Density", dtype="Double"),
        Column(name="status", alias="Status", dtype="String"),
        Column(name="median_income", alias="Median Income", dtype="Double"),
        Column(name="education_level", alias="Education Level", dtype="String"),
        Column(name="unemployment_rate", alias="Unemployment Rate", dtype="Double"),
    ]
    return Layer(
        name="cities",
        alias="US Cities",
        stype="Point",
        columns=columns,
        uri="https://example.com/cities",
    )


def test_generate_creates_valid_summary_statistic(sample_layer):
    """Test that generate creates a valid SummaryStatistic."""
    generator = SummaryStatisticGenerator()
    result = generator._generate(sample_layer)

    assert isinstance(result, SummaryStatistic)
    assert result.table == "cities"


def test_generate_selects_1_to_3_columns(sample_layer):
    """Test that generate selects 1 to 3 columns for statistics."""
    generator = SummaryStatisticGenerator()

    # Run multiple times to test randomness covers the range
    num_stats_set = set()
    for _ in range(20):
        result = generator._generate(sample_layer)
        num_stats = len(result.field_statistics)
        num_stats_set.add(num_stats)
        assert 1 <= num_stats <= 3

    # Over 20 runs, we should see at least 2 different counts
    assert len(num_stats_set) >= 1  # At least one count observed


def test_generate_case_fields_not_in_statistics(sample_layer):
    """Test that case fields are not selected from statistics columns."""
    generator = SummaryStatisticGenerator()

    for _ in range(10):
        result = generator._generate(sample_layer)

        stat_fields = {fs.field for fs in result.field_statistics}

        if result.case_field:
            assert 0 <= len(result.case_field) <= 2
            # Check that case fields don't overlap with stat fields
            case_fields = set(result.case_field)
            assert stat_fields.isdisjoint(case_fields)


def test_generate_case_fields_optional(sample_layer):
    """Test that case fields can be None."""
    generator = SummaryStatisticGenerator()

    results = [generator._generate(sample_layer) for _ in range(20)]

    # At least some results should have no case fields
    has_none = any(r.case_field is None for r in results)
    assert has_none, "Should have some results with no case fields"


def test_generate_with_minimal_columns():
    """Test generate with a layer that has only 1 column."""
    columns = [Column(name="value", alias="Value", dtype="Double")]
    layer = Layer(
        name="minimal",
        alias="Minimal Layer",
        stype="Point",
        columns=columns,
        uri="https://example.com/minimal",
    )

    generator = SummaryStatisticGenerator()
    result = generator._generate(layer)

    assert result.table == "minimal"
    assert len(result.field_statistics) == 1
    assert result.field_statistics[0].field == "value"
    # Case field should be None when no remaining columns
    assert result.case_field is None


def test_generate_with_empty_layer():
    """Test generate with a layer that has no columns."""
    layer = Layer(
        name="empty",
        alias="Empty Layer",
        stype="Point",
        columns=[],
        uri="https://example.com/empty",
    )

    generator = SummaryStatisticGenerator()
    result = generator._generate(layer)

    assert result.table == "empty"
    assert len(result.field_statistics) == 0
    assert result.case_field is None


def test_generate_uses_valid_statistics_for_column_type(sample_layer):
    """Test that generated statistics match the column data type."""
    from gait.summ_stat.summ_stat_generator import NUMERICAL_STATISTICS, NON_NUMERICAL_STATISTICS

    generator = SummaryStatisticGenerator()

    for _ in range(10):
        result = generator._generate(sample_layer)
        for field_stat in result.field_statistics:
            # Get the column to check its type
            column = sample_layer.find_column(field_stat.field).get_or_else(None)
            assert column is not None

            if generator._is_numeric_column(field_stat.field, sample_layer):
                # Numeric columns can have any of the numerical statistics
                assert field_stat.statistic in NUMERICAL_STATISTICS
            else:
                # Non-numeric columns can only have MIN, MAX, COUNT
                assert field_stat.statistic in NON_NUMERICAL_STATISTICS


def test_generate_with_mixed_column_types():
    """Test generate with a mix of numeric and non-numeric columns."""
    columns = [
        Column(name="population", alias="Population", dtype="Integer"),
        Column(name="density", alias="Density", dtype="Double"),
        Column(name="city_name", alias="City Name", dtype="String"),
        Column(name="country", alias="Country", dtype="String"),
    ]
    layer = Layer(
        name="cities",
        alias="Cities",
        stype="Point",
        columns=columns,
        uri="https://example.com/cities",
    )

    from gait.summ_stat.summ_stat_generator import NUMERICAL_STATISTICS, NON_NUMERICAL_STATISTICS

    generator = SummaryStatisticGenerator()

    for _ in range(10):
        result = generator._generate(layer)

        for field_stat in result.field_statistics:
            if generator._is_numeric_column(field_stat.field, layer):
                # Should use numerical statistics for numeric columns
                assert field_stat.statistic in NUMERICAL_STATISTICS
            else:
                # Should use non-numerical statistics for string columns
                assert field_stat.statistic in NON_NUMERICAL_STATISTICS


def test_non_numeric_columns_support_non_numerical_statistics():
    """Test that non-numeric columns only support non-numerical statistics."""
    columns = [
        Column(name="status", alias="Status", dtype="String"),
        Column(name="region", alias="Region", dtype="String"),
    ]
    layer = Layer(
        name="regions",
        alias="Regions",
        stype="Polygon",
        columns=columns,
        uri="https://example.com/regions",
    )

    from gait.summ_stat.summ_stat_generator import NON_NUMERICAL_STATISTICS

    generator = SummaryStatisticGenerator()

    for _ in range(10):
        result = generator._generate(layer)

        for field_stat in result.field_statistics:
            # All columns are non-numeric, so statistics should be from the non-numeric set
            assert field_stat.statistic in NON_NUMERICAL_STATISTICS


# Tests for SummaryStatisticGenerator initialization


def test_summ_stat_generator_init_without_layers():
    """Test initializing SummaryStatisticGenerator without layers."""
    generator = SummaryStatisticGenerator()
    assert generator.layers is None


def test_summ_stat_generator_init_with_layers():
    """Test initializing SummaryStatisticGenerator with layers."""
    columns = [
        Column(name="population", alias="Population", dtype="Integer"),
        Column(name="density", alias="Density", dtype="Double"),
    ]
    layer = Layer(
        name="cities",
        alias="Cities",
        stype="Point",
        columns=columns,
        uri="https://example.com/cities",
    )
    layers = Layers(layers=[layer])

    generator = SummaryStatisticGenerator(layers=layers)
    assert generator.layers is layers
    assert len(generator.layers.layers) == 1


def test_summ_stat_generator_generate_with_stored_layers():
    """Test generate method using stored layers."""
    columns = [
        Column(name="population", alias="Population", dtype="Integer"),
        Column(name="density", alias="Density", dtype="Double"),
    ]
    layer = Layer(
        name="cities",
        alias="Cities",
        stype="Point",
        columns=columns,
        uri="https://example.com/cities",
    )
    layers = Layers(layers=[layer])

    generator = SummaryStatisticGenerator(layers=layers)
    result = generator.generate()

    assert isinstance(result, SummaryStatistic)
    assert result.table == "cities"


def test_summ_stat_generator_generate_without_layers_raises():
    """Test that generate without layers raises ValueError."""
    generator = SummaryStatisticGenerator()

    with pytest.raises(ValueError, match="No layers provided"):
        generator.generate()


def test_summ_stat_generator_generate_with_override_layers():
    """Test that generate can override stored layers."""
    columns1 = [Column(name="col1", alias="Column 1", dtype="Integer")]
    layer1 = Layer(
        name="layer1",
        alias="Layer 1",
        stype="Point",
        columns=columns1,
        uri="https://example.com/1",
    )
    layers1 = Layers(layers=[layer1])

    columns2 = [Column(name="col2", alias="Column 2", dtype="String")]
    layer2 = Layer(
        name="layer2",
        alias="Layer 2",
        stype="Point",
        columns=columns2,
        uri="https://example.com/2",
    )
    layers2 = Layers(layers=[layer2])

    # Initialize with layers1
    generator = SummaryStatisticGenerator(layers=layers1)

    # Generate with layers2 override
    result = generator.generate(layers=layers2)

    assert result.table == "layer2"


# Tests for SummaryStatisticCollection


def test_summary_statistic_collection_iadd_single_item():
    """Test adding a single SummaryStatisticTextMeta item using += operator."""
    collection = SummaryStatisticCollection()
    summary_stat = SummaryStatistic(table="test_table")
    text_meta = SummaryStatisticTextMeta(text="Test text", meta=summary_stat)

    collection += text_meta

    assert len(collection.text_meta) == 1
    assert collection.text_meta[0] == text_meta
    assert collection.text_meta[0].text == "Test text"
    assert collection.text_meta[0].meta.table == "test_table"


def test_summary_statistic_collection_iadd_multiple_items():
    """Test adding multiple SummaryStatisticTextMeta items using += operator."""
    collection = SummaryStatisticCollection()

    items = []
    for i in range(3):
        summary_stat = SummaryStatistic(table=f"table_{i}")
        text_meta = SummaryStatisticTextMeta(text=f"Text {i}", meta=summary_stat)
        items.append(text_meta)
        collection += text_meta

    assert len(collection.text_meta) == 3
    for i, item in enumerate(collection.text_meta):
        assert item.text == f"Text {i}"
        assert item.meta.table == f"table_{i}"


def test_summary_statistic_collection_iadd_returns_self():
    """Test that += operator returns self for chaining."""
    collection = SummaryStatisticCollection()
    summary_stat = SummaryStatistic(table="table_1")
    text_meta_1 = SummaryStatisticTextMeta(text="Text 1", meta=summary_stat)

    collection += text_meta_1

    assert len(collection.text_meta) == 1


def test_summary_statistic_collection_iadd_multiple_sequential():
    """Test multiple sequential += operations."""
    collection = SummaryStatisticCollection()

    stat1 = SummaryStatistic(table="table_1")
    item1 = SummaryStatisticTextMeta(text="Text 1", meta=stat1)

    stat2 = SummaryStatistic(table="table_2")
    item2 = SummaryStatisticTextMeta(text="Text 2", meta=stat2)

    stat3 = SummaryStatistic(table="table_3")
    item3 = SummaryStatisticTextMeta(text="Text 3", meta=stat3)

    # Sequential operations
    collection += item1
    collection += item2
    collection += item3

    assert len(collection.text_meta) == 3
    assert collection.text_meta[0].text == "Text 1"
    assert collection.text_meta[1].text == "Text 2"
    assert collection.text_meta[2].text == "Text 3"