"""Read-only SQL gate for the Echelon DB pilot.

`is_read_only(sql)` returns (True, None) if the SQL is a single read
query (SELECT or WITH ... SELECT) with no write keywords anywhere.
Returns (False, reason) otherwise.

Design intent: defense-in-depth alongside Echelon's server-side
read-only role. We do NOT trust the LLM not to accidentally emit a
write query.
"""
import re

# Top-level keywords that imply a write. Matched as whole words anywhere
# in the (comment-stripped, string-stripped) SQL.
_DENIED_KEYWORDS = (
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
    "GRANT", "REVOKE", "TRUNCATE", "MERGE", "REPLACE", "CALL", "EXEC",
)

_ALLOWED_FIRST_TOKENS = ("SELECT", "WITH")


def _strip_comments_and_strings(sql: str) -> str:
    """Remove block comments, line comments, and string literals — so the
    keyword scan doesn't see a denied word inside a comment or a quoted
    string. We don't try to parse SQL; we just blank these regions out
    while preserving lengths roughly.
    """
    # Block comments /* ... */
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    # Line comments -- ... \n
    sql = re.sub(r"--[^\n]*", " ", sql)
    # Single-quoted strings (with simple '' escape handling)
    sql = re.sub(r"'(?:''|[^'])*'", "''", sql)
    # Double-quoted identifiers don't typically contain SQL keywords we
    # care about, but blank them too for safety.
    sql = re.sub(r'"(?:""|[^"])*"', '""', sql)
    return sql


def _first_token(sql: str) -> str:
    """Return the first non-whitespace word of `sql`, uppercased.
    Returns '' if there is nothing."""
    m = re.search(r"\b[A-Za-z_]+\b", sql)
    return m.group(0).upper() if m else ""


def _has_multi_statement(sql: str) -> bool:
    """Return True if `sql` (already comment/string-stripped) has any
    non-trailing semicolon — i.e., multiple statements.
    A single trailing semicolon (with optional whitespace after) is fine.
    """
    # Find all semicolons
    indices = [i for i, c in enumerate(sql) if c == ";"]
    if not indices:
        return False
    # Allow ONLY one semicolon, and only if everything after it is whitespace
    if len(indices) > 1:
        return True
    tail = sql[indices[0] + 1:].strip()
    return tail != ""


def is_read_only(sql: str) -> tuple[bool, str | None]:
    """Return (True, None) if `sql` is a safe single read query.
    Return (False, reason) otherwise."""
    if sql is None or not sql.strip():
        return False, "empty SQL"

    scrubbed = _strip_comments_and_strings(sql)

    if not scrubbed.strip():
        return False, "SQL contains only comments / whitespace"

    first = _first_token(scrubbed)
    if first not in _ALLOWED_FIRST_TOKENS:
        return False, f"first token must be SELECT or WITH (got {first!r})"

    # Multi-statement check
    if _has_multi_statement(scrubbed):
        return False, "multi-statement SQL is not allowed"

    # Denied-keyword scan anywhere in the scrubbed SQL
    upper = scrubbed.upper()
    for kw in _DENIED_KEYWORDS:
        if re.search(rf"\b{kw}\b", upper):
            return False, f"forbidden keyword {kw} appears in SQL"

    return True, None
