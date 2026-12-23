"""Audit time-weighted ordinary shares, sequential dilution tests and denominator reconciliation."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation


def number(value, label):
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{label}: expected a finite number")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{label}: expected a finite number") from None
    if not result.is_finite():
        raise ValueError(f"{label}: expected a finite number")
    return result


def nonnegative(value, label):
    result = number(value, label)
    if result < 0:
        raise ValueError(f"{label}: cannot be negative")
    return result


def iso(value):
    if not isinstance(value, str):
        raise ValueError("date must be YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if str(parsed) != value:
        raise ValueError("date must be YYYY-MM-DD")
    return parsed


def identifier(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: nonempty text required")
    return value.strip()


def analyze(data):
    start,end=iso(data["start"]), iso(data["end"])
    if end < start:
        raise ValueError("invalid period")
    # Inclusive dates; each row documents a contiguous holding interval.
    days = (end - start).days+1
    schedule = data["share_intervals"]
    if not isinstance(schedule,list) or not schedule:
        raise ValueError("share intervals required")
    ordered = sorted(schedule,key=lambda x:iso(x["start"]))
    previous = start.toordinal()-1
    weighted = Decimal(0)
    for item in ordered:
        a,b=iso(item["start"]),iso(item["end"])
        if a.toordinal()!=previous+1 or b<a or b>end:
            raise ValueError("share intervals must cover period without gaps/overlaps")
        stock=nonnegative(item["shares"], "shares")
        weighted += stock * Decimal((b-a).days+1)
        previous=b.toordinal()
    if previous!=end.toordinal():
        raise ValueError("share intervals must cover period")
    basic = weighted / days
    if basic <= 0:
        raise ValueError("weighted shares must be positive")
    earnings = number(data["earnings"],"earnings")
    securities = []
    names = set()
    for item in data.get("instruments",[]):
        name = identifier(item["name"],"instrument")
        if name in names:
            raise ValueError("duplicate instrument")
        names.add(name)
        shares = number(item["incremental_shares"],"incremental_shares")
        adj = nonnegative(item["incremental_earnings"],"incremental_earnings")
        if shares<=0:
            raise ValueError("incremental shares must be positive")
        securities.append((adj/shares,name,shares,adj))
    diluted, diluted_earnings = basic, earnings
    results=[]
    for _, name, shares, adj in sorted(securities):
        current = diluted_earnings/diluted
        proposed = (diluted_earnings+adj)/(diluted+shares)
        included=proposed<current and earnings>0
        if included:
            diluted += shares
            diluted_earnings += adj
        results.append({"name":name,"included":included,"incremental_shares": shares,"incremental_earnings":adj})
    tolerance=nonnegative(data.get("share_tolerance","0.01"),"share_tolerance")
    basic_reported=nonnegative(data["reported_basic_shares"],"reported_basic_shares")
    diluted_reported=nonnegative(data["reported_diluted_shares"],"reported_diluted_shares")
    return {"weighted_basic_shares":basic,"calculated_diluted_shares":diluted,
       "basic_eps":earnings/basic,"diluted_eps":diluted_earnings/diluted,"instruments":results,
       "basic_share_residual":basic_reported-basic,"diluted_share_residual":diluted_reported-diluted,
       "reconciled":abs(basic_reported-basic)<=tolerance and abs(diluted_reported-diluted)<=tolerance}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON input file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            data = json.load(sys.stdin, parse_float=Decimal)
        else:
            with open(args.input, encoding="utf-8") as stream:
                data = json.load(stream, parse_float=Decimal)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        report = analyze(data)
        print(json.dumps(report, default=str, indent=2, sort_keys=True))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
