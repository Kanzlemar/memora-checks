# SPDX-License-Identifier: Apache-2.0
"""Export the first hit per query from Elasticsearch or OpenSearch results."""

from collections.abc import Mapping

from .. import _rows


def _matches(response: object) -> list[Mapping[str, object]]:
    # The Elasticsearch client returns an ObjectApiResponse (not a dict),
    # but it supports indexing/subscripting like response["hits"]["hits"].
    # We must not import either client.
    try:
        hits = response["hits"]["hits"]
    except (TypeError, KeyError, IndexError) as err:
        raise ValueError("Expected Elasticsearch or OpenSearch response with hits.hits.") from err

    if not isinstance(hits, list):
        raise ValueError("Expected Elasticsearch or OpenSearch hits.hits to be a list.")
    
    for hit in hits:
        if not isinstance(hit, Mapping):
            raise ValueError("Expected each Elasticsearch or OpenSearch hit to be a mapping.")
        if "_id" not in hit:
            raise ValueError("Every Elasticsearch or OpenSearch hit needs an _id.")
    return hits


def to_cases(
    responses: list[object],
    expected: list[str | int | None],
    *,
    questions: list[str],
) -> list[dict]:
    """Pair Elasticsearch or OpenSearch query responses with expected IDs in query order.

    Pass one response object per query. The first hit's ``_id`` is used
    and an empty hits list records ``None``.
    """
    if not isinstance(responses, list):
        raise ValueError("Expected a list of Elasticsearch or OpenSearch responses, one per query.")
    if not isinstance(expected, list) or len(expected) != len(responses):
        raise ValueError("Provide one expected ID or None per query.")
    if not isinstance(questions, list) or len(questions) != len(responses):
        raise ValueError("Provide one question per query.")

    cases = [
        {"question": question, "expected": label, "actual": hits[0]["_id"] if hits else None}
        for question, label, hits in zip(questions, expected, map(_matches, responses), strict=True)
    ]
    return [
        {"question": row.question, "expected": row.expected, "actual": row.actual}
        for row in _rows(cases, observed=True)
    ]
