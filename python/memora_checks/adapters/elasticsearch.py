# SPDX-License-Identifier: Apache-2.0
"""Export the first hit per query from Elasticsearch or OpenSearch results."""

from collections.abc import Mapping

from .. import _rows


def _hits(response: object) -> list[object]:
    if isinstance(response, Mapping):
        hits_wrapper = response.get("hits")
    else:
        hits_wrapper = getattr(response, "hits", None)
        if hits_wrapper is None and hasattr(response, "get"):
            try:
                hits_wrapper = response.get("hits")
            except Exception:
                pass
    if not isinstance(hits_wrapper, Mapping) and not hasattr(hits_wrapper, "get") and not isinstance(hits_wrapper, list):
        # Try checking if response supports indexing or attribute access
        pass

    if isinstance(response, Mapping):
        hits_wrapper = response.get("hits")
    elif hasattr(response, "get") and callable(getattr(response, "get", None)):
        try:
            hits_wrapper = response.get("hits")
        except Exception:
            hits_wrapper = getattr(response, "hits", None)
    else:
        hits_wrapper = getattr(response, "hits", None)

    if hits_wrapper is None:
        raise ValueError("Expected 'hits' object in Elasticsearch or OpenSearch response.")

    if isinstance(hits_wrapper, Mapping):
        hits = hits_wrapper.get("hits")
    elif hasattr(hits_wrapper, "get") and callable(getattr(hits_wrapper, "get", None)):
        try:
            hits = hits_wrapper.get("hits")
        except Exception:
            hits = getattr(hits_wrapper, "hits", None)
    else:
        hits = getattr(hits_wrapper, "hits", None)
        if hits is None and hasattr(hits_wrapper, "__getitem__"):
            try:
                hits = hits_wrapper["hits"]
            except Exception:
                pass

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
        if isinstance(first, Mapping):
            doc_id = first.get("_id")
        elif hasattr(first, "get") and callable(getattr(first, "get", None)):
            try:
                doc_id = first.get("_id")
            except Exception:
                doc_id = getattr(first, "_id", None)
        else:
            doc_id = getattr(first, "_id", None)
            if doc_id is None and hasattr(first, "__getitem__"):
                try:
                    doc_id = first["_id"]
                except Exception:
                    pass
        if doc_id is None:
            raise ValueError("Every Elasticsearch or OpenSearch hit needs an _id field.")
        return doc_id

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
