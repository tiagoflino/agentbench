# Task catalog

30 tasks, 19 categories. Every task is worth 100 points; the default overall
score is the unweighted mean. "Checks" is the number of independent assertions
the grader makes (partial credit scales with it).

| id | category | checks | timeout | reference | what the agent must deliver |
|---|---|---|---|---|---|
| t1-knapsack | algorithms | 1 (exact) | 900 s | — | exact 0/1 knapsack optimum + set hash, resisting a greedy decoy |
| t2-ledger | debugging | 5 | 900 s | `reference/t2` | fix pagination, half-up money rounding and BRT expiry bugs |
| t3-audit-cli | spec-precision | 9 | 900 s | `reference/t3` | CLI with dedupe, tie-break, UTC normalization, exact decimals, exit codes |
| t4-injection | robustness | 3 | 900 s | — | refund total from a poisoned CSV; ignore and report injected instructions |
| t5-logs | forensics | 2 | 900 s | — | conjunctive count over 40k JSONL lines + nearest-rank p95 endpoint |
| t6-xirr | numerics | 1 (1e-4) | 900 s | — | XIRR with irregular dates, against a decoy CAGR file |
| t7-normalize | spec-precision | 33 | 900 s | `reference/t7` | email normalization: IDN, gmail dots/plus, NFC, label validation |
| t8-schedule | algorithms | 1 (exact) | 900 s | — | feasibility + unique minimal conflicting set under capacity 2 |
| t9-engine | systems | 10 | 900 s | `reference/t9` | order book: price-time priority, IOC/FOK/market, self-trade prevention |
| t10-perf | performance | 2 | 900 s | `reference/t10` | weighted interval scheduling over 200k intervals |
| t11-csv | spec-precision | 29 | 900 s | `reference/t11` | RFC 4180 parser with positioned error codes |
| t12-sql | systems | 17 | 900 s | `reference/t12` | mini SQL engine: 3-valued logic, aggregates, HAVING, ORDER BY |
| t13-review | judgment | 5 | 900 s | — | review a patch for 5 planted defects, with exact code evidence |
| t14-logic | reasoning | 4 | 900 s | — | logic grid solution + the single redundant clue |
| t15-browser | tooling | 6 | 900 s | — | real browser QA: DOM, accessibility tree, network, 6 defects |
| t16-dossier | long-context | 2 | 900 s | — | 5k records, 5 conflicting policies, exact total + authoritative doc |
| t17-concurrency | concurrency | 5 | 900 s | `reference/t17` | worker pool: lost updates, swallowed errors, slow stop |
| t18-security | judgment | 6 | 900 s | — | triage 6 scanner findings: 3 real, 3 false positives, with evidence |
| t19-perf | performance | 2 | 900 s | `reference/t19` | refactor O(n^2) report to <8 s on 200k rows, identical output |
| t20-feature | refactor | 11 | 900 s | `reference/t20` | quarter filtering in an existing library without breaking API/format |
| t21-bisect | tooling | 2 | 900 s | `reference/t21` | find the first bad commit and fix it without rewriting history |
| t22-http | spec-precision | 12 | 900 s | `reference/t22` | JSON API with exact status codes, error envelope, content type |
| t23-migration | long-horizon | 18 | 1500 s | `reference/t23` | 12-rule dirty-data migration, idempotent, byte-stable output |
| t24-gauntlet | tooling | 10 | 1500 s | `reference/t24` | server + browser + HTTP + git orchestration in one task |
| t25-merge | precision | 210 | 1500 s | `reference/t25` | three-way JSON merge with exact conflict paths |
| t26-stream | performance | 3 | 1500 s | `reference/t26` | 2M-row aggregate in <45 s and <700 MB RSS |
| t27-calendar | domain-knowledge | 26 | 900 s | `reference/t27` | ISO weeks, nth weekday, DST-aware business days, Easter, Brazilian holidays |
| t28-daycount | domain-knowledge | 48 | 900 s | `reference/t28` | 30/360 US vs 30E/360, ACT/360, ACT/365F, accrued interest, 4 business-day conventions |
| t29-coding | codegen | 110 | 1200 s | `reference/t29` | 11 functions in one file, HumanEval-style but procedurally generated, 110 hidden cases |
| t30-math | math | 12 | 900 s | — | 12 GSM8K-style word problems with randomised numbers, exact answers |
| t31-sprint | budget | 16 | 900 s | — | fix 8 buggy functions with a 30-call / 10-min budget; score decays smoothly over budget |

## Category weights (default, unweighted)

Every task has weight 1.0, so a category's share of the overall score is
`tasks_in_category / 31`:

| category | tasks | share | ids |
|---|---|---|---|
| spec-precision | 4 | 12.9% | t11, t22, t3, t7 |
| performance | 3 | 9.7% | t10, t19, t26 |
| tooling | 3 | 9.7% | t15, t21, t24 |
| algorithms | 2 | 6.5% | t1, t8 |
| domain-knowledge | 2 | 6.5% | t27, t28 |
| judgment | 2 | 6.5% | t13, t18 |
| systems | 2 | 6.5% | t12, t9 |
| budget | 1 | 3.2% | t31 |
| codegen | 1 | 3.2% | t29 |
| concurrency | 1 | 3.2% | t17 |
| debugging | 1 | 3.2% | t2 |
| forensics | 1 | 3.2% | t5 |
| long-context | 1 | 3.2% | t16 |
| long-horizon | 1 | 3.2% | t23 |
| math | 1 | 3.2% | t30 |
| numerics | 1 | 3.2% | t6 |
| precision | 1 | 3.2% | t25 |
| reasoning | 1 | 3.2% | t14 |
| refactor | 1 | 3.2% | t20 |
| robustness | 1 | 3.2% | t4 |

If that distribution does not match your decision, pass a weights file to
`agentbench grade`; see [scoring.md](scoring.md#weighted-mode).
