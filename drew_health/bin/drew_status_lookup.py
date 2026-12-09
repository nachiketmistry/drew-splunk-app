#!/usr/bin/env python3
"""
External lookup: drew_status

At search time, enrich KPI rows with per-metric thresholds and a row status from
Drew's API. Ships disabled and always fails open: on any error the script returns
empty status (and empty thresholds) for every input row and exits 0 so panels
never break because of this lookup.

Configured via drew_status.conf (default/ + local/). Token is read from Splunk
storage/passwords when enabled — never from this repo.
"""

from __future__ import print_function

import csv
import json
import os
import sys

try:
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError
except ImportError:  # pragma: no cover - py2 fallback for ancient Splunk
    from urllib2 import Request, urlopen, URLError, HTTPError  # type: ignore

APP_NAME = "drew_health"
CONF_BASENAME = "drew_status"
DEFAULT_TIMEOUT = 3.0
OUTPUT_FIELDS = ("status", "warn", "crit")


def _splunk_home():
    return os.environ.get("SPLUNK_HOME") or os.environ.get("SPLUNK_ETC_HOME") or ""


def _conf_paths():
    """Yield default then local conf paths so local wins when merged by hand."""
    home = _splunk_home()
    roots = []
    if home:
        roots.append(os.path.join(home, "etc", "apps", APP_NAME))
    # Repo / unit-test layout: <app>/bin/<this file>
    app_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    if app_root not in roots:
        roots.append(app_root)
    for root in roots:
        yield os.path.join(root, "default", CONF_BASENAME + ".conf")
        yield os.path.join(root, "local", CONF_BASENAME + ".conf")


def _parse_conf(path):
    """Minimal conf parser for a single [drew_status] stanza."""
    data = {}
    if not path or not os.path.isfile(path):
        return data
    stanza = None
    try:
        with open(path, "r") as fh:
            for raw in fh:
                line = raw.split("#", 1)[0].strip()
                if not line:
                    continue
                if line.startswith("[") and line.endswith("]"):
                    stanza = line[1:-1].strip()
                    continue
                if stanza != "drew_status" or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                data[key.strip()] = val.strip()
    except OSError:
        return {}
    return data


def load_config():
    """Merge drew_status.conf from default then local. Failures → disabled config."""
    cfg = {
        "enabled": False,
        "endpoint": "",
        "timeout": DEFAULT_TIMEOUT,
        "credential_realm": "drew_status",
        "credential_username": "api_token",
    }
    try:
        merged = {}
        for path in _conf_paths():
            parsed = _parse_conf(path)
            if parsed:
                merged.update(parsed)
        enabled_raw = str(merged.get("enabled", "false")).strip().lower()
        cfg["enabled"] = enabled_raw in ("1", "true", "yes", "on")
        cfg["endpoint"] = (merged.get("endpoint") or "").strip()
        try:
            cfg["timeout"] = float(merged.get("timeout", DEFAULT_TIMEOUT))
        except (TypeError, ValueError):
            cfg["timeout"] = DEFAULT_TIMEOUT
        if merged.get("credential_realm"):
            cfg["credential_realm"] = merged["credential_realm"].strip()
        if merged.get("credential_username"):
            cfg["credential_username"] = merged["credential_username"].strip()
    except Exception:
        cfg["enabled"] = False
    return cfg


def get_session_key():
    """Best-effort session key for storage/passwords; absent in most lookup contexts."""
    return (
        os.environ.get("SPLUNK_SESSION_KEY")
        or os.environ.get("sessionKey")
        or os.environ.get("__SPLUNK_SESSION_KEY")
        or ""
    )


def read_api_token(cfg, session_key=None):
    """
    Read API token from Splunk storage/passwords.
    Returns None when unavailable — caller must fail open.
    """
    if session_key is None:
        session_key = get_session_key()
    if not session_key:
        return None
    try:
        import splunk.entity as entity  # type: ignore

        entities = entity.getEntities(
            ["admin", "passwords"],
            namespace=APP_NAME,
            owner="nobody",
            sessionKey=session_key,
            count=-1,
        )
        realm = cfg.get("credential_realm") or "drew_status"
        username = cfg.get("credential_username") or "api_token"
        for _name, settings in entities.items():
            if settings.get("realm") == realm and settings.get("username") == username:
                return settings.get("clear_password") or None
    except Exception:
        return None
    return None


def fetch_status_map(endpoint, token, metrics, timeout):
    """
    Call Drew's status API. Expected JSON:
      {"metrics": {"skip_ratio_high_priority": {"status": "green", "warn": "0.05", "crit": "0.10"}, ...}}
    or a list of {metric, status, warn, crit}.
    Raises on transport/HTTP/JSON errors (caller fails open).
    """
    body = json.dumps({"metrics": list(metrics)}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    # data= implies POST
    req = Request(endpoint, data=body, headers=headers)
    resp = urlopen(req, timeout=timeout)
    raw = resp.read()
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    payload = json.loads(raw)
    return _normalize_payload(payload)


def _normalize_payload(payload):
    out = {}
    if isinstance(payload, dict) and isinstance(payload.get("metrics"), dict):
        for metric, info in payload["metrics"].items():
            if not isinstance(info, dict):
                continue
            out[str(metric)] = {
                "status": "" if info.get("status") is None else str(info.get("status")),
                "warn": "" if info.get("warn") is None else str(info.get("warn")),
                "crit": "" if info.get("crit") is None else str(info.get("crit")),
            }
        return out
    if isinstance(payload, dict) and isinstance(payload.get("metrics"), list):
        payload = payload["metrics"]
    if isinstance(payload, list):
        for row in payload:
            if not isinstance(row, dict) or "metric" not in row:
                continue
            metric = str(row["metric"])
            out[metric] = {
                "status": "" if row.get("status") is None else str(row.get("status")),
                "warn": "" if row.get("warn") is None else str(row.get("warn")),
                "crit": "" if row.get("crit") is None else str(row.get("crit")),
            }
        return out
    raise ValueError("unexpected JSON shape from Drew status API")


def empty_enrichment():
    return {field: "" for field in OUTPUT_FIELDS}


def enrich_rows(rows, status_map):
    """Apply status_map to rows; missing metrics get empty status/thresholds."""
    enriched = []
    for row in rows:
        out = dict(row)
        metric = (row.get("metric") or "").strip()
        info = (status_map or {}).get(metric) or empty_enrichment()
        for field in OUTPUT_FIELDS:
            out[field] = info.get(field, "")
        enriched.append(out)
    return enriched


def lookup(rows, cfg=None, fetch_fn=None, token_fn=None):
    """
    Pure-ish entry used by main and unit tests.
    Always returns a list of row dicts; never raises to the caller.
    """
    if cfg is None:
        cfg = load_config()
    if not rows:
        return []

    try:
        if not cfg.get("enabled"):
            return enrich_rows(rows, {})
        endpoint = (cfg.get("endpoint") or "").strip()
        if not endpoint:
            return enrich_rows(rows, {})

        token_fn = token_fn or (lambda c: read_api_token(c))
        fetch_fn = fetch_fn or (
            lambda ep, tok, metrics, timeout: fetch_status_map(ep, tok, metrics, timeout)
        )

        token = token_fn(cfg)
        metrics = []
        for row in rows:
            m = (row.get("metric") or "").strip()
            if m and m not in metrics:
                metrics.append(m)
        status_map = fetch_fn(endpoint, token, metrics, cfg.get("timeout", DEFAULT_TIMEOUT))
        if not isinstance(status_map, dict):
            return enrich_rows(rows, {})
        return enrich_rows(rows, status_map)
    except Exception:
        return enrich_rows(rows, {})


def _output_fieldnames(input_fieldnames):
    names = list(input_fieldnames or [])
    for field in OUTPUT_FIELDS:
        if field not in names:
            names.append(field)
    return names


def run_lookup(stdin=None, stdout=None, cfg=None, fetch_fn=None, token_fn=None):
    """
    CSV external-lookup protocol: read stdin, write stdout, always exit path is clean.
    Returns 0 always (fail open).
    """
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    try:
        reader = csv.DictReader(stdin)
        fieldnames = _output_fieldnames(reader.fieldnames)
        rows = list(reader)
        enriched = lookup(rows, cfg=cfg, fetch_fn=fetch_fn, token_fn=token_fn)
        writer = csv.DictWriter(stdout, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in enriched:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    except Exception:
        # Last-resort fail open: empty CSV with status columns if possible
        try:
            writer = csv.DictWriter(
                stdout,
                fieldnames=["metric"] + list(OUTPUT_FIELDS),
                extrasaction="ignore",
            )
            writer.writeheader()
        except Exception:
            pass
    return 0


def main(argv=None):
    # argv reserved for transforms external_cmd field list; CSV on stdin is authoritative.
    return run_lookup()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
