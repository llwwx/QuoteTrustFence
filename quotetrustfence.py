"""Check a declared provenance boundary before constructing an AI prompt."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "QuoteTrustFence"
TAGLINE = "Check a declared provenance boundary before constructing an AI prompt."


def _root_impact(records, order, violations, allowed):
    """Propagate root identities as bit sets, without enumerating every DAG path."""
    roots = sorted(
        k
        for k, (origin, _, _) in records.items()
        if origin == "untrusted" or (origin == "trusted" and k not in allowed)
    )
    masks = {key: 1 << i for i, key in enumerate(roots)}
    for key in order:
        mask = masks.get(key, 0)
        for parent in records[key][1]:
            mask |= masks[parent]
        masks[key] = mask
    targets = sorted(row["id"] for row in violations)
    result = []
    for index, key in enumerate(roots):
        bit = 1 << index
        affected = [name for name in targets if masks[name] & bit]
        result.append(
            {
                "root": key,
                "reason": "untrusted" if records[key][0] == "untrusted" else "unapproved",
                "instruction_ids": affected,
            }
        )
    return result


def analyze(data, base_dir):
    impact = data.get("root_impact", False)
    if not isinstance(impact, bool):
        raise ValueError("root_impact must be a boolean")
    allowed = data["trusted_roots"]
    if (
        not isinstance(allowed, list)
        or any(not isinstance(x, str) or not x for x in allowed)
        or len(set(allowed)) != len(allowed)
    ):
        raise ValueError("invalid trusted roots")
    m = {}
    for r in rows(data, "records"):
        k = r["id"]
        origin = r["origin"]
        ps = r["parents"]
        c = r["channel"]
        if (
            not isinstance(k, str)
            or not k
            or k in m
            or origin not in ("trusted", "untrusted", "derived")
            or c not in ("instruction", "quoted_data")
            or not isinstance(ps, list)
            or any(not isinstance(x, str) for x in ps)
            or len(set(ps)) != len(ps)
            or bool(ps) != (origin == "derived")
        ):
            raise ValueError("invalid record")
        m[k] = (origin, ps, c)
    if (
        not m
        or len(m) > 2000
        or any(p not in m for _, ps, _ in m.values() for p in ps)
        or any(k not in m or m[k][0] != "trusted" for k in allowed)
    ):
        raise ValueError("invalid graph or root approval")
    from collections import deque

    children = {k: [] for k in m}
    degree = {k: len(v[1]) for k, v in m.items()}
    for k, (_, ps, _) in m.items():
        for p in ps:
            children[p].append(k)
    q = deque(sorted(k for k, d in degree.items() if d == 0))
    witness = {}
    errors = []
    while q:
        k = q.popleft()
        origin, ps, c = m[k]
        bad_parent = next((p for p in sorted(ps) if witness[p]), None)
        chain = (
            [k]
            if origin == "untrusted" or (origin == "trusted" and k not in allowed)
            else witness[bad_parent] + [k]
            if bad_parent
            else []
        )
        witness[k] = chain
        if chain and c == "instruction":
            errors.append({"id": k, "untrusted_path": chain})
        for child in sorted(children[k]):
            degree[child] -= 1
            if degree[child] == 0:
                q.append(child)
    if len(witness) != len(m):
        raise ValueError("cycle")
    result = report(
        not errors,
        {
            "records": len(m),
            "tainted": sum(bool(v) for v in witness.values()),
            "instruction_violations": len(errors),
        },
        {"violations": errors, "tainted_ids": sorted(k for k, v in witness.items() if v)},
    )
    if impact:
        roots = _root_impact(m, witness, errors, set(allowed))
        result["details"]["root_impact"] = roots
        result["summary"]["exposed_roots"] = sum(bool(row["instruction_ids"]) for row in roots)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
