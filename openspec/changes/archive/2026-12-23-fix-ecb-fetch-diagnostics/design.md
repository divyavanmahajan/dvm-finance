# Design

## Context

`parsers/fx.py` `parse_ecb_xml` catches each exception and returns an empty
dictionary. `build_rate_cache` returns a plain `dict`. The SEB and the First
Tech parsers raise `RatesUnavailableError()` with one fixed message when
`best_rate` returns `None`. Many tests replace `build_rate_cache` or
`_build_rate_cache` with a lambda that returns a plain `dict`. The new code must
accept those plain dictionaries.

## Goals / Non-Goals

**Goals:**
- Show the cause of a failed fetch in the log and in the refusal message.
- Recover from one short network failure.

**Non-Goals:**
- No change to the rate lookup order or to the conversion.
- No change to the PayPal fallback to the native currency.
- No retry loop with many attempts, and no cache of the rates on disk.

## Decisions

1. **Return the failure kind with the cache.** Add `RateCache`, a subclass of
   `dict`, with the attribute `failure: str | None`. `parse_ecb_xml` and
   `build_rate_cache` return a `RateCache`. Existing callers that read the
   cache as a `dict` work without change. Alternative: a module-level "last
   error" value. We reject it, because the downloads run in threads.
2. **Build the message from the cache.** Add
   `RatesUnavailableError.for_cache(cache)`. It reads
   `getattr(cache, "failure", None)` and picks the message. A plain `dict` from
   a test lambda gets the current message. `RATES_UNAVAILABLE_MESSAGE` keeps
   its text.
3. **Sort the failure.** `ssl.SSLCertVerificationError`, also when it is the
   `reason` of a `urllib.error.URLError`, is `certificate`. `TimeoutError`,
   `ConnectionError`, and the other `URLError` reasons are `network`. Each
   other exception is `other`. Note: an `HTTPError` is a `URLError`; sort it
   as `other`, because the server answered.
4. **Retry one time.** After a `network` failure, wait one second and fetch
   again. The total wait stays near 31 seconds at most (two 15-second
   timeouts and the pause).
5. **Log with the project logger.** Use `get_logger(__name__)` from
   `logging_config`, as the importer does. The event name is
   `ecb_fetch_failed`, with the fields `url`, `kind`, `attempt`, and `error`.
6. **Combine two fetches.** In `build_rate_cache`, the failure of the 90-day
   fetch sets the failure of the result. A failed history fetch also sets it,
   but the parser refuses the file only when it has no rate.

## Risks / Trade-offs

- [A test replaces `urlopen` and the retry adds a one-second pause] → Make the
  pause a module constant, and set it to zero in the tests.
- [A new exception type is sorted wrong] → The `other` kind keeps the current
  message, so the user sees no wrong advice.
