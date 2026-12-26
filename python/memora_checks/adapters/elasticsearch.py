# SPDX-License-Identifier: Apache-2.0
"""Export the first hit per query from Elasticsearch or OpenSearch results."""

from collections.abc import Mapping
from .. import _rows


def _matches(response: object) -> list[object]:
    if isinstance(response, Mapping):
        hits_obj = response.get("hits")
    else:
        hits_obj = getattr(response, "hits", None)

    if hits_obj is None:
        raise ValueError("Expected Elasticsearch or OpenSearch response with 'hits'.")

    if isinstance(hits_obj, Mapping):
        hits = hits_obj.get("hits")
    else:
        hits = getattr(hits_obj, "hits", None)

    if hits is None:
        raise ValueError("Expected Elasticsearch or OpenSearch response with 'hits'.")
    if not isinstance(hits, list):
        raise ValueError("Expected Elasticsearch or OpenSearch results with a list of hits.")
    return hits


def to_cases(
    responses: list[object],
    expected: list[str | int | None],
    *,
    questions: list[str],
) -> list[dict]:
    """Pair Elasticsearch or OpenSearch query responses with expected IDs in query order.

    Pass one search response per query. The first hit's ``_id`` is used
    and an empty hits list records ``None``. Use the original questions or
    stable labels in both runs so reordering is detected.
    No Elasticsearch or OpenSearch client dependency is required.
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
        hit = hits[0]
        if isinstance(hit, Mapping):
            if "_id" not in hit:
                raise ValueError("Every Elasticsearch or OpenSearch hit needs an _id.")
            return hit["_id"]
        try:
            if not hasattr(hit, "_id"):
                raise ValueError("Every Elasticsearch or OpenSearch hit needs an _id.")
            return hit._id
        except (TypeError, AttributeError):
            raise ValueError("Every Elasticsearch or OpenSearch hit needs an _id.")

    cases = [
        {"question": question, "expected": label, "actual": _first_id(hits)}
        for question, label, hits in zip(questions, expected, map(_matches, responses), strict=True)
    ]
    return [
        {"question": row["question"], "expected": row["expected"], "actual": row["actual"]}
        for row in _rows(cases, observed=True)
    ]
