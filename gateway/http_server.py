#!/usr/bin/env python3
"""HTTP/JSON gateway for the Agent-Swarm gRPC memory service."""

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

import grpc

from single_node import agent_swarm_pb2, agent_swarm_pb2_grpc


class MemoryGateway:
    def __init__(self, grpc_target):
        self.channel = grpc.insecure_channel(grpc_target)
        self.stub = agent_swarm_pb2_grpc.AgentSwarmStub(self.channel)

    def put(self, body):
        request = agent_swarm_pb2.PutRequest(
            key=body["key"],
            payload=body.get("payload", ""),
            timestamp=body.get("timestamp", ""),
            embedding=body["embedding"],
        )
        response = self.stub.Put(request)
        if not response.success:
            raise RuntimeError(response.message)
        return {"success": response.success, "message": response.message}

    def get(self, key):
        response = self.stub.Get(agent_swarm_pb2.GetRequest(key=key))
        if not response.found:
            return None
        return {
            "key": response.key,
            "payload": response.payload,
            "timestamp": response.timestamp,
            "embedding": list(response.embedding),
        }

    def search(self, body):
        response = self.stub.VectorSearch(
            agent_swarm_pb2.VectorSearchRequest(
                query_embedding=body["query_embedding"],
                k=body["k"],
            )
        )
        return {
            "results": [
                {
                    "key": result.key,
                    "distance": result.distance,
                    "payload": result.payload,
                    "timestamp": result.timestamp,
                }
                for result in response.results
            ]
        }


def _json_body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    return json.loads(handler.rfile.read(length))


class GatewayRequestHandler(BaseHTTPRequestHandler):
    gateway = None

    def _send_json(self, status, body):
        encoded = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(encoded)

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/healthz":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        prefix = "/v1/memories/"
        if path.startswith(prefix) and path != prefix:
            memory = self.gateway.get(unquote(path[len(prefix):]))
            if memory is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "memory not found"})
            else:
                self._send_json(HTTPStatus.OK, memory)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "route not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = _json_body(self)
            if path == "/v1/memories":
                self._send_json(HTTPStatus.OK, self.gateway.put(body))
                return
            if path == "/v1/memories/search":
                self._send_json(HTTPStatus.OK, self.gateway.search(body))
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "route not found"})
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except grpc.RpcError as error:
            self._send_json(HTTPStatus.BAD_GATEWAY, {"error": error.details()})
        except RuntimeError as error:
            self._send_json(HTTPStatus.BAD_GATEWAY, {"error": str(error)})

    def log_message(self, format, *args):
        return


def serve(host, port, grpc_target):
    GatewayRequestHandler.gateway = MemoryGateway(grpc_target)
    server = ThreadingHTTPServer((host, port), GatewayRequestHandler)
    print(f"HTTP gateway listening on http://{host}:{port}")
    print(f"Forwarding memory requests to gRPC target {grpc_target}")
    server.serve_forever()


if __name__ == "__main__":
    serve(
        os.getenv("AGENT_SWARM_HTTP_HOST", "127.0.0.1"),
        int(os.getenv("AGENT_SWARM_HTTP_PORT", "8080")),
        os.getenv("AGENT_SWARM_GRPC_TARGET", "localhost:50051"),
    )
