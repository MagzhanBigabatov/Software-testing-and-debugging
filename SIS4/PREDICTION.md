# Prediction (written before any load test was run)

Written before the first Locust run.
the comparison with the measurements is in REPORT.md.

## Inputs

| Parameter | Value | Source |
|---|---|---|
| Worker slots (shared by all endpoints) | 8 | `WORKERS` in `target.py` |
| Work time GET /items | 50 ms | `target.py` |
| Work time GET /items/[id] | 20 ms | `target.py` |
| Work time GET /search | 200 ms | `target.py` |
| Mix | 60 % / 30 % / 10 % | `@task(6/3/1)` in `locustfile.py` |
| Think time Z | uniform 0.5–1.5 s, mean 1.0 s | `between(0.5, 1.5)` |

## 1. Server capacity

Mean work time per request for this mix:

S = 0.6 × 50 + 0.3 × 20 + 0.1 × 200 = 30 + 6 + 20 = **56 ms**

Capacity = WORKERS / S = 8 / 0.056 s = **≈ 143 req/s** (theoretical upper bound).

## 2. Load per virtual user

At low load the response time R ≈ S ≈ 56 ms (plus a millisecond or two of HTTP overhead),
so one user makes one request every Z + R ≈ 1.056 s:

per user ≈ 1 / 1.056 ≈ **0.95 req/s**

## 3. Users at the knee

Little's Law for a closed system: N = X × (Z + R). Saturation when X reaches capacity:

N* = 143 × 1.056 ≈ **151 users** → I expect the knee at **≈ 150 users**.

## 4. Predicted numbers per load level

Above the knee throughput stays at capacity and the extra users wait in the queue:
R = N / X − Z.

| Users | Predicted throughput | Predicted GET /items p50 | Predicted GET /items p95 | Comment |
|---|---|---|---|---|
| 50 | ≈ 47 req/s | ≈ 52 ms | ≈ 60 ms | utilisation ≈ 33 %, almost no queueing |
| 100 | ≈ 94 req/s | ≈ 55 ms | ≈ 90 ms | utilisation ≈ 66 %, short queues occasionally |
| 150 | ≈ 130–140 req/s | ≈ 100–200 ms | several hundred ms | at the knee, randomness makes queues build |
| 200 | ≈ 135 req/s (flat) | ≈ 400 ms | ≈ 600 ms+ | mean R ≈ 200/143 − 1.0 ≈ 0.40 s |
| 300 | ≈ 135 req/s (flat) | ≈ 1.1 s | ≈ 1.5 s+ | mean R ≈ 300/143 − 1.0 ≈ 1.1 s |

## 5. Expected gap to theory

I expect the **measured** capacity to be about 5–10 % below 143 req/s (≈ 130–135 req/s), because:

- `time.sleep` is the minimum, not the exact work time: each request also pays for HTTP
  parsing, JSON encoding and thread switching while holding a worker slot.
- `threading.Semaphore` is not FIFO, so when a slot frees there is a short gap before a
  waiting thread wakes up and takes it.
- Locust runs on the same 12-thread laptop as the server and competes for CPU (Python GIL in
  the server, gevent loop in Locust).

I also expect the slow /search endpoint to hurt the fast endpoints above the knee: they all
wait in the same queue, so GET /items/[id] (20 ms of work) will have almost the same latency
as GET /items once the server is saturated.

Errors: I expect **0 %** errors at all levels — the server queues rather than rejects, and
Locust's default timeout is far above the predicted response times.
