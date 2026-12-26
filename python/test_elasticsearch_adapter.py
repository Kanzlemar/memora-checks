# SPDX-License-Identifier: Apache-2.0

import unittest

from memora_checks.adapters import elasticsearch


class StandInResponse:
    def __init__(self, data):
        self._data = data

    def __getitem__(self, key):
        return self._data[key]


class TestElasticsearchAdapter(unittest.TestCase):
    def test_normal_response(self):
        responses = [
            {"hits": {"total": {"value": 1}, "hits": [{"_id": "returns", "_score": 1.2, "_source": {"title": "Returns"}}]}}
        ]
        expected = ["returns"]
        questions = ["What is the return policy?"]

        cases = elasticsearch.to_cases(responses, expected, questions=questions)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["actual"], "returns")
        self.assertEqual(cases[0]["expected"], "returns")
        self.assertEqual(cases[0]["question"], "What is the return policy?")

    def test_empty_response(self):
        responses = [{"hits": {"total": {"value": 0}, "hits": []}}]
        expected = [None]
        questions = ["Unknown topic"]

        cases = elasticsearch.to_cases(responses, expected, questions=questions)
        self.assertEqual(cases[0]["actual"], None)

    def test_stand_in_object(self):
        resp = StandInResponse({"hits": {"hits": [{"_id": "doc-1"}]}})
        responses = [resp]
        expected = ["doc-1"]
        questions = ["test"]

        cases = elasticsearch.to_cases(responses, expected, questions=questions)
        self.assertEqual(cases[0]["actual"], "doc-1")

    def test_missing_hits_raises_value_error(self):
        responses = [{"took": 5}]
        with self.assertRaises(ValueError) as ctx:
            elasticsearch.to_cases(responses, [None], questions=["test"])
        self.assertIn("Elasticsearch", str(ctx.exception))

    def test_hit_without_id_raises_value_error(self):
        responses = [{"hits": {"hits": [{"_score": 1.0}]}}]
        with self.assertRaises(ValueError) as ctx:
            elasticsearch.to_cases(responses, [None], questions=["test"])
        self.assertIn("Elasticsearch", str(ctx.exception))

    def test_list_length_mismatch_raises_value_error(self):
        responses = [{"hits": {"hits": []}}]
        expected = [None, None]
        questions = ["test"]
        with self.assertRaises(ValueError):
            elasticsearch.to_cases(responses, expected, questions=questions)


if __name__ == "__main__":
    unittest.main()
