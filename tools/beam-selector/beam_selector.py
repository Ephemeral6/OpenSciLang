"""Exact comparison of two idealized SI tip-deflection models."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import sys

CASE = "cantilever_tip_point_load"
FIELDS = ("L", "P", "E", "I", "kappa", "G", "A", "tol")
FLAGS = frozenset(("linear_elastic", "small_deflection", "prismatic",
                   "homogeneous", "static", "ideal_clamp"))
SCOPE = "Relative difference to the stated Timoshenko model; not a physical error bound."


def _reject(status, reason):
    return {"status": status, "model": None, "reason": reason}


def select_model(payload):
    """Return JSON-compatible results. Python callers must not supply floats."""
    if not isinstance(payload, dict):
        return _reject("invalid", "Expected a JSON object.")
    required = set(FIELDS) | {"units", "case"}
    missing = sorted(required - payload.keys())
    if missing:
        return _reject("invalid", "Missing fields: " + ", ".join(missing))
    if set(payload) - required - {"assumptions"}:
        return _reject("unsupported", "Unrecognized input fields.")
    if payload["units"] != "SI":
        return _reject("unsupported", "Inputs must be expressed in SI units.")
    if payload["case"] != CASE:
        return _reject("unsupported", f"Only case {CASE} is supported.")
    assumptions = payload.get("assumptions", {})
    if not isinstance(assumptions, dict):
        return _reject("invalid", "assumptions must be an object.")
    if set(assumptions) - FLAGS:
        return _reject("unsupported", "Unrecognized assumption flags.")
    for flag, value in assumptions.items():
        if value is not True:
            return _reject("unsupported", f"Required assumption not met: {flag}.")
    parsed = {}
    for key in FIELDS:
        val = payload[key]
        try:
            if type(val) not in (int, Decimal, Fraction, str):
                raise ValueError
            parsed[key] = Fraction(val)
        except (ValueError, OverflowError, ZeroDivisionError):
            return _reject("invalid", f"{key} must be a finite exact number.")
        if key != "tol" and parsed[key] <= 0:
            return _reject("invalid", f"{key} must be strictly positive.")
    L, P, E, I, kappa, G, A, tol = (parsed[key] for key in FIELDS)
    if not 0 <= tol < 1:
        return _reject("invalid", "tol must satisfy 0 <= tol < 1.")
    eb = P * L**3 / (3 * E * I)
    shear = P * L / (kappa * G * A)
    reference = eb + shear
    r = 3 * E * I / (kappa * G * A * L**2)
    error = r / (1 + r)
    use_eb = error <= tol
    return {
        "status": "selected",
        "model": "euler_bernoulli" if use_eb else "timoshenko",
        "delta_eb_m": str(eb),
        "delta_t_m": str(reference),
        "relative_error": str(error),
        "tolerance": str(tol),
        "reason": "EB is within tolerance." if use_eb else "EB exceeds tolerance.",
        "scope": SCOPE,
    }


def _object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate field: {key}")
        obj[key] = value
    return obj


def _constant(value):
    raise ValueError(f"Non-finite JSON value: {value}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="-", help="JSON file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        payload = json.loads(raw, parse_float=Decimal, parse_constant=_constant,
                             object_pairs_hook=_object)
        result = select_model(payload)
    except (OSError, ValueError, RecursionError) as exc:
        result = _reject("invalid", str(exc))
    print(json.dumps(result, indent=2))
    return {"selected": 0, "unsupported": 1, "invalid": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
