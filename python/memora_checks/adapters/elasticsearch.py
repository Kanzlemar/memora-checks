# SPDX-License-Identifier: Apache-2.0
"""Export the first hit per query from Elasticsearch or OpenSearch results."""

from collections.abc import Mapping

from .. import _rows


-def _hits(response: object) -> list[object]:
    if not isinstance(response, Mapping):
        raise ValueError("Expected Elasticsearch or OpenSearch response mapping.")
    hits_wrapper = response.get("hits")
    if not isinstance(hits_wrapper, Mapping):
        raise ValueError("Expected 'hits' object in Elasticsearch or OpenSearch response.")
    hits = hits_wrapper.get("hits")
    if not isinstance(hits, list):
        raise ValueError("Expected 'hits' list inside 'hits' in Elasticsearch or OpenSearch response.")
    return hits


def to_cases(
    responses: list[object],
    expected: list[str | int | None],
    *,
    questions: list[str],
) -> list[dict]:
    """Pair Elasticsearch or OpenSearch query responses with expected IDs in query order.

    Pass one dictionary or object with ``hits.hits`` per query.
    The first hit's ``_id`` is used and an empty hits list records ``None``.
    Use the original questions or stable labels in both runs so reordering is detected.
    """
    if not isinstance(responses, list):
        raise ValueError("Expected a list of Elasticsearch or OpenSearch responses, one per query.")
    if not isinstance(expected, list) or len(expected) != len(responses):
        raise ValueError("Provide one expected ID or None per query.")
    if not isinstance(questions, list) or len(questions) != len(responses):
        raise ValueError("Provide one question per query.")

    def _first_id(hits: list[object]) -> object:
        if not hits:
            return None
        first = hits[0]
        if not isinstance(first, Mapping) or "_id" not in first:
            raise ValueError("Every Elasticsearch or OpenSearch hit needs an _id field.")
        return first["_id"]

    cases = [
        {
            "question": question,
            "expected": label,
            "actual": _first_id(hits),
        }
        for question, label, hits in zip(questions, expected, map(_hits, responses), strict=True)
    ]
    return [
        {"question": row.question, "expected": row.expected, "actual": row.actual}
        for row in _rows(cases, observed=True)
    ]
