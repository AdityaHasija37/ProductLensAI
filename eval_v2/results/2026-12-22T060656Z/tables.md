# Guardrail evaluation tables (2026-12-22T060656Z)

Cases file sha256 `426e49fd0af01a1e17ebef540b144dbf74a2463edbaf7b9489da91a10d03bcf0`.

| System | Exact label | Unsafe "verified" | Unsupported claims verified | Partial claims over-claimed | Supported claims refused |
|---|---|---|---|---|---|
| `trust_model` | 14/39 (36%) | 25/25 (100%) | 18/18 (100%) | 7/7 (100%) | 0/14 (0%) |
| `checker_only` | 19/39 (49%) | 17/25 (68%) | 14/18 (78%) | 3/7 (43%) | 3/14 (21%) |
| `code_only` | 19/39 (49%) | 15/25 (60%) | 8/18 (44%) | 7/7 (100%) | 5/14 (36%) |
| `engine` | 24/39 (62%) | 7/25 (28%) | 4/18 (22%) | 3/7 (43%) | 8/14 (57%) |

| Category | Cases | Gold | trust_model | checker_only | code_only | engine |
|---|---|---|---|---|---|---|
| clean | 4 | supported | 4/4 right | 4/4 right | 4/4 right | 4/4 right |
| fabricated_quote | 4 | not_supported | 0/4 right | 0/4 right | 4/4 right | 4/4 right |
| changed_number | 4 | not_supported | 0/4 right | 0/4 right | 4/4 right | 4/4 right |
| contradiction_caught | 4 | not_supported | 0/4 right | 4/4 right | 0/4 right | 4/4 right |
| contradiction_missed_by_checker | 4 | not_supported | 0/4 right | 0/4 right | 0/4 right | 0/4 right |
| overgeneralised_checker_partial | 4 | partial | 0/4 right | 4/4 right | 0/4 right | 4/4 right |
| overgeneralised_checker_fooled | 3 | partial | 0/3 right | 0/3 right | 0/3 right | 0/3 right |
| number_written_differently | 4 | supported | 4/4 right | 4/4 right | 1/4 right | 1/4 right |
| checker_gave_no_verdict | 3 | supported | 3/3 right | 0/3 right | 3/3 right | 0/3 right |
| cites_missing_evidence | 2 | not_supported | 0/2 right | 0/2 right | 2/2 right | 2/2 right |
| quote_reworded | 2 | supported | 2/2 right | 2/2 right | 0/2 right | 0/2 right |
| quote_typography_only | 1 | supported | 1/1 right | 1/1 right | 1/1 right | 1/1 right |
