# Proposal

## Why

On 2026-12-07, the import of an SEB file failed with the message "The ECB
exchange rates are not available". The ECB feed was available. The ECB site
now uses a certificate chain with the root "Sectigo Public Server
Authentication Root E46". The Python that `uvx` installs reads the macOS system
bundle `/private/etc/ssl/cert.pem`. That bundle does not hold this root, so
each fetch of the rates failed with `CERTIFICATE_VERIFY_FAILED`. The parser
hides the fetch error, so the user saw only the message about the rates.

## What Changes

- The fetch of the ECB rates SHALL use the certifi CA bundle. It does not use
  the CA bundle of the operating system.
- `certifi` becomes a direct dependency of the package.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `statement-parsers`: a new requirement makes the fetch of the ECB rates use
  the certifi CA bundle.

## Impact

- Python: `parsers/fx.py` (`parse_ecb_xml`).
- Packaging: `pyproject.toml` adds `certifi`.
- Tests: `tests/test_ftfcu_parser.py` checks that the fetch uses the certifi
  bundle.
