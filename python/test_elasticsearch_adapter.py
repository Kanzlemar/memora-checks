# SPDX-License-Identifier: Apache-2.0
import unittest
from memora_checks.adapters import elasticsearch


class StandInHits:
    def __init__(self, hits):
        self.hits = hits

    def __getitem__(self, item):
        if item == "hits":
            return self.hits
        raise KeyError(item)


class StandInResponse:
    def __init__(self, hits):
        self.hits = StandInHits(hits)


class StandInHit:
    def __init__(self, _id):
        self._id = _id


class TestElasticsearchAdapter(unittest.TestCase):
    def test_normal_response(self):
        responses = [
            {"hits": {"total": {"value": 1}, "hits": [{"_id": "doc-1", "_score": 1.2, "_source": {"title": "Returns"}}]}}
        ]
        cases = elasticsearch.to_cases(responses, ["doc-1"], questions=["What is returns?"])
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["actual"], "doc-1")

    def test_empty_response(self):
        responses = [{"hits": {"total": {"value": 0}, "hits": []}}]
        cases = elasticsearch.to_cases(responses, [None], questions=["Missing?"])
        self.assertEqual(cases[0]["actual"], None)

    def test_stand_in_object(self):
        # A small stand-in object that supports dict-like or attribute access
        responses = [StandInResponse([{"_id": "doc-2"}]))]
        cases = elasticsearch.to_cases(responses, ["doc-2"], questions=["Test?"])
        self.assertEqual(cases[0]["actual"], "doc-2")

    def test_response_without_hits(self):
        responses = [{"took": 5}]
        with self.assertRaises(ValueError) as ctx:
            elasticsearch.to_cases(responses, [None], questions=["Bad?"])
        self.assertIn("Elasticsearch", str(ctx.exception))

    def test_hit_without_id(self):
        responses = [{"hits": {"hits": [{"_source": {}}]}}]
        with self.assertRaises(ValueError) as ctx:
            elasticsearch.to_cases(responses, [None], questions=["No id?"])
        self.assertIn("Elasticsearch", str(ctx.exception))

    def test_lists_of_different_lengths(self):
        responses = [{"hits": {"hits": []}}]
        with self.assertRaises(ValueError):
            elasticsearch.to_cases(responses, [None, None], questions=["Q1"])


if __name__ == "__main__":
    unittest.main()
