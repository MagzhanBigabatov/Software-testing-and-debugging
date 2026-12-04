# SIS 4 — Simple Performance Test Report

Software Testing and Debugging · KBTU 2026

## 1. Project Objective

The goal of this assignment was to create a small application for performance testing, run it with Locust, and study how its response time changes when the number of virtual users increases.

I used a local HTTP server based on the Week 12 practice task. I changed its worker limit and added endpoints with different processing times. All tests were performed on `127.0.0.1`; no public website or external service was tested.

## 2. Test Application

The application is implemented in `target.py`. It uses a shared pool of **8 worker slots**. Each request must acquire one of these slots before it is processed.

| Endpoint | Processing time | Purpose |
|---|---:|---|
| `GET /items` | 50 ms | Returns the product list |
| `GET /items/<id>` | 20 ms | Returns one product |
| `GET /search` | 200 ms | Simulates a slower search operation |
| Other paths | 1 ms | Returns HTTP 404 |

All three main endpoints use the same worker pool. This makes it possible to see how the slower search operation affects the other requests. The server returns static JSON responses and does not use a database. It listens only on `127.0.0.1:8000`.

## 3. Workload Model

I used three operations in the workload. Their proportions are defined by the task weights in `locustfile.py`.

| Operation | Share | Locust task weight |
|---|---:|---:|
| `GET /items` | 60 % | `@task(6)` |
| `GET /items/[id]` | 30 % | `@task(3)` |
| `GET /search?q=phone` | 10 % | `@task(1)` |

The wait time between requests is between **0.5 and 1.5 seconds**, with an average of 1 second. Each virtual user waits for a response before sending another request, so this is a closed workload model.

I assumed this request mix because I did not have real usage analytics. The idea was that customers open the product list most often, view individual products less often, and use search less frequently. At 200 users, the measured mix was 59.7 % / 30.6 % / 9.7 %, which is close to the planned proportions.

## 4. Performance Requirement

I used the following performance requirement for the `GET /items` operation:

> With **100 concurrent users** running the 60/30/10 workload: **p95 below 100 ms**, **p99 below 200 ms**, and **error rate below 1 %**, sustained for **2 minutes**, on the test laptop with the target and Locust running on the same machine, using static responses and no database.

The requirement is checked against `GET /items`, not against the combined statistics of all endpoints. The search endpoint is intentionally slower, so its response times affect the aggregated percentiles.

## 5. Test Environment and Conditions

| Parameter | Value |
|---|---|
| Computer | Laptop, AMD Ryzen 5 5600H, 6 cores / 12 threads, 16 GB RAM |
| Operating system | Windows 10 Home, version 22H2 (10.0.19045) |
| Python | 3.12.7 |
| Locust | 2.48.0 |
| Test location | Target and Locust on the same machine, using `127.0.0.1:8000` |
| Data | No database; static JSON responses of approximately 30–40 bytes |
| Load levels | 50, 100, 125, 150, 200, and 300 users |
| Spawn rate | Users divided by 5 per second; approximately 5 seconds to reach the target load |
| Run duration in the original measurements | 120 seconds per level, including ramp-up |
| Measured statistics period | Approximately 115 seconds per level after ramp-up |
| Raw data | `results/u<N>_stats.csv` and `results/u<N>_stats_history.csv` |

Each load level was a separate Locust run. Statistics were reset after the users had started, and the server was kept running between levels with a short pause.

**Duration note:** the original run used `--run-time 120s`, which included the ramp-up period. Therefore, the saved statistics cover approximately 115 seconds rather than a full 2 minutes. The latency results below are valid for that measured period, but the 2-minute duration part of the requirement was not fully verified. The run script now uses 125 seconds by default so a repeat test can measure approximately 120 seconds after ramp-up.

## 6. Test Results

The following table shows the aggregated results for all three endpoints. The offered load is an estimate based on approximately 0.947 requests per second per user at low load. Throughput is the number of requests the server actually completed.

| Users | Estimated offered load (req/s) | Throughput (req/s) | Requests | p50 (ms) | p95 (ms) | p99 (ms) | Error rate |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 47 | 46.8 | 5,373 | 53 | 200 | 210 | 0 % |
| 100 | 95 | 93.2 | 10,700 | 54 | 200 | 220 | 0 % |
| 125 | 118 | 115.5 | 13,276 | 55 | 210 | 250 | 0 % |
| 150 | 142 | 133.7 | 15,359 | 98 | 280 | 370 | 0 % |
| 200 | 189 | **142.1** | 16,307 | 400 | 580 | 690 | 0 % |
| 300 | 284 | **141.3** | 16,241 | 1,100 | 1,300 | 1,500 | 0 % |

### 6.1. GET /items Results

The requirement is defined for this endpoint, so I checked its percentiles separately.

| Users | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | Result |
|---:|---:|---:|---:|---:|---:|---:|---|
| 50 | 3,268 | 28.5 | 54 | 55 | 57 | 0 % | Pass |
| 100 | 6,502 | 56.6 | 54 | 77 | 110 | 0 % | Pass* |
| 125 | 8,000 | 69.6 | 56 | 120 | 160 | 0 % | Fail — p95 |
| 150 | 9,300 | 80.9 | 99 | 240 | 310 | 0 % | Fail — p95, p99 |
| 200 | 9,740 | 84.9 | 400 | 550 | 610 | 0 % | Fail — p95, p99 |
| 300 | 9,716 | 84.5 | 1,100 | 1,300 | 1,400 | 0 % | Fail — p95, p99 |

*At 100 users, the latency and error-rate limits passed during the approximately 115 seconds that were measured. The full 2-minute duration still needs to be confirmed with a repeat run.*

### 6.2. Other Endpoints

| Users | `/items/[id]` p50 | p95 | p99 | `/search` p50 | p95 | p99 |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 24 | 25 | 28 | 201 | 210 | 210 |
| 100 | 24 | 50 | 89 | 201 | 230 | 280 |
| 125 | 26 | 97 | 140 | 210 | 270 | 320 |
| 150 | 65 | 200 | 270 | 250 | 380 | 470 |
| 200 | 370 | 530 | 600 | 550 | 700 | 800 |
| 300 | 1,100 | 1,300 | 1,400 | 1,300 | 1,400 | 1,500 |

All values in this table are milliseconds. The error rate was 0 % for both endpoints at every load level. The complete endpoint-level tables, including request count, throughput, mean response time, maximum response time and error rate, are available in results/summary.md.

## 7. Results Analysis and Prediction

The throughput increased as the number of users grew from 50 to 150. At 200 users it reached **142.1 requests per second**, and at 300 users it remained almost the same at **141.3 requests per second**. This shows that adding more users no longer increased the amount of completed work.

For the 60/30/10 workload, the average processing time is **56 ms** per request: `0.6 × 50 + 0.3 × 20 + 0.1 × 200 = 56 ms`. With 8 worker slots, the theoretical capacity is `8 / 0.056`, or approximately **143 requests per second**. With an average think time of 1 second, one virtual user is expected to generate about `1 / (1 + 0.056) = 0.95 requests per second` at low load.

Based on these results, the saturation point, or **knee**, is between **150 and 200 concurrent users**. At 150 users the server was already close to its maximum throughput. At 200 and 300 users, response times increased significantly while throughput stayed almost flat.

The performance requirement starts failing earlier. At 100 users, `GET /items` had p95 of 77 ms and p99 of 110 ms. At 125 users, p95 increased to 120 ms and exceeded the 100 ms limit. Therefore, the p95 requirement fails between 100 and 125 users, before the server reaches its throughput limit.

The aggregated p95 should not be used to judge the `GET /items` requirement by itself. At low load, 10 % of the requests are search requests that take around 200 ms by design. This raises the aggregated p95 even when the product-list endpoint is still responding quickly. That is why I reported the percentiles for each endpoint separately.

### 7.1. Little's Law Check

For this closed workload, Little's Law can be checked as `N = X × (R + Z)`, where `N` is the number of virtual users, `X` is measured throughput, `R` is the aggregated mean response time, and `Z` is the average think time. The configured think time is uniform from 0.5 to 1.5 seconds, so its expected mean is 1 second.

| Users | Throughput X (req/s) | Mean response R (ms) | Average think Z (s) | Calculated users X × (R + Z) |
|---:|---:|---:|---:|---:|
| 50 | 46.78 | 59.96 | 1.00 | 49.6 |
| 100 | 93.19 | 64.62 | 1.00 | 99.2 |
| 125 | 115.50 | 75.62 | 1.00 | 124.2 |
| 150 | 133.69 | 119.70 | 1.00 | 149.7 |
| 200 | 142.07 | 408.04 | 1.00 | 200.0 |
| 300 | 141.26 | 1,117.05 | 1.00 | 299.1 |

The calculated values are close to the configured user counts at every level. This is a consistency check for the closed workload and the recorded aggregate response times; it is not a separate measurement of server capacity.

### 7.2. Prediction Compared with Measurements

I prepared the prediction before the first load test. The original prediction is kept in PREDICTION.md.

| Parameter | Prediction | Measured result | Assessment |
|---|---|---|---|
| Theoretical capacity | About 143 req/s | 142.1 req/s at 200 users | Close |
| Measured capacity | 130–135 req/s | 142.1 req/s | Prediction was too low |
| Requests per user at low load | About 0.95 req/s | 46.8 / 50 = 0.94 req/s | Close |
| Users at the knee | About 151 | Between 150 and 200 | Close |
| Requirement on `GET /items` | Expected to pass at 100 users | Passed latency limits at 100, failed p95 at 125 | Close |
| Errors | 0 % | 0 % | Correct |

I expected the measured capacity to be 5–10 % below the theoretical value. In reality, it was only about 0.6 % lower. My estimate included HTTP processing and other overhead, but most of that work does not occupy one of the eight worker slots. The semaphore limits only the work performed inside the shared section of the server. This explains why the measured throughput was closer to the theoretical capacity than I expected.

The slower `/search` endpoint also affects the other operations because they share the same worker pool. At high load, even the faster product-detail request has to wait for an available slot. This is one of the main reasons response times rise sharply after the knee.

## 8. Conclusion

The test showed that the server can process approximately **142 requests per second**. Its knee is between **150 and 200 users**. After that point, throughput stops growing, but response times continue to increase.

For the `GET /items` performance requirement, the latency limits passed at 100 users and p95 failed at 125 users. The error rate remained at 0 % in all recorded runs. The test measured approximately 115 seconds after ramp-up, so one additional run with the corrected 125-second total duration is needed to confirm the full 2-minute requirement.

If I continued this work, I would first test what happens when the slow search endpoint uses a separate worker pool. I would also check whether increasing the number of worker slots improves throughput, and add a queue limit so that overloaded requests do not wait indefinitely.

## 9. What I Learned

This assignment helped me understand how to prepare and interpret a basic performance test. I learned how to:

- Create a local target application with endpoints that have different processing times.
- Describe a workload using task weights and think time in Locust.
- Compare throughput with response-time percentiles instead of relying only on averages.
- Identify the point where adding more users no longer increases throughput.
- Compare a prediction with real measurements and explain why the results were different.

The raw Locust statistics, history files, run conditions, and generated summary are kept in the `results/` folder.
