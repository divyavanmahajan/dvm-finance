# Tasks

## 1. Sort, log, and retry the fetch

- [x] 1.1 In `parsers/fx.py`, add `RateCache` (a `dict` with `failure`) and a function that sorts an exception into `certificate`, `network`, or `other`. Verify with unit tests for `ssl.SSLCertVerificationError`, a `URLError` that wraps it, `TimeoutError`, a `URLError` with a DNS error, `HTTPError`, and `ET.ParseError`.
- [x] 1.2 Change `parse_ecb_xml` to log `ecb_fetch_failed` for each failed attempt, to retry one time after a `network` failure, and to return a `RateCache` with `failure` set. Verify with tests that replace `urlopen`: a certificate error makes one call, a timeout then success makes two calls and gives the rates.
- [x] 1.3 Change `build_rate_cache` to return a `RateCache` that carries the failure of the 90-day fetch or the history fetch. Verify with a test.

## 2. Tell the user the kind of failure

- [x] 2.1 Add `RatesUnavailableError.for_cache(cache)` and the messages for `certificate` and `network`. Keep `RATES_UNAVAILABLE_MESSAGE` for `other` and for a plain `dict`. Verify with unit tests.
- [x] 2.2 In `parsers/seb.py` and `parsers/ftfcu.py`, raise `RatesUnavailableError.for_cache(...)` with the rate cache. Verify with parser tests: a cache with `failure="certificate"` gives the certificate message, and a plain empty `dict` gives the current message.
- [x] 2.3 Update the fx module docstring and the "Amounts in another currency" section of `web/help/features.md` in ASD-STE100. Verify that the help page test passes.

## 3. Verification

- [x] 3.1 Run `pytest`, `pytest --cov=abn_combined`, and `ruff check .`. Verify that all pass and that the coverage stays at or above 80%.

## Workflow follow-up

- Archive the change with `openspec archive fix-ecb-fetch-diagnostics`.
