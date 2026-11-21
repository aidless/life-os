from __future__ import annotations

import copy
import json
import os
import re
import secrets
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker

DOMAINS = (
    "physical_health",
    "mental_emotion",
    "time_attention",
    "finance",
    "work_career",
    "learning_skill",
    "creation_output",
    "relationships",
    "environment_order",
    "risk_safety",
)

EVENT_TYPES = (
    "decision_created",
    "baseline_recorded",
    "recommendation_made",
    "human_decision",
    "outcome_recorded",
    "decision_abandoned",
)

DECISION_ID_RE = re.compile(r"^D-\d{8}-[0-9a-f]{6}$")
OPTION_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CANONICAL_KEYS = {
    "id",
    "domain",
    "question",
    "options",
    "success_criterion",
    "created_at",
    "deadline",
    "reversible",
    "risk_level",
    "status",
    "baseline_option_id",
    "baseline_at",
    "recommendation",
    "human",
    "outcome",
    "abandon_reason",
}

OPTION_KEYS = {"id", "label", "expected_cost_hours", "notes"}
SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "decision.schema.json"


class LifeOSError(Exception):
    pass


class ValidationError(LifeOSError):
    def __init__(self, errors: Iterable[str]):
        self.errors = tuple(errors)
        super().__init__("; ".join(self.errors))


class StateError(LifeOSError):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def _active_schema_path() -> Path:
    override = os.environ.get("LIFEOS_SCHEMA_PATH")
    return Path(override).expanduser() if override else SCHEMA_PATH


@lru_cache(maxsize=8)
def _load_schema(path_text: str) -> dict[str, Any]:
    path = Path(path_text)
    try:
        with path.open("r", encoding="utf-8") as handle:
            schema = json.load(handle)
    except OSError as exc:
        raise LifeOSError(f"cannot read schema {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise LifeOSError(f"cannot parse schema {path}: {exc}") from exc
    if not isinstance(schema, dict):
        raise LifeOSError(f"schema {path} is not an object")
    return schema


@lru_cache(maxsize=8)
def _validator(path_text: str) -> Draft202012Validator:
    return Draft202012Validator(
        _load_schema(path_text),
        format_checker=FormatChecker(),
    )


def format_ts(value: Any = None) -> str:
    if value is None:
        dt = datetime.now(timezone.utc)
    elif isinstance(value, str):
        if not TS_RE.fullmatch(value):
            raise ValueError("timestamp must match YYYY-MM-DDTHH:MM:SSZ")
        return value
    elif isinstance(value, datetime):
        dt = value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        dt = datetime.fromtimestamp(value, tz=timezone.utc)
    else:
        raise TypeError("unsupported timestamp value")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _error_path(error: Any) -> str:
    parts = [str(part) for part in error.absolute_path]
    return ".".join(parts) if parts else "<root>"


def validate_decision_input(data: Any) -> None:
    errors = [
        f"{_error_path(error)}: {error.message}"
        for error in _validator(str(_active_schema_path())).iter_errors(data)
    ]
    if isinstance(data, dict) and isinstance(data.get("options"), list):
        seen: set[str] = set()
        duplicates: list[str] = []
        for option in data["options"]:
            if isinstance(option, dict) and isinstance(option.get("id"), str):
                option_id = option["id"]
                if option_id in seen and option_id not in duplicates:
                    duplicates.append(option_id)
                seen.add(option_id)
        for option_id in duplicates:
            errors.append(f"options: duplicate option id {option_id!r}")
    if errors:
        raise ValidationError(sorted(set(errors)))


def build_decision(
    data: Any,
    now: Any = None,
    decision_id: str | None = None,
) -> dict[str, Any]:
    validate_decision_input(data)
    created_at = format_ts(now)
    if decision_id is None:
        decision_id = f"D-{created_at[:10].replace('-', '')}-{secrets.token_hex(3)}"
    if not isinstance(decision_id, str) or not DECISION_ID_RE.fullmatch(decision_id):
        raise StateError("invalid_decision_id", "decision id must match D-YYYYMMDD-xxxxxx")
    options = [
        {
            "id": option["id"],
            "label": option["label"],
            "expected_cost_hours": option["expected_cost_hours"],
            "notes": option.get("notes", ""),
        }
        for option in data["options"]
    ]
    return {
        "id": decision_id,
        "domain": data["domain"],
        "question": data["question"],
        "options": options,
        "success_criterion": data["success_criterion"],
        "created_at": created_at,
        "deadline": data["deadline"],
        "reversible": data["reversible"],
        "risk_level": data["risk_level"],
        "status": "created",
        "baseline_option_id": None,
        "baseline_at": None,
        "recommendation": None,
        "human": None,
        "outcome": None,
        "abandon_reason": None,
    }


def _require_nonempty_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise StateError("invalid_event_payload", f"{field} must be a non-empty string")
    return value


def _require_optional_str(value: Any, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise StateError("invalid_event_payload", f"{field} must be a string")
    return value


def _require_number(value: Any, field: str, minimum: float = 0.0, maximum: float = 1.0) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise StateError("invalid_event_payload", f"{field} must be a number")
    number = float(value)
    if not minimum <= number <= maximum:
        raise StateError(
            "invalid_event_payload",
            f"{field} must be between {minimum} and {maximum}",
        )
    return number


def _validate_timestamp(value: Any) -> str:
    try:
        return format_ts(value)
    except (TypeError, ValueError) as exc:
        raise StateError("invalid_event_payload", str(exc)) from exc


def _validate_date(value: Any) -> None:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        raise StateError("invalid_event_payload", "deadline must match YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise StateError("invalid_event_payload", "deadline is not a valid date") from exc


def _validate_canonical_decision(decision: Any) -> None:
    if not isinstance(decision, dict):
        raise StateError("invalid_event_payload", "decision must be an object")
    if set(decision) != CANONICAL_KEYS:
        raise StateError("invalid_event_payload", "decision has invalid keys")
    _require_nonempty_str(decision["id"], "decision.id")
    if not DECISION_ID_RE.fullmatch(decision["id"]):
        raise StateError("invalid_event_payload", "decision.id has invalid format")
    if decision["domain"] not in DOMAINS:
        raise StateError("invalid_event_payload", "decision.domain is invalid")
    _require_nonempty_str(decision["question"], "decision.question")
    _require_nonempty_str(decision["success_criterion"], "decision.success_criterion")
    _validate_timestamp(decision["created_at"])
    _validate_date(decision["deadline"])
    if not isinstance(decision["reversible"], bool):
        raise StateError("invalid_event_payload", "decision.reversible must be boolean")
    if decision["risk_level"] not in {"low", "medium", "high"}:
        raise StateError("invalid_event_payload", "decision.risk_level is invalid")
    if decision["status"] != "created":
        raise StateError("invalid_event_payload", "decision.status must be created")
    for field in (
        "baseline_option_id",
        "baseline_at",
        "recommendation",
        "human",
        "outcome",
        "abandon_reason",
    ):
        if decision[field] is not None:
            raise StateError("invalid_event_payload", f"decision.{field} must be null")
    options = decision["options"]
    if not isinstance(options, list) or not 2 <= len(options) <= 8:
        raise StateError("invalid_event_payload", "decision.options must contain 2 to 8 items")
    seen: set[str] = set()
    for option in options:
        if not isinstance(option, dict) or set(option) != OPTION_KEYS:
            raise StateError("invalid_event_payload", "decision option has invalid keys")
        option_id = _require_nonempty_str(option["id"], "option.id")
        if not OPTION_ID_RE.fullmatch(option_id):
            raise StateError("invalid_event_payload", "option.id has invalid format")
        if option_id in seen:
            raise StateError("invalid_event_payload", "decision option ids must be unique")
        seen.add(option_id)
        _require_nonempty_str(option["label"], "option.label")
        _require_number(
            option["expected_cost_hours"],
            "option.expected_cost_hours",
            minimum=0.0,
            maximum=float("inf"),
        )
        _require_optional_str(option["notes"], "option.notes")


def _normalize_state(decision: dict[str, Any]) -> dict[str, Any]:
    normalized = copy.deepcopy(decision)
    normalized["recommendations"] = []
    normalized["baseline_note"] = None
    normalized["abandoned_at"] = None
    return normalized


def _payload_keys(
    payload: Any,
    required: Iterable[str],
    optional: Iterable[str] = (),
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise StateError("invalid_event_payload", "payload must be an object")
    required_set = set(required)
    allowed = required_set | set(optional)
    if not required_set <= set(payload) or not set(payload) <= allowed:
        raise StateError("invalid_event_payload", "payload has invalid keys")
    return payload


def _decision_id(payload: dict[str, Any]) -> str:
    decision_id = payload.get("decision_id")
    if not isinstance(decision_id, str) or not decision_id:
        raise StateError("invalid_event_payload", "decision_id must be a non-empty string")
    return decision_id


def _option_by_id(decision: dict[str, Any], option_id: Any) -> dict[str, Any]:
    if not isinstance(option_id, str) or not option_id:
        raise StateError("invalid_event_payload", "option_id must be a non-empty string")
    for option in decision["options"]:
        if option["id"] == option_id:
            return option
    raise StateError("unknown_option", f"unknown option {option_id!r}")


def _apply_event(
    decision: dict[str, Any],
    event_type: str,
    payload: dict[str, Any],
    ts: Any = None,
) -> dict[str, Any]:
    if event_type not in EVENT_TYPES or event_type == "decision_created":
        raise StateError("invalid_state", f"event {event_type!r} cannot be applied to a decision")
    state = copy.deepcopy(decision)
    event_ts = _validate_timestamp(ts)
    status = state["status"]

    if event_type == "baseline_recorded":
        _payload_keys(payload, {"decision_id", "option_id"}, {"note"})
        _decision_id(payload)
        if status != "created":
            raise StateError("invalid_state", "baseline is only allowed from created")
        option = _option_by_id(state, payload["option_id"])
        note = _require_optional_str(payload.get("note"), "note")
        state["baseline_option_id"] = option["id"]
        state["baseline_at"] = event_ts
        state["baseline_note"] = note
        state["status"] = "baseline_recorded"
        return state

    if event_type == "recommendation_made":
        _payload_keys(
            payload,
            {"decision_id", "option_id", "confidence", "rationale", "source"},
            {"success_probability"},
        )
        _decision_id(payload)
        if status == "created":
            raise StateError("baseline_required", "a baseline is required before recommending")
        if status not in {"baseline_recorded", "recommended"}:
            raise StateError("invalid_state", "recommendation is not allowed in the current state")
        option = _option_by_id(state, payload["option_id"])
        confidence = _require_number(payload["confidence"], "confidence")
        success_probability = payload.get("success_probability")
        if success_probability is not None:
            success_probability = _require_number(
                success_probability,
                "success_probability",
            )
        rationale = _require_nonempty_str(payload["rationale"], "rationale")
        source = _require_nonempty_str(payload["source"], "source")
        recommendation = {
            "option_id": option["id"],
            "confidence": confidence,
            "success_probability": success_probability,
            "rationale": rationale,
            "source": source,
            "at": event_ts,
        }
        state["recommendations"].append(recommendation)
        state["recommendation"] = recommendation
        state["status"] = "recommended"
        return state

    if event_type == "human_decision":
        _payload_keys(
            payload,
            {"decision_id", "option_id", "by", "overrode_recommendation"},
            {"reason"},
        )
        _decision_id(payload)
        if status not in {"created", "baseline_recorded", "recommended"}:
            raise StateError("invalid_state", "human decision is not allowed in the current state")
        option = _option_by_id(state, payload["option_id"])
        by = _require_nonempty_str(payload["by"], "by")
        if not isinstance(payload["overrode_recommendation"], bool):
            raise StateError(
                "invalid_event_payload",
                "overrode_recommendation must be boolean",
            )
        last = state["recommendation"]
        expected_override = last is not None and option["id"] != last["option_id"]
        if payload["overrode_recommendation"] != expected_override:
            raise StateError(
                "invalid_override",
                "overrode_recommendation does not match the last recommendation",
            )
        reason = _require_optional_str(payload.get("reason"), "reason")
        if (state["risk_level"] == "high" or not state["reversible"]) and not (
            reason and reason.strip()
        ):
            raise StateError(
                "reason_required",
                "a reason is required for high-risk or irreversible decisions",
            )
        state["human"] = {
            "option_id": option["id"],
            "by": by,
            "reason": reason,
            "overrode_recommendation": expected_override,
            "at": event_ts,
        }
        state["status"] = "decided"
        return state

    if event_type == "outcome_recorded":
        _payload_keys(payload, {"decision_id", "success"}, {"notes"})
        _decision_id(payload)
        if status != "decided":
            raise StateError("invalid_state", "outcome is only allowed from decided")
        if payload["success"] not in {"yes", "no", "partial", "unknown"}:
            raise StateError("invalid_event_payload", "success has an invalid value")
        notes = _require_optional_str(payload.get("notes"), "notes")
        state["outcome"] = {
            "success": payload["success"],
            "notes": notes,
            "at": event_ts,
        }
        state["status"] = "resolved"
        return state

    if event_type == "decision_abandoned":
        _payload_keys(payload, {"decision_id", "reason"})
        _decision_id(payload)
        if status not in {"created", "baseline_recorded", "recommended"}:
            raise StateError("invalid_state", "abandon is not allowed in the current state")
        reason = _require_nonempty_str(payload["reason"], "reason")
        state["abandon_reason"] = reason
        state["abandoned_at"] = event_ts
        state["status"] = "abandoned"
        return state

    raise StateError("unknown_event_type", f"unknown event type {event_type!r}")


def project(records: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    states: dict[str, dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict):
            raise StateError("invalid_event_payload", "ledger record must be an object")
        event_type = record.get("type")
        payload = record.get("payload")
        if not isinstance(event_type, str) or not isinstance(payload, dict):
            raise StateError("invalid_event_payload", "ledger record is malformed")
        if event_type == "decision_created":
            _payload_keys(payload, {"decision"})
            decision = copy.deepcopy(payload["decision"])
            _validate_canonical_decision(decision)
            if decision["id"] in states:
                raise StateError(
                    "decision_id_exists",
                    f"duplicate decision id {decision['id']!r}",
                )
            states[decision["id"]] = _normalize_state(decision)
            continue
        if event_type not in EVENT_TYPES:
            raise StateError("unknown_event_type", f"unknown event type {event_type!r}")
        decision_id = _decision_id(payload)
        if decision_id not in states:
            raise StateError("unknown_decision", f"unknown decision {decision_id!r}")
        try:
            states[decision_id] = _apply_event(
                states[decision_id],
                event_type,
                payload,
                record.get("ts"),
            )
        except StateError as exc:
            if exc.code == "unknown_decision":
                raise
            raise type(exc)(exc.code, f"{decision_id}: {exc.message}") from exc
    return states


def validate_transition(
    decision: dict[str, Any],
    event_type: str,
    payload: dict[str, Any],
    ts: Any = None,
) -> dict[str, Any]:
    return _apply_event(decision, event_type, payload, ts)
