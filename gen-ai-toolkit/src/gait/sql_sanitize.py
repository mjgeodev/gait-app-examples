"""SQL sanitization utilities to prevent injection in dynamically constructed queries.

These functions validate identifiers (table/column names) and WHERE clauses
that are interpolated into SQL strings via f-strings.  The WHERE clauses in
this codebase are intentionally SQL fragments produced by the LLM, so they
cannot be parameterized.  Instead we guard against multi-statement injection,
DDL/DML smuggling, and comment-based attacks.
"""

from __future__ import annotations

import re

# Valid SQL identifier: starts with letter/underscore, then alphanumeric/underscore.
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# DDL / DML keywords that must never appear in a WHERE clause.
_DANGEROUS_KEYWORDS_RE = re.compile(
    r"\b("
    r"DROP|CREATE|ALTER|TRUNCATE|INSERT|UPDATE|DELETE|MERGE"
    r"|EXEC|EXECUTE|GRANT|REVOKE|ATTACH|DETACH|COPY|EXPORT|IMPORT"
    r"|UNION\s+ALL|UNION\s+SELECT"
    r")\b",
    re.IGNORECASE,
)


def _strip_string_literals(clause: str) -> str:
    """Return *clause* with the contents of string literals and quoted identifiers replaced by spaces.

    Handles single-quoted strings (``'...'``), double-quoted identifiers
    (``"..."``), and escaped quotes within them (``''``, ``""``).  The
    returned string has the same length as the input so that any regex
    match positions still correspond to the original text, but the
    interior of every quoted span is blanked out so that tokens inside
    literals are not inspected.
    """
    result = list(clause)
    i = 0
    length = len(clause)
    while i < length:
        ch = clause[i]
        if ch in ("'", '"'):
            quote = ch
            # Blank the opening quote
            result[i] = " "
            i += 1
            while i < length:
                if clause[i] == quote:
                    if i + 1 < length and clause[i + 1] == quote:
                        # Escaped quote ('') or ("") — blank both and continue
                        result[i] = " "
                        result[i + 1] = " "
                        i += 2
                    else:
                        # Closing quote
                        result[i] = " "
                        i += 1
                        break
                else:
                    result[i] = " "
                    i += 1
        else:
            i += 1
    return "".join(result)


def sanitize_identifier(name: str) -> str:
    """Validate a SQL identifier (table name, column name, alias).

    Only allows ``[A-Za-z_][A-Za-z0-9_]*``.

    :param name: The identifier to validate.
    :return: The validated identifier.
    :raises ValueError: If *name* is empty or contains characters outside
        the allowed set.
    """
    if not name or not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name


def sanitize_where_clause(where: str | None) -> str | None:
    """Validate a WHERE clause fragment against injection attacks.

    Rejects clauses that contain — **outside of string literals** —:

    * Semicolons (multi-statement injection)
    * SQL comment sequences (``--``, ``/*``)
    * DDL / DML keywords (``DROP``, ``CREATE``, ``INSERT``, …)

    Tokens that appear inside single-quoted string literals or
    double-quoted identifiers are ignored so that legitimate filters
    like ``notes = 'a;b'`` are not rejected.

    :param where: The WHERE clause to validate, or *None*.
    :return: The validated clause, or *None*.
    :raises ValueError: If *where* contains prohibited content.
    """
    if where is None:
        return None

    # Inspect only the non-literal portions of the clause.
    unquoted = _strip_string_literals(where)

    if ";" in unquoted:
        raise ValueError(f"WHERE clause contains prohibited semicolon: {where!r}")

    if "--" in unquoted or "/*" in unquoted:
        raise ValueError(f"WHERE clause contains prohibited comment sequence: {where!r}")

    if _DANGEROUS_KEYWORDS_RE.search(unquoted):
        raise ValueError(f"WHERE clause contains prohibited keyword: {where!r}")

    return where
