# Lab 5.3 metrics

Measured from the Jira board and GitHub history at the end of the session
(board: <https://f1red-campuseats.atlassian.net/jira/software/projects/CE/boards/1>).

| Metric | Value |
| --- | --- |
| Tickets completed | 12 Done (CE-1..CE-10, CE-14, CE-15); 3 open and explained in comments (CE-11, CE-12, CE-13) |
| PRs merged | 12 (PR #1..#12) |
| PRs needing rework after review | 0 reverted / 0 formal change requests; 5 follow-up bug-fix PRs (#7 CE-6, #8 CE-7, #9 CE-8, #10 CE-9, #11 CE-10) from post-merge verification and attack testing |
| Bugs found in review (5.1) | 4: CE-8 (duplicate lines bypass quantity cap), CE-11 (unbounded order history), CE-12 (internal ports + spoofable X-User-Id), CE-13 (non-idempotent order creation) |
| Bugs found by tests in 5.2 | 2 new from attack tests (CE-9 catalog oversized id 500, CE-10 order oversized id 500); CE-8 was also reproduced by the attack tests and is counted under review |
| Bugs found during Docker end-to-end verification (before Part 5) | 2: CE-6 (httpx missing at runtime), CE-7 (gateway 307 on noun-root paths) |
| Lines of code written fully by hand | 0 — all service code, tests and docs were authored through the AI agent tools and reviewed; no manual edits were needed |

## Ticket → PR traceability

| Ticket | PR | Branch | Outcome |
| --- | --- | --- | --- |
| CE-14 (setup, PR #1 referenced CE-0 in branch/commit) | [#1](https://github.com/F1red003/campuseats/pull/1) | `CE-0-project-conventions` | Merged; CLAUDE.md conventions + api-contract-check skill |
| CE-1 | [#2](https://github.com/F1red003/campuseats/pull/2) | `CE-1-scaffold-catalog` | Merged; 2 tests |
| CE-2 | [#3](https://github.com/F1red003/campuseats/pull/3) | `CE-2-catalog-restaurants-menu` | Merged; 8 tests |
| CE-3 | [#4](https://github.com/F1red003/campuseats/pull/4) | `CE-3-scaffold-order` | Merged; 2 tests |
| CE-4 | [#5](https://github.com/F1red003/campuseats/pull/5) | `CE-4-create-order` | Merged; 33 tests + contract check |
| CE-5 | [#6](https://github.com/F1red003/campuseats/pull/6) | `CE-5-order-history` | Merged; 41 tests |
| CE-6 | [#7](https://github.com/F1red003/campuseats/pull/7) | `CE-6-order-httpx-runtime-dep` | Merged; order container starts |
| CE-7 | [#8](https://github.com/F1red003/campuseats/pull/8) | `CE-7-gateway-noun-root-route` | Merged; 15 gateway tests |
| CE-8 | [#9](https://github.com/F1red003/campuseats/pull/9) | `CE-8-duplicate-order-lines` | Merged; 44 order tests |
| CE-9 | [#10](https://github.com/F1red003/campuseats/pull/10) | `CE-9-catalog-path-id-bounds` | Merged; 12 catalog tests |
| CE-10 | [#11](https://github.com/F1red003/campuseats/pull/11) | `CE-10-order-path-id-bounds` | Merged; 51 order tests incl. attack suite |
| CE-15 | [#12](https://github.com/F1red003/campuseats/pull/12) | `CE-15-docs-deliverables` | Merged; deliverables docs |
| CE-11, CE-12, CE-13 | — | — | Not fixed; each has an explanation comment on the ticket |

Every PR description links its Jira ticket and lists the tests run. Branch
names follow `CE-<n>-short-slug` and commits use `CE-<n>: <summary>`.
