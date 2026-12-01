# Ingestion report

<!-- generated:start -->
_Generated 30 Nov 2026 15:11 from the database._

| What | Count |
|---|---|
| Documents in the database | 88 |
| Pages | 331 |
| Tokens of text (characters divided by 4) | 206,189 |
| Files the parser gave up on | 0 |
| Documents with an extracted record | 66 |
| Documents whose extraction failed | 0 |

| Queue | Count |
|---|---|
| Ingest jobs started | 8 |
| Items finished (done or skipped) | 55 |
| Items that needed more than one try | 47 |
| Items in the dead-letter list | 37 |

Model calls for extraction: 245 | tokens in 215,717 | tokens out 96,436 | cost (INR) Rs 3.98

Last job `a54ac76f842748408ab5eef6cd9d18cb`: 5 requested, 0 ok, 5 failed, 0.3 minutes.

Dead-letter list by stage: gave up after 3 tries 32, download blocked 5
<!-- generated:end -->

## What I learnt

1. Redis helps manage background jobs using a queue.
2. ARQ workers process ingestion jobs asynchronously and retry failed jobs.
3. A dead-letter queue helps track failed jobs without losing their status.
