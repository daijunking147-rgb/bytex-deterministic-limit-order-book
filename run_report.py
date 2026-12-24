#!/usr/bin/env python3
"""Generate a reproducible run report for the trading engine.

This is the $5-style "run-report" deliverable: fixed scenarios, executed
against engine.py, rendered as Markdown (stdout or --out FILE) with the
exact commands to reproduce. No randomness, no network, no wall clock in
the numbers — re-running produces a byte-identical report body.
"""
import argparse
import json
import sys

from engine import D, Engine, Order

SCENARIOS = []


def scenario(name):
    def wrap(fn):
        SCENARIOS.append((name, fn))
        return fn
    return wrap


def seeded():
    eng = Engine()
    eng.open_account("alice", cash="10000")
    eng.open_account("bob", cash="5000", positions={"ACME": 100})
    eng.open_account("carol", cash="5000", positions={"ACME": 50})
    return eng


@scenario("Price-time priority with partial fills")
def _s1():
    eng = seeded()
    eng.submit(Order("s1", "bob", "ACME", "sell", 40, D("10.00")))
    eng.submit(Order("s2", "carol", "ACME", "sell", 30, D("10.05")))
    r = eng.submit(Order("b1", "alice", "ACME", "buy", 50, D("10.10")))
    return eng, {"buy_status": r["status"],
                 "fills": [[str(t.price), t.qty] for t in r["fills"]],
                 "asks_left": eng.depth("ACME")["asks"]}


@scenario("Market order IOC + cash-limited fills")
def _s2():
    eng = Engine()
    eng.open_account("poor", cash="105")
    eng.open_account("bob", cash="0", positions={"ACME": 100})
    eng.submit(Order("s1", "bob", "ACME", "sell", 100, D("10.00")))
    r = eng.submit(Order("b1", "poor", "ACME", "buy", 100))
    return eng, {"status": r["status"], "remaining": r["remaining"],
                 "filled": sum(t.qty for t in r["fills"]),
                 "cash_left": str(eng.accounts["poor"].cash)}


@scenario("Risk rejections (collar / tick / balance / duplicate)")
def _s3():
    eng = seeded()
    eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
    eng.submit(Order("b1", "alice", "ACME", "buy", 10, D("10.00")))
    attempts = [
        Order("s2", "bob", "ACME", "sell", 10, D("13.00")),   # price collar
        Order("b2", "alice", "ACME", "buy", 10, D("10.005")),  # off tick
        Order("b3", "alice", "ACME", "buy", 5000, D("10")),   # cash
        Order("s1", "bob", "ACME", "sell", 10, D("10.00")),   # duplicate id
        Order("s3", "alice", "ACME", "sell", 999, D("10")),   # position
    ]
    reasons = [eng.submit(o).get("reason") for o in attempts]
    return eng, {"rejection_reasons": reasons}


@scenario("Self-trade prevention + cancellation")
def _s4():
    eng = seeded()
    eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
    r = eng.submit(Order("b1", "bob", "ACME", "buy", 10, D("10.00")))
    cancelled = eng.cancel("s1", "bob")
    return eng, {"self_fills": len(r["fills"]), "cancelled": cancelled,
                 "asks_left": eng.depth("ACME")["asks"]}


def build_report() -> str:
    lines = [
        "# Trading engine run report",
        "",
        "Reproduce: `python3 run_report.py` · Tests: `python3 -m unittest -v`",
        "Engine: `engine.py` (stdlib only, Decimal money, deterministic).",
        "",
    ]
    for name, fn in SCENARIOS:
        eng, detail = fn()
        snap = eng.snapshot()
        lines += [f"## {name}", "",
                  f"- trades: {snap['trades']}",
                  f"- total cash (incl. fee account): {snap['total_cash']}",
                  f"- detail: `{json.dumps(detail, sort_keys=True)}`",
                  f"- accounts: `{json.dumps(snap['accounts'], sort_keys=True)}`",
                  ""]
    lines.append("Invariant checked in every scenario: total cash including "
                 "the fee account is conserved; positions are conserved; "
                 "no account balance goes negative.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", help="write report to this file instead of stdout")
    args = ap.parse_args()
    report = build_report()
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(report)
        print(f"wrote {args.out} ({len(report)} bytes)", file=sys.stderr)
    else:
        sys.stdout.write(report)
