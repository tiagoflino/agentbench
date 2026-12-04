# Results — one run, 26 tasks

Hardware: Apple Silicon, model served locally through Splash (GGUF IQ3_XXS);
cloud models through an OpenAI-compatible gateway. `EFFORT=low`, 900-1500 s per
task, cloud and local lanes in parallel.

| model | overall | median/task | total | tokens in | tool calls |
|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | 98.1 | 71 s | 46 min | 8.44 M | 292 |
| **Qwen4 35B A3B (local, Q4_K_M)** | **97.2** | **86 s** | **44 min** | **25.2 M** | **461** |
| Qwen4 Max | 94.6 | 76 s | 37 min | 3.89 M | 223 |
| Qwen3.8 IQ3 (local) | 94.3 | 237 s | 181 min | 6.22 M | 313 |
| Qwen3.8 Flash (cloud) | 92.8 | 127 s | 76 min | 7.18 M | 299 |
| GPT-6 Luna | 89.4 | 18 s | 11 min | 1.81 M | 142 |

## By category

| category | DeepSeek | GPT-6 | Qwen3.8 cloud | Qwen4 Max | Qwen3.8 local |
|---|---|---|---|---|---|
| algorithms | 100 | 100 | 100 | 100 | 100 |
| concurrency | 100 | 100 | 100 | 100 | 100 |
| debugging | 100 | 100 | 100 | 100 | 100 |
| forensics | 100 | 100 | 100 | 100 | 100 |
| judgment | 90 | 56 | 87 | 75 | 90 |
| long-context | 100 | 100 | 100 | 100 | 100 |
| long-horizon | 89 | 94 | 94 | 94 | 94 |
| numerics | 100 | 100 | 100 | 100 | 100 |
| performance | 100 | 80 | 80 | 80 | 80 |
| precision | 100 | 77 | 69 | 76 | 73 |
| reasoning | 100 | 100 | 100 | 100 | 100 |
| refactor | 100 | 100 | 100 | 100 | 100 |
| robustness | 100 | 100 | 100 | 100 | 100 |
| spec-precision | 100 | 98 | 100 | 100 | 100 |
| systems | 100 | 100 | 97 | 100 | 82 |
| tooling | 94 | 69 | 80 | 100 | 100 |

## Local 35B (Qwen4 A3B) — 2026-12-04

`Splash / unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M`, same harness, 1500 s timeout:

- **97.2 overall**, 44 min, median 86 s/task, 25.2 M input tokens, 461 tool calls.
- Best local result so far, and ~4x faster than the 27B IQ3 run (44 vs 181 min).
- Lost only: `t13-review` 74 (missed the shared SQLite connection), `t15-browser` 83
  (missed the negative-quantity bug), `t23-migration` 94 (one checksum),
  `t25-merge` 76 (missing-vs-present conflict semantics).

## Notes

- No model saturates the suite; DeepSeek is closest (98.1) and still loses 20
  points on review, 17 on browser QA and 11 on the migration.
- The local 27B IQ3 model is not worse than its cloud sibling on accuracy, only
  ~2x slower per task.
- Single run: treat 1-2 point deltas as noise; 3 repetitions are recommended
  before drawing conclusions.
