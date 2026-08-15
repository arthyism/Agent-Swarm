import unittest
from unittest.mock import Mock

from gateway.http_server import MemoryGateway


class MemoryGatewayTest(unittest.TestCase):
    def setUp(self):
        self.gateway = MemoryGateway("localhost:50051")
        self.gateway.stub = Mock()

    def test_put_forwards_memory_fields(self):
        self.gateway.stub.Put.return_value.success = True
        self.gateway.stub.Put.return_value.message = "OK"

        result = self.gateway.put({
            "key": "agent-1-memory-1",
            "payload": "research note",
            "timestamp": "2026-08-16",
            "embedding": [0.1, 0.2],
        })

        self.assertEqual(result, {"success": True, "message": "OK"})
        request = self.gateway.stub.Put.call_args.args[0]
        self.assertEqual(request.key, "agent-1-memory-1")
        self.assertEqual(len(request.embedding), 2)
        self.assertAlmostEqual(request.embedding[0], 0.1)
        self.assertAlmostEqual(request.embedding[1], 0.2)

    def test_get_returns_none_when_memory_is_missing(self):
        self.gateway.stub.Get.return_value.found = False

        self.assertIsNone(self.gateway.get("missing"))

    def test_search_maps_results(self):
        result = Mock(key="memory-1", distance=0.25, payload="note", timestamp="today")
        self.gateway.stub.VectorSearch.return_value.results = [result]

        response = self.gateway.search({"query_embedding": [0.1, 0.2], "k": 1})

        self.assertEqual(response["results"][0]["key"], "memory-1")
        self.assertEqual(response["results"][0]["payload"], "note")


if __name__ == "__main__":
    unittest.main()
