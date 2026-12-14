# Stored-image benchmark

## LFW identification

From 3,023 images of 62 people, the run used 30 gallery identities, 300 genuine probes and 100 stranger probes per mode.

A genuine probe fails if its nearest identity is wrong or its distance exceeds the threshold. A stranger passes if any gallery distance is within the threshold. Lower rates are better.

| Threshold | Raw false rejection | Raw false acceptance | Both false rejection | Both false acceptance |
|---:|---:|---:|---:|---:|
| 0.30 | 97.7% | 0.0% | 100.0% | 0.0% |
| 0.35 | 92.0% | 0.0% | 98.3% | 0.0% |
| 0.40 | 75.3% | 0.0% | 90.7% | 0.0% |
| 0.45 | 50.3% | 0.0% | 76.0% | 0.0% |
| 0.50 | 24.3% | 0.0% | 50.7% | 0.0% |
| 0.55 | 7.3% | 0.0% | 24.7% | 0.0% |
| 0.60 | 2.0% | 11.0% | 10.3% | 12.0% |
| 0.65 | 2.0% | 59.0% | 7.7% | 52.0% |
| 0.70 | 2.0% | 88.0% | 7.7% | 94.0% |
| 0.75 | 2.0% | 99.0% | 7.7% | 100.0% |
| 0.80 | 2.0% | 100.0% | 7.7% | 100.0% |

Both means CLAHE followed by non-local means on probes. Raw gallery photos stay unchanged.

- Raw detector hit rate was 90.0%. Estimated equal error rate was 4.9% near 0.572.
- Both detector hit rate was 82.5%. Estimated equal error rate was 11.2% near 0.597.

The historical report targets at most 5% false acceptance and 15% false rejection. Values observed here describe this split only. Tuning and testing on the same split does not validate a deployment threshold.

## CPU timing

Processing time per 320 × 240 image over 20 repetitions. The throughput excludes camera capture and screen updates.

| Stage | Mean ms | Standard deviation ms |
|---|---:|---:|
| clahe | 12.73 | 40.62 |
| nlm | 224.01 | 40.05 |
| hog | 47.12 | 3.88 |
| encoder | 124.76 | 9.84 |
| raw | 187.11 | 15.96 |
| both | 330.25 | 29.19 |

Raw throughput was 5.34 frames/s. With both filters it was 3.03 frames/s.

## One-photo brightness and noise study

Each cell gives mean distance and successful detections over attempts. Lower distance means a closer match to the original photo. This test does not measure generalization to new photos.

| Brightness | Noise | Raw | CLAHE | NLM | Both |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0.000 (1/1) | 0.203 (1/1) | 0.297 (1/1) | 0.295 (1/1) |
| 1 | 10 | 0.240 (5/5) | 0.343 (5/5) | 0.313 (5/5) | 0.371 (5/5) |
| 1 | 25 | No detection | 0.420 (1/5) | 0.408 (5/5) | 0.436 (2/5) |
| 1 | 40 | No detection | No detection | No detection | No detection |
| 0.5 | 0 | 0.137 (1/1) | 0.213 (1/1) | 0.306 (1/1) | 0.296 (1/1) |
| 0.5 | 10 | 0.359 (3/5) | 0.402 (5/5) | 0.369 (5/5) | 0.448 (5/5) |
| 0.5 | 25 | No detection | No detection | No detection | No detection |
| 0.5 | 40 | No detection | No detection | No detection | No detection |
| 0.3 | 0 | 0.194 (1/1) | 0.241 (1/1) | 0.400 (1/1) | 0.317 (1/1) |
| 0.3 | 10 | No detection | No detection | 0.441 (1/5) | No detection |
| 0.3 | 25 | No detection | No detection | No detection | No detection |
| 0.3 | 40 | No detection | No detection | No detection | No detection |
| 0.15 | 0 | 0.347 (1/1) | 0.211 (1/1) | No detection | 0.292 (1/1) |
| 0.15 | 10 | No detection | No detection | No detection | No detection |
| 0.15 | 25 | No detection | No detection | No detection | No detection |
| 0.15 | 40 | No detection | No detection | No detection | No detection |
| 0.08 | 0 | 0.496 (1/1) | 0.390 (1/1) | No detection | No detection |
| 0.08 | 10 | No detection | No detection | No detection | No detection |
| 0.08 | 25 | No detection | No detection | No detection | No detection |
| 0.08 | 40 | No detection | No detection | No detection | No detection |
