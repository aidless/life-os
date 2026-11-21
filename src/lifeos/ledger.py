from __future__ import annotations

import fcntl
import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EVENT_TYPES = (
    "decision_created",
    "baseline_recorded",
    "recommendation_made",
    "human_decision",
    "outcome_recorded",
    "decision_abandoned",
)

GENESIS = "0" * 64
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ENVELOPE_KEYS = {"seq", "ts", "type", "payload", "prev_hash", "hash"}


class LedgerError(Exception):
    def __init__(self, code: str, message: str, line: int | None = None):
        self.code = code
        self.message = message
        self.line = line
        super().__init__(f"line {line}: {message}" if line is not None else message)


def canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise LedgerError("ledger_unserializable_payload", str(exc)) from exc


def hash_event(event: dict[str, Any]) -> str:
    material = {
        "seq": event["seq"],
        "ts": event["ts"],
        "type": event["type"],
        "payload": event["payload"],
        "prev_hash": event["prev_hash"],
    }
    return hashlib.sha256(canonical_json(material).encode("utf-8")).hexdigest()


def format_ts(value: Any = None) -> str:
    if value is None:
        dt = datetime.now(timezone.utc)
    elif isinstance(value, str):
        if not TS_RE.fullmatch(value):
            raise LedgerError("ledger_invalid_timestamp", "timestamp must match YYYY-MM-DDTHH:MM:SSZ")
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError as exc:
            raise LedgerError("ledger_invalid_timestamp", "timestamp is not a valid time") from exc
        return value
    elif isinstance(value, datetime):
        dt = value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        dt = datetime.fromtimestamp(value, tz=timezone.utc)
    else:
        raise LedgerError("ledger_invalid_timestamp", "unsupported timestamp value")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_fd(fd: int) -> bytes:
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks)


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LedgerError("ledger_invalid_utf8", str(exc)) from exc


def _parse_event(line: str, seq: int, prev_hash: str) -> dict[str, Any]:
    try:
        event = json.loads(line)
    except json.JSONDecodeError as exc:
        raise LedgerError("ledger_malformed_json", str(exc), seq) from exc
    if not isinstance(event, dict) or set(event) != ENVELOPE_KEYS:
        raise LedgerError("ledger_malformed_record", "event has invalid keys", seq)
    event_seq = event["seq"]
    if not isinstance(event_seq, int) or isinstance(event_seq, bool) or event_seq < 1:
        raise LedgerError("ledger_malformed_record", "seq must be a positive integer", seq)
    if event_seq != seq:
        raise LedgerError(
            "ledger_seq_mismatch",
            f"expected seq {seq}, found {event_seq}",
            seq,
        )
    ts = event["ts"]
    if not isinstance(ts, str) or not TS_RE.fullmatch(ts):
        raise LedgerError("ledger_malformed_record", "ts has invalid format", seq)
    try:
        datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise LedgerError("ledger_malformed_record", "ts is not a valid time", seq) from exc
    event_type = event["type"]
    if not isinstance(event_type, str) or event_type not in EVENT_TYPES:
        raise LedgerError("ledger_unknown_event_type", repr(event_type), seq)
    payload = event["payload"]
    if not isinstance(payload, dict):
        raise LedgerError("ledger_malformed_record", "payload must be an object", seq)
    event_prev = event["prev_hash"]
    if not isinstance(event_prev, str) or not HASH_RE.fullmatch(event_prev):
        raise LedgerError("ledger_malformed_record", "prev_hash has invalid format", seq)
    if not hmac.compare_digest(event_prev, prev_hash):
        raise LedgerError("ledger_prev_mismatch", "prev_hash does not match the chain", seq)
    event_hash = event["hash"]
    if not isinstance(event_hash, str) or not HASH_RE.fullmatch(event_hash):
        raise LedgerError("ledger_malformed_record", "hash has invalid format", seq)
    expected = hash_event(event)
    if not hmac.compare_digest(event_hash, expected):
        raise LedgerError("ledger_hash_mismatch", "hash does not match event contents", seq)
    return event


def _parse_text(text: str) -> list[dict[str, Any]]:
    if text == "":
        return []
    if not text.endswith("\n"):
        raise LedgerError(
            "ledger_missing_newline",
            "ledger does not end with a newline",
            text.count("\n") + 1,
        )
    lines = text.split("\n")[:-1]
    records: list[dict[str, Any]] = []
    prev_hash = GENESIS
    for seq, line in enumerate(lines, 1):
        if not line.strip():
            raise LedgerError("ledger_blank_line", "blank lines are not allowed", seq)
        event = _parse_event(line, seq, prev_hash)
        records.append(event)
        prev_hash = event["hash"]
    return records


def read_events(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    ledger_path = Path(path)
    try:
        fd = os.open(ledger_path, os.O_RDONLY)
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise LedgerError("ledger_io_error", str(exc)) from exc
    try:
        fcntl.flock(fd, fcntl.LOCK_SH)
        data = _read_fd(fd)
        fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError as exc:
        raise LedgerError("ledger_io_error", str(exc)) from exc
    finally:
        os.close(fd)
    return _parse_text(_decode(data))


def verify(path: str | os.PathLike[str]) -> dict[str, Any]:
    records = read_events(path)
    if not records:
        return {"ok": True, "records": 0, "last_hash": None, "last_seq": 0}
    last = records[-1]
    return {
        "ok": True,
        "records": len(records),
        "last_hash": last["hash"],
        "last_seq": last["seq"],
    }


def append_event(
    path: str | os.PathLike[str],
    event_type: str,
    payload: dict[str, Any],
    now: Any = None,
) -> dict[str, Any]:
    if not isinstance(event_type, str) or event_type not in EVENT_TYPES:
        raise LedgerError("ledger_unknown_event_type", repr(event_type))
    if not isinstance(payload, dict):
        raise LedgerError("ledger_invalid_payload", "payload must be an object")
    canonical_json(payload)
    ts = format_ts(now)
    ledger_path = Path(path)
    try:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise LedgerError("ledger_io_error", str(exc)) from exc
    try:
        fd = os.open(ledger_path, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o600)
    except OSError as exc:
        raise LedgerError("ledger_io_error", str(exc)) from exc
    try:
        try:
            os.fchmod(fd, 0o600)
            fcntl.flock(fd, fcntl.LOCK_EX)
            original_size = os.fstat(fd).st_size
            records = _parse_text(_decode(_read_fd(fd)))
            prev_hash = records[-1]["hash"] if records else GENESIS
            event = {
                "seq": len(records) + 1,
                "ts": ts,
                "type": event_type,
                "payload": payload,
                "prev_hash": prev_hash,
            }
            event["hash"] = hash_event(event)
            data = (canonical_json(event) + "\n").encode("utf-8")
            try:
                written = 0
                while written < len(data):
                    count = os.write(fd, data[written:])
                    if count <= 0:
                        raise OSError("write returned no progress")
                    written += count
                os.fsync(fd)
            except OSError as exc:
                try:
                    os.ftruncate(fd, original_size)
                    os.fsync(fd)
                except OSError:
                    pass
                raise LedgerError("ledger_write_failed", str(exc)) from exc
            return event
        finally:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
    finally:
        os.close(fd)
