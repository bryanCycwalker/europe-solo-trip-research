"""Validate a trip-site variant file: slots on every day, places/operators exist, day.places matches slots.

Usage: python check_trip_variant.py variant_A.json shared.json
"""
import json, sys
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from pathlib import Path

v = json.load(open(sys.argv[1], encoding="utf-8"))
shared = json.load(open(sys.argv[2], encoding="utf-8"))
ops = set(shared["operators"]) | set(v.get("operators", {}))
bad = []
for pid, p in v["places"].items():
    for k in ("label", "orig", "query", "city", "type"):
        if not p.get(k):
            bad.append(f"place {pid} missing {k}")
    if "url" not in p:
        bad.append(f"place {pid} has no url key (use \"\" for none)")
    if p.get("city") not in v["cities"]:
        bad.append(f"place {pid} city {p.get('city')} unknown")
WHEN = {"上午", "中午", "下午", "傍晚", "晚上", "全天"}
for k, d in v["directions"].items():
    for day in d["days"]:
        tag = f"{k} {day['date']}"
        sl = day.get("slots")
        if not sl:
            bad.append(f"{tag}: no slots"); continue
        pids = []
        for s in sl:
            if s.get("when") not in WHEN:
                bad.append(f"{tag}: bad when {s.get('when')}")
            if not s.get("text"):
                bad.append(f"{tag}: slot without text")
            for p in s.get("places", []):
                if p not in v["places"]:
                    bad.append(f"{tag}: unknown place {p}")
                pids.append(p)
            m = s.get("move")
            if m == "day" and not day.get("move"):
                bad.append(f"{tag}: slot move 'day' but day has no move")
            if isinstance(m, dict) and m.get("operator") and m["operator"] not in ops:
                bad.append(f"{tag}: unknown operator {m['operator']}")
        if day.get("move") and not any(s.get("move") == "day" for s in sl):
            bad.append(f"{tag}: day.move not placed in any slot")
        if list(dict.fromkeys(pids)) != list(dict.fromkeys(day.get("places", []))):
            bad.append(f"{tag}: day.places {day.get('places')} != slot places {pids}")
for t in v.get("daytrips", []):
    if t.get("place") not in v["places"]:
        bad.append(f"daytrip place {t.get('place')} unknown")
print("\n".join(bad[:60]) if bad else "OK", f"({len(bad)} problems)" if bad else "")
