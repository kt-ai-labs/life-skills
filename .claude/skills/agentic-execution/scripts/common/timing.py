"""UTC capture and explicit provenance, without inferring occurrence times."""

import datetime as dt
import re

from common.markdown import single
from common.storage import RecordError

FULL = "%Y-%m-%d %H:%M:%SZ"
FORMATS = ((r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}Z", FULL),
           (r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}Z", "%Y-%m-%d %H:%MZ"),
           (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
           (r"\d{4}-\d{2}", "%Y-%m"), (r"\d{4}", "%Y"))
KINDS = ("now", "captured", "observed", "historical")


def precision(value):
    if value == "unknown":
        return "unknown"
    for pattern, fmt in FORMATS:
        if re.fullmatch(pattern, value, re.ASCII):
            dt.datetime.strptime(value, fmt)
            return "full" if fmt == FULL else "partial"
    raise RecordError("invalid UTC timestamp")


def validate(values):
    kind = values.get("Time Basis")
    if kind not in KINDS:
        raise RecordError("missing or unsupported Time Basis")
    if precision(values.get("Time", "")) != "full" and (kind != "historical" or not values.get("Timing Note")):
        raise RecordError("partial/unknown time requires historical basis and Timing Note")


def capture(kind, timestamp=None, reason=None):
    if kind not in KINDS:
        raise RecordError("unsupported time kind")
    if kind == "now" and timestamp is not None:
        raise RecordError("now cannot receive a timestamp")
    if kind in ("captured", "historical") and timestamp is None:
        raise RecordError("captured/historical requires a timestamp")
    values = {"Time": single(timestamp) if timestamp is not None else dt.datetime.now(dt.timezone.utc).strftime(FULL), "Time Basis": kind}
    if reason is not None:
        values["Timing Note"] = single(reason)
    validate(values)
    return values
