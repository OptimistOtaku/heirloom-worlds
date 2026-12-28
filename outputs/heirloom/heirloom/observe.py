"""One explicitly requested route evaluation export to Future AGI Cloud via OTLP/HTTP."""

import json
import os
import re
import secrets
import time
from http.client import HTTPException, HTTPSConnection
from pathlib import Path


def _local_config():
    # Parse only four literal assignments. No expansion, command execution or arbitrary paths.
    file = Path(__file__).resolve().parents[1] / ".env"
    try:
        lines = file.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return {}
    result = {}
    for line in lines:
        key, _, raw = line.partition("=")
        name = key.strip()
        if name in ("HEIRLOOM_FUTURE_AGI","FI_API_KEY","FI_SECRET_KEY","FI_PROJECT_NAME"):
            value = raw.strip()
            if len(value)>=2 and value[0] in ("'", '"') and value[0]==value[-1]:
                value = value[1:-1]
            result[name] = value
    return result


def _settings():
    local = _local_config()
    if os.getenv("HEIRLOOM_FUTURE_AGI",local.get("HEIRLOOM_FUTURE_AGI")) != "1":
        return None
    keys = ("FI_API_KEY", "FI_SECRET_KEY", "FI_PROJECT_NAME")
    values = tuple(os.getenv(key, local.get(key,"")).strip() for key in keys)
    if not all(re.fullmatch(r"[!-~]{1,512}", value) for value in values):
        return None
    return values


def status() -> dict:
    configured = _settings() is not None
    return {
        "configured": configured,
        "message": (
            "Ready to share one route evaluation with Future AGI."
            if configured else "Local only. See FUTURE_AGI.md to enable sharing."
        ),
    }


def _attribute(key, value):
    if type(value) is int and 0 <= value <= 2**63 - 1:
        encoded = {"intValue": str(value)}
    elif type(value) is str:
        encoded = {"stringValue": value}
    else:
        raise ValueError("Invalid attribute")
    return {"key": key, "value": encoded}


def _counts(row):
    decisions, matches = row["decisions"], row["matches"]
    if type(decisions) is not int or type(matches) is not int or not 0 <= matches <= decisions:
        raise ValueError("Invalid route counts")
    return [_attribute("heirloom.decisions", decisions), _attribute("heirloom.matches", matches)]


def _payload(trace, project):
    branch = trace["branch"]
    if branch not in ("baseline", "inherited", "adaptive_search"):
        raise ValueError("Invalid branch")
    metrics = trace["metrics"]
    attributes = [_attribute("fi.span.kind", "chain"), _attribute("heirloom.branch", branch)]
    attributes.extend(_counts(metrics))
    if branch == "adaptive_search":
        if trace["events"]:
            raise ValueError("Only aggregate metrics may be shared")
        for key in ("base","expanded","missing","recovered","rescued","asked","asked_errors",
                    "auto_matches","gains","losses"):
            if type(metrics[key]) is not int or not 0<=metrics[key]<=metrics["decisions"]:
                raise ValueError("Invalid aggregate")
            attributes.append(_attribute("heirloom."+key,metrics[key]))
    elif "trees" in metrics:
        for key in ("trees","candidates"):
            if type(metrics[key]) is not int:
                raise ValueError("Invalid model size")
            attributes.append(_attribute("heirloom." + key, metrics[key]))
    else:
        penalty = metrics["zone_penalty_seconds"]
        if type(penalty) is not int:
            raise ValueError("Invalid zone penalty")
        attributes.append(_attribute("heirloom.zone_penalty_seconds", penalty))

    start = time.time_ns()
    events = []
    if not isinstance(trace["events"], list):
        raise ValueError("Invalid route list")
    for event in trace["events"]:
        if event["kind"] not in ("route","route_batch"):
            raise ValueError("Invalid event kind")
        events.append({
            "timeUnixNano": str(time.time_ns()),
            "name": "evaluation." + event["kind"],
            "attributes": _counts(event),
        })

    span = {
        "traceId": secrets.token_hex(16),
        "spanId": secrets.token_hex(8),
        "name": "heirloom.route_evaluation",
        "kind": 1,
        "startTimeUnixNano": str(start),
        "endTimeUnixNano": str(time.time_ns()),
        "attributes": attributes,
        "events": events,
    }
    resource = {"attributes": [
        _attribute("service.name", "heirloom-worlds"),
        _attribute("project_name", project),
        _attribute("project_type", "observe"),
    ]}
    scope = {"scope": {"name": "heirloom"}, "spans": [span]}
    return json.dumps({"resourceSpans": [{"resource": resource, "scopeSpans": [scope]}]}).encode()


def publish(trace: dict) -> dict:
    settings = _settings()
    if not settings:
        return {"sent": False, "message": "Sharing is disabled or missing Future AGI settings."}
    api_key, secret_key, project = settings
    try:
        body = _payload(trace, project)
    except (TypeError, ValueError, KeyError):
        return {"sent": False, "message": "Route evaluation data failed validation."}

    connection = HTTPSConnection("api.futureagi.com", timeout=5)
    try:
        connection.request("POST", "/tracer/v1/traces", body, {
            "Content-Type": "application/json",
            "X-Api-Key": api_key,
            "X-Secret-Key": secret_key,
        })
        response = connection.getresponse()
        if response.status != 200:
            return {"sent": False, "message": f"Future AGI returned HTTP {response.status}."}
        reply = json.loads(response.read(4097) or b"{}")
        if reply == {} or reply == {"partialSuccess": {}}:
            span = json.loads(body)["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
            return {"sent": True, "trace_id": span["traceId"],
                    "message": "Future AGI accepted the evaluation trace " + span["traceId"] + "."}
    except (OSError, HTTPException, ValueError):
        pass
    finally:
        connection.close()
    return {"sent": False, "message": "Could not confirm delivery. Check Future AGI Observe."}
