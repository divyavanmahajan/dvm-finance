"""Euro reference rates from the European Central Bank (ECB).

The SEB parser, the First Tech parser and the PayPal parser (for a payment
with no EUR funding row) store each transaction in EUR. They get the EUR
reference rates from the ECB XML feed (no API key required):

    90-day:  https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml
    history: https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml

Each rate is the number of currency units for one euro, so
``EUR = native amount / rate``.

Rate lookup order:
  1. Exact date from the ECB feed
  2. Most recent earlier business day in the cache (the ECB does not publish
     on weekends or holidays)
  3. If all fetches fail, the SEB and the First Tech parsers refuse the file
     (:class:`RatesUnavailableError`). The PayPal parser stores the native
     currency.

Failed fetch:
  - The module sorts each failure into one of three kinds: ``certificate``,
    ``network`` or ``other``. A ``certificate`` failure occurs when the
    system cannot check the certificate of the ECB site. A ``network`` failure
    is a timeout, a refused connection or a failed name lookup. Each other
    failure, for example an HTTP error or a feed that is not valid, is
    ``other``.
  - The module writes the log entry ``ecb_fetch_failed`` for each failed
    attempt. The entry gives the address, the kind, the attempt and the error
    text.
  - After a ``network`` failure, the module tries the fetch one more time. It
    does not try again after a ``certificate`` or an ``other`` failure.
  - The fetch returns a :class:`RateCache`. Its ``failure`` attribute holds the
    kind. :meth:`RatesUnavailableError.for_cache` uses the kind to select the
    message for the user.

The fetch uses the certifi CA bundle. The macOS system bundle, which the
uv-managed Python reads, does not hold each root that the ECB site uses.
"""

import ssl
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

import certifi

from ..logging_config import get_logger

logger = get_logger(__name__)

_ECB_NS = "http://www.ecb.int/vocabulary/2002-08-01/eurofxref"
_ECB_90D_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
_ECB_HIST_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml"

# The pause in seconds before the second attempt after a network failure.
# The tests set it to 0.
_RETRY_PAUSE_SECONDS = 1.0

RATES_UNAVAILABLE_MESSAGE = (
    "The ECB exchange rates are not available. "
    "The import stored no transaction. Try again later."
)


RATES_CERTIFICATE_MESSAGE = (
    "The ECB exchange rates are not available. "
    "The app cannot check the certificate of the ECB site. "
    "The import stored no transaction. Update the app. Then try again later."
)

RATES_NETWORK_MESSAGE = (
    "The ECB exchange rates are not available. "
    "The app cannot connect to the ECB site. "
    "The import stored no transaction. "
    "Examine the internet connection. Then try again later."
)

_FAILURE_MESSAGES = {
    "certificate": RATES_CERTIFICATE_MESSAGE,
    "network": RATES_NETWORK_MESSAGE,
}


class RateCache(dict):
    """A {date: rate} dictionary that also holds the kind of a failed fetch.

    ``failure`` is ``"certificate"``, ``"network"``, ``"other"``, or ``None``
    when each fetch succeeds.
    """

    def __init__(self, *args, failure: str | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.failure = failure


class RatesUnavailableError(ValueError):
    """The parser cannot get an ECB rate for each transaction of the file."""

    def __init__(self, message: str = RATES_UNAVAILABLE_MESSAGE) -> None:
        super().__init__(message)

    @classmethod
    def for_cache(cls, cache: dict) -> "RatesUnavailableError":
        """Return the error with the message for the failure of the cache.

        A plain ``dict`` has no ``failure`` attribute. It gets the
        general message, as an ``other`` failure does.
        """
        failure = getattr(cache, "failure", None)
        return cls(_FAILURE_MESSAGES.get(failure, RATES_UNAVAILABLE_MESSAGE))


def fetch_failure_kind(exc: BaseException) -> str:
    """Return the kind of a failed fetch: ``certificate``, ``network`` or ``other``."""
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "certificate"
    # An HTTPError is a URLError, but the server answered. Thus it is "other".
    if isinstance(exc, urllib.error.HTTPError):
        return "other"
    if isinstance(exc, urllib.error.URLError):
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            return "certificate"
        return "network"
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return "network"
    return "other"


def _fetch_rates(url: str, currency: str) -> dict[date, float]:
    """Fetch and parse one ECB eurofxref XML file. Raise each error."""
    cache: dict[date, float] = {}
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(url, timeout=15, context=context) as resp:
        tree = ET.parse(resp)
    root = tree.getroot()
    for day_cube in root.findall(f".//{{{_ECB_NS}}}Cube[@time]"):
        day_str = day_cube.get("time")
        if not day_str:
            continue
        try:
            d = datetime.strptime(day_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        for ccy_cube in day_cube.findall(f"{{{_ECB_NS}}}Cube"):
            if ccy_cube.get("currency") == currency:
                try:
                    cache[d] = float(ccy_cube.get("rate", "0"))
                except (TypeError, ValueError):
                    pass
                break
    return cache


def parse_ecb_xml(url: str, currency: str) -> RateCache:
    """Fetch and parse an ECB eurofxref XML file, returning {date: EUR/<currency> rate}.

    If the fetch fails, the function writes a log entry and returns an empty
    :class:`RateCache` with ``failure`` set. After a ``network`` failure, it
    tries the fetch one more time.
    """
    for attempt in (1, 2):
        try:
            return RateCache(_fetch_rates(url, currency))
        except Exception as exc:
            kind = fetch_failure_kind(exc)
            logger.warning(
                "ecb_fetch_failed", url=url, kind=kind, attempt=attempt, error=repr(exc)
            )
            if kind != "network" or attempt == 2:
                return RateCache(failure=kind)
            time.sleep(_RETRY_PAUSE_SECONDS)
    return RateCache(failure="other")  # pragma: no cover - the loop always returns


def build_rate_cache(dates: list[date], currency: str) -> RateCache:
    """Return a {date: EUR→<currency> rate} cache covering the given dates.

    Fetches the 90-day ECB XML first. If the oldest date in the file predates
    the 90-day window, also fetches the full history XML. The ``failure`` of
    the result is the failure of the 90-day fetch or of the history fetch.
    """
    first = parse_ecb_xml(_ECB_90D_URL, currency)
    cache = RateCache(first, failure=getattr(first, "failure", None))

    if dates and cache:
        oldest_needed = min(dates)
        oldest_cached = min(cache)
        if oldest_needed < oldest_cached:
            hist = parse_ecb_xml(_ECB_HIST_URL, currency)
            cache.update(hist)
            cache.failure = cache.failure or getattr(hist, "failure", None)

    return cache


def best_rate(cache: dict[date, float], target: date) -> float | None:
    """Return the rate for target, or the most recent earlier rate (weekend/holiday fallback)."""
    if target in cache:
        return cache[target]
    earlier = [d for d in cache if d <= target]
    if earlier:
        return cache[max(earlier)]
    # If target is before all cached dates, use the oldest
    if cache:
        return cache[min(cache)]
    return None


def to_eur(amount: Decimal, rate: float) -> float:
    """Convert an exact native amount to EUR, rounded one time to 2 places, half up."""
    return float((amount / Decimal(str(rate))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
