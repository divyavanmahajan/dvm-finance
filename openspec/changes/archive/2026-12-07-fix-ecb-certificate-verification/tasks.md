# Tasks

## 1. Fetch the rates with the certifi bundle

- [x] 1.1 In `parsers/fx.py` `parse_ecb_xml`, give `urlopen` an SSL context that reads `certifi.where()`. Verify that the fetch succeeds with the Python of `uvx dvm-finance`.
- [x] 1.2 Add `certifi` to the dependencies in `pyproject.toml`. Verify that `pip install -e ".[dev]"` succeeds.
- [x] 1.3 Add a test that checks that `parse_ecb_xml` gives an SSL context with CA certificates to `urlopen`. Verify that `pytest` and `ruff check .` pass.
