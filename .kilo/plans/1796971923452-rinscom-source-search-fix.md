# Plan: Fix Rinscom-only source search

## Goal
Make search return Rinscom catalog results when only Rinscom source is selected.

## Root Cause
API determines `active_source` from request sources but does not ensure the hybrid engine's loaded catalog matches it. Rinscom-only requests can run against a stale non-Rinscom catalog. Additionally `get_catalog_stats` prefers the qtool site catalog, masking Rinscom stats.

## Affected Files
- `api.py`: `_run_single_search`, `_run_batch_queries`
- `src/engine.py`: `switch_source`, `get_catalog_stats`
- `streamlit_app.py`: source checkbox handling (verify)
- `src/hybrid_search.py`: search filtering by source

## Changes
1. In API search helpers, call `eng.switch_source(active_source)` for `rinscom`/`both` before searching.
2. Make `get_catalog_stats` report hybrid catalog stats when `active_source` is `rinscom`/`both`, not site catalog.
3. Ensure `switch_source("rinscom")` reloads `CATALOG_RINSCOM_CSV` and sets active source.
4. Add regression tests for Rinscom-only search in `tests/test_search.py` or API tests.

## Validation
- Select only Rinscom in Streamlit; search known Rinscom SKU; expect results.
- Run `pytest tests/test_search.py`.
- Verify `/api/source/status` active_source and total for Rinscom.

## Risks
- Global engine state mutation across concurrent requests; guard with state lock.
- Site catalog may still be used for qtool-only; preserve that path.
