# Veris (`veris-lakehouse`)

**Multi-Rail Payment Settlement & Suspense Reconciliation Lakehouse on Databricks**

Veris is an end-to-end payment operations data platform built on Databricks Unity Catalog and Delta Lake. It reconciles high-volume payment flows across **Core Banking ledgers**, **instant payment switch callbacks**, **Mobile Money (MoMo/PSP) settlement statements**, and **dynamic fee/tariff rules** - using integer minor-unit accounting (e.g. cents), deterministic auto-clearing rules, and a guardrailed AI triage workflow for unresolved suspense exceptions.

---

## Why Veris?

Payment operations across multiple settlement rails routinely suffer from timing cut-off shifts ($T+1$ postings), withheld operator/switch fees, duplicate webhook callbacks, and missing legs that pile up in suspense accounts. Veris separates **high-throughput deterministic clearing** from **human-supervised exception triage**:

* **Zero Floating-Point Drift:** All monetary fields (`gross_amount_minor`, `fee_amount_minor`, `net_amount_minor`) are modeled as exact 64-bit integers.
* **Quarantine-First Ingestion:** Malformed JSON payloads, missing external reference IDs, and invalid amounts are isolated into a `quarantine` Delta table without stalling downstream streams.
* **Deterministic Auto-Clear Engine:** Automatically clears exact matches, cut-off boundary shifts, and expected tariff fee variances before an LLM is ever invoked.
* **Guardrailed Suspense Triage Agent:** Investigates remaining exceptions using read-only Unity Catalog tools, cites exact transaction IDs and timestamps, and enforces a deterministic Policy Gate requiring human analyst sign-off before any adjustment or reversal.

---

## End-to-End Architecture

![Veris lakehouse architecture: sources flow through ingest, Unity Catalog storage layers, and serving into dashboards and the Ops Triage App](lakehouse-architecture.png)

Veris is organized across five logical stages governed by Unity Catalog, orchestrated and deployed via Lakeflow Jobs, Databricks Asset Bundles & the Databricks Terraform Provider, and monitored end-to-end:

1. **Sources**
   * **MoMo Settlements** *(semi-structured JSONL)* — Mobile money & PSP batch settlement drops.
   * **Switch Callbacks** *(semi-structured JSONL)* — Real-time instant payment switch callbacks.
   * **Core Banking Ledger** *(structured CDC Parquet)* — Internal suspense/clearing account postings (`c`/`u`/`d` change events).
   * **Fee & Tariff Rules** *(structured CDC Parquet)* — Rail-specific basis-point/fixed fees and daily GMT cut-off windows.
2. **Ingest**
   * **Raw Landing & CDC Zones** — Staged batch and CDC drops (AWS S3 / Unity Catalog Volumes).
   * **Auto Loader (`cloudFiles`)** — Micro-batch ingestion with schema enforcement and raw-line validation split.
   * **Auto CDC (`MERGE`)** — Sequence-ordered upsert application for Core Banking ledger entries.
   * **Fee & Tariff Rules** load directly into a Unity Catalog reference table, bypassing the landing zones.
3. **Storage (Unity Catalog + Delta Lake on an AWS S3 managed storage bucket)**
   * **Fee & Tariff Rules (reference table)** — Effective rail fee and cut-off schedules, used for the Silver tariff join and by the Auto-Clear Engine.
   * **`quarantine`** — Malformed payloads and schema/validation failures isolated with reason codes.
   * **`bronze`** — Immutable raw ingested rail events and CDC change logs with `_source_file` and `_ingested_at_gmt` lineage metadata.
   * **`silver`** — Deduplicated, GMT-normalized, and enriched rail and ledger entities joined against effective tariff windows.
   * **`gold`** — Reconciled settlement pairs (`matched_settlements`) and aged exception queues (`suspense_exception_queue`).
4. **Serve**
   * **Databricks SQL (Serverless Warehouse)** — Low-latency SQL serving layer for BI and operational reporting.
   * **Deterministic Auto-Clear Engine** — Waterfall SQL/PySpark rule engine clearing `AUTO_CLEARED`, `CLEARED_TIMING_DRIFT` ($T+1$ cut-off), and `CLEARED_NET_OF_FEE` pairs.
   * **Suspense Triage Agent** — Mosaic AI reasoning agent with read-only Unity Catalog tools + deterministic **Policy Gate** for root-cause classification (`CUT_OFF_DRIFT`, `FEE_MISMATCH`, `DUPLICATE_RETRY`, `ORPHAN_TIMEOUT`).
5. **Analyse & Consume**
   * **Databricks AI/BI Dashboards** — Pipeline health, ingestion latency, schema drift, and quarantine rate monitoring.
   * **Operations Dashboard (Power BI)** — Executive & finance visibility into auto-clear rates, suspense aging buckets, and fee variance.
   * **Ops Triage App (Databricks App)** — Human-in-the-loop review console for inspecting agent evidence packets and signing off on adjustments or reversals.

---

## Governance

Governance is enforced in **Unity Catalog**:

* **Column masks** on phone numbers and account IDs.
* **Row filters** that limit each team to its own data.

The **Suspense Triage Agent is propose-only**:

* It recommends resolutions and never writes to ledger or settlement tables.
* Every adjustment or reversal requires human analyst sign-off, regardless of value. A value threshold may be added later.
* Every input and output is audited.

---

## Operational SLAs & Observability

Observability spans `Ingest`, `Storage`, and `Serve` via **Unity Catalog System Tables & Lineage**, **Lakehouse Monitoring**, and **Databricks SQL Alerts** (Slack / Email / Webhooks):

| SLA Domain | Metric (SLI) | Target SLA | Breach Action |
| :--- | :--- | :--- | :--- |
| **Ingestion Freshness** | Landing-to-Bronze latency | **$\le 5$ min** (P95) rail callbacks; **$\le 15$ min** CDC batches | Trigger DataOps lag alert |
| **Daily Recon Close** | Bronze $\rightarrow$ Gold pipeline completion | Complete by **07:30 GMT** daily ($T+1$ close) | Page on-call engineer at 07:15 GMT if incomplete |
| **Data Quality** | Quarantine rate & ledger balance conservation | **$< 0.5\%$** quarantine rate; **0 minor units** unexplained drift | Halt auto-clear & fire quarantine spike alert |
| **Suspense Resolution** | Auto-clear rate & exception turnaround | **$\ge 92\%$** auto-clear; **$< 4\text{h}$** triage packet; **$< 24\text{h}$** high-value sign-off | Escalate aged items in `Ops Triage App` |

---

## Repository Structure

```text
veris-lakehouse/
├── databricks.yml                     # Databricks Asset Bundle (dev / prod targets & Lakeflow job)
├── pyproject.toml                     # Project metadata, dependencies & tool config (managed by uv)
├── uv.lock                            # Locked dependency versions (commit this)
├── .python-version                    # Python version uv uses locally (3.12)
├── src/
│   ├── 01_generate_synthetic_rails.py # Multi-rail synthetic dataset generator (250k–500k txns)
│   ├── 02_bronze_autoloader.py        # Auto Loader ingestion + Quarantine routing
│   ├── 03_silver_normalize_rails.py   # Deduplication, GMT normalization & CDC merge
│   └── 04_gold_reconcile_suspense.py  # Deterministic matching, auto-clear & suspense aging
└── data/
    └── landing/
        ├── statements_and_callbacks/  # Semi-structured mobile money & switch JSONL drops
        └── cdc_ledger_and_tariffs/    # Structured Core Ledger & Tariff CDC Parquet batches
```

---

## Local Development

Veris uses [uv](https://docs.astral.sh/uv/) to manage Python and dependencies through `pyproject.toml`.

```bash
# Install uv (once)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create .venv with Python 3.12 and install all dependencies from uv.lock
uv sync

# Turn on the Git hooks (once per clone)
git config core.hooksPath .githooks

# Run tests and lint
uv run pytest
uv run ruff check .
uv run ruff format .

# Add dependencies
uv add <package>             # runtime dependency
uv add --dev <package>       # dev-only dependency (tests, linting)
```
