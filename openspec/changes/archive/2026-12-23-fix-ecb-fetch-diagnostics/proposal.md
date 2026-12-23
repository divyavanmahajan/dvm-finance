# Proposal

## Why

On 2026-12-23, an SEB import failed with the message "The ECB exchange rates
are not available. Try again later." The real cause was a certificate error in
the release v2.4.1, which does not have the certifi fix. The parser discards
each fetch error. Thus the log did not show the cause, and the advice "try
again later" did not help the user.

GitHub issue: #21 (bug). The certificate bug itself is #20, which PR #19
fixed.

## What Changes

- The system SHALL write a log entry for each failed fetch of the ECB rates.
  The entry gives the address, the kind of failure, and the error text.
- The system SHALL sort a failed fetch into one of three kinds: certificate,
  network, or other.
- The refusal message SHALL tell the user the kind of failure. For a
  certificate failure, it tells the user to update the app. For a network
  failure, it tells the user to examine the internet connection.
- The system SHALL try a fetch one more time after a network failure. It SHALL
  NOT try again after a certificate failure or an other failure.
- The message for an other failure stays as it is now.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `statement-parsers`: a new requirement sets how the system reports and
  retries a failed fetch of the ECB rates.

## Impact

- Python: `parsers/fx.py` (`parse_ecb_xml`, `build_rate_cache`,
  `RatesUnavailableError`), `parsers/seb.py` and `parsers/ftfcu.py` (the
  `raise` of the refusal). The PayPal parser keeps its fallback to the native
  currency.
- Docs: `web/help/features.md` (section "Amounts in another currency").
- Tests: `tests/test_ftfcu_parser.py` and `tests/test_seb_parser.py`.
- No schema change and no new dependency.
