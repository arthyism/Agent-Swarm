# Agent-Swarm HTTP Gateway

This gateway exposes the Agent-Swarm gRPC memory service as HTTP/JSON. It is
intended to make integration with browser applications and AI Town simple.

## Setup

Create a virtual environment and install the gateway dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r gateway/requirements.txt
```

## Run

Start the Agent-Swarm gRPC server first:

```bash
./single_node/grpc_server 50051 ./agent_log 3 10000
```

Then start the HTTP gateway in another terminal:

```bash
python3 -m gateway.http_server
```

The gateway listens on `http://127.0.0.1:8080` and forwards to
`localhost:50051`. Override the defaults with `AGENT_SWARM_HTTP_PORT` and
`AGENT_SWARM_GRPC_TARGET`.

## API

Store a memory:

```bash
curl -X POST http://127.0.0.1:8080/v1/memories \
  -H 'Content-Type: application/json' \
  -d '{"key":"agent-1-memory-1","payload":"research note","timestamp":"2026-08-16","embedding":[0.1,0.2,0.3]}'
```

Read a memory:

```bash
curl http://127.0.0.1:8080/v1/memories/agent-1-memory-1
```

Search memories:

```bash
curl -X POST http://127.0.0.1:8080/v1/memories/search \
  -H 'Content-Type: application/json' \
  -d '{"query_embedding":[0.1,0.2,0.3],"k":5}'
```

Health check:

```bash
curl http://127.0.0.1:8080/healthz
```

Run unit tests with:

```bash
python3 -m unittest gateway.test_http_server
```
