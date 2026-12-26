# SPDX-License-Identifier: Apache-2.0
import unittest

from memora_checks.adapters.elasticsearch import to_cases


class _StandInResponse:
    def __init__(self, hits):
        self._hits = hits

    def get(self, key):
        if key == "hits":
            return {"hits": self._hits}
        return None


class ElasticsearchAdapterTest(unittest.TestCase):
    def test_normal_and_empty_responses(self):
        responses = [
            {"hits": {"total": {"value": 1}, "hits": [{"_id": "returns", "_score": 1.2}]}},
            {"hits": {"total": {"value": 0}, "hits": []}},
        }
        self.assertEqual(
            to_cases(responses, ["returns", None], questions=["First", "Second"]),
            [
                {"question": "First", "expected": "returns", "actual": "returns"},
                {"question": "Second", "expected": None, "actual": None},
            ],
        )

    def test_stand_in_object_supporting_hits(self):
        responses = [
            _StandInResponse([{"_id": "shipping"}]),
        ]
        self.assertEqual(
            to_cases(responses, ["shipping"], questions=["First"]),
            [
                {"question": "First", "expected": "shipping", "actual": "shipping"},
            ],
        )

    def test_rejects_response_without_hits(self):
        for response in ({}, {"hits": None}, {"hits": {}}):
            with self.subTest(response=response), self.assertRaisesRegex(ValueError, "Elasticsearch|OpenSearch"):
                to_cases([response], ["returns"], questions=["First"])

    def test_rejects_hit_without_id(self):
        response = {"hits": {"hits": [{"_score": 1.0}]}}
        with self.assertRaisesRegex(ValueError, "Elasticsearch|OpenSearch"):
            to_cases([response], ["returns"], questions=["First"])

    def test_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "Provide one expected ID"):
            to_cases([], ["returns"], questions=["First"])
        with self.assertRaisesRegex(ValueError, "Provide one question"):
            to_cases([{"hits": {"hits": []}}], [None], questions=["First", "Second"])
