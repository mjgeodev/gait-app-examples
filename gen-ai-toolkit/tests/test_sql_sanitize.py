"""Tests for gait.sql_sanitize."""

import pytest

from gait.sql_sanitize import (
    _strip_string_literals,
    sanitize_identifier,
    sanitize_where_clause,
)


# ---------------------------------------------------------------------------
# _strip_string_literals
# ---------------------------------------------------------------------------

class TestStripStringLiterals:
    def test_preserves_length(self):
        s = "a = 'hello;world' AND b = 1"
        assert len(_strip_string_literals(s)) == len(s)

    def test_blanks_single_quoted_content(self):
        assert ";" not in _strip_string_literals("a = 'x;y'")

    def test_blanks_double_quoted_content(self):
        assert ";" not in _strip_string_literals('a = "x;y"')

    def test_handles_escaped_single_quotes(self):
        # O''Brien → the two '' should not end the string
        stripped = _strip_string_literals("name = 'O''Brien'")
        assert "Brien" not in stripped

    def test_handles_escaped_double_quotes(self):
        stripped = _strip_string_literals('col = "say""hello"')
        assert "hello" not in stripped

    def test_no_quotes(self):
        s = "x > 10 AND y < 20"
        assert _strip_string_literals(s) == s

    def test_adjacent_strings(self):
        stripped = _strip_string_literals("'a;b''c--d'")
        assert ";" not in stripped
        assert "--" not in stripped


# ---------------------------------------------------------------------------
# sanitize_identifier
# ---------------------------------------------------------------------------

class TestSanitizeIdentifier:
    def test_valid(self):
        assert sanitize_identifier("my_table") == "my_table"
        assert sanitize_identifier("Column1") == "Column1"
        assert sanitize_identifier("_private") == "_private"

    def test_empty(self):
        with pytest.raises(ValueError):
            sanitize_identifier("")

    def test_space(self):
        with pytest.raises(ValueError):
            sanitize_identifier("my table")

    def test_semicolon(self):
        with pytest.raises(ValueError):
            sanitize_identifier("tbl; DROP")

    def test_starts_with_digit(self):
        with pytest.raises(ValueError):
            sanitize_identifier("1col")


# ---------------------------------------------------------------------------
# sanitize_where_clause
# ---------------------------------------------------------------------------

class TestSanitizeWhereClause:
    # -- passthrough --
    def test_none(self):
        assert sanitize_where_clause(None) is None

    def test_normal_clause(self):
        assert sanitize_where_clause("population > 10000") == "population > 10000"

    # -- dangerous chars inside literals should PASS --
    def test_semicolon_inside_literal(self):
        clause = "notes = 'a;b'"
        assert sanitize_where_clause(clause) == clause

    def test_dash_dash_inside_literal(self):
        clause = "code = 'A--B'"
        assert sanitize_where_clause(clause) == clause

    def test_block_comment_inside_literal(self):
        clause = "x = '/*comment*/'"
        assert sanitize_where_clause(clause) == clause

    def test_keyword_inside_literal(self):
        clause = "desc = 'DROP TABLE'"
        assert sanitize_where_clause(clause) == clause

    def test_escaped_quote_inside_literal(self):
        clause = "name = 'O''Brien'"
        assert sanitize_where_clause(clause) == clause

    # -- dangerous tokens outside literals should REJECT --
    def test_semicolon_outside(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("1=1; DROP TABLE x")

    def test_dash_dash_outside(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("x=1 -- comment")

    def test_block_comment_outside(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("x=1 /* comment */")

    def test_union_select_outside(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("1=1 UNION SELECT * FROM secrets")

    def test_delete_outside(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("x=1; DELETE FROM users")

    def test_semicolon_after_literal(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("name = 'safe' ; DROP TABLE x")

    def test_comment_after_literal(self):
        with pytest.raises(ValueError):
            sanitize_where_clause("name = 'safe' -- oops")
