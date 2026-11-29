"""Fishing's economy against hunting's (fishing stage 7, v0.104.0). One screen of output.

Time doesn't pass while you fish in Bytorsskug or the Brisering: Pulses move only with hunts, travel and
rest. So what fishing can earn *per Pulse* is capped by how fast each water's stock comes back, and what it
can earn *at once* by the stock sitting there. This reads both straight from the data:

- a water's standing stock: every fish it holds when left alone, sold to the fishmonger (70%);
- its regrowth: one of each kind back every 3/6/12/27/81 Pulses by tier, sold the same way.

Light and dark fish both count (a career sees both Duels); holiday fish don't. Run from the project root:
    python tools/balance/fishing_econ.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "balance"))

from game import fishing as F          # noqa: E402

SELL = 0.7                               # the fishmonger's rate


def mean_value(fid: str, n: int = 200) -> float:
    rng = random.Random(fid)
    return sum(F.value(F.make(fid, rng, "x", 0)) for _ in range(n)) / n * SELL


def water_rows(e):
    rows = []
    for where, gm in (("city", e.city), ("brisering", e.brisering)):
        w = F.waters(gm, where)
        for i, key in enumerate(w.keys):
            if key in {r["key"] for r in rows}:
                continue
            kind, size = w.kinds[i], w.sizes[i]
            ctx = {"side": w.sides[i], "key": key}
            standing = per_pulse = 0.0
            tiers = {}
            for fid, f in F.species().items():
                if kind not in f["waters"] or f.get("holiday") or not F.present(fid, dict(ctx, pulse=None)
                                                                              if not f.get("pulses") else ctx):
                    continue
                v = mean_value(fid)
                cap = F.cap(fid, kind, size)
                every = F.data()["stock"]["regrow"][str(f["tier"])]
                standing += cap * v
                per_pulse += v / every
                tiers[f["tier"]] = tiers.get(f["tier"], 0) + 1
            rows.append({"key": key, "kind": kind, "size": size, "standing": standing, "pulse": per_pulse,
                         "tiers": tiers})
    return rows


if __name__ == "__main__":
    import sim
    e = sim.make_engine(1)
    rows = water_rows(e)
    by = {}
    for r in rows:
        g = by.setdefault(r["kind"], {"n": 0, "standing": 0.0, "pulse": 0.0})
        g["n"] += 1
        g["standing"] += r["standing"]
        g["pulse"] += r["pulse"]
    print(f"{'water':12} {'count':>5} {'standing stock':>15} {'regrowth/Pulse':>15}")
    for kind, g in sorted(by.items(), key=lambda kv: -kv[1]["standing"]):
        print(f"{kind:12} {g['n']:5} {g['standing']:15.0f} {g['pulse']:15.1f}")
    tot_s = sum(g["standing"] for g in by.values())
    tot_p = sum(g["pulse"] for g in by.values())
    print(f"{'all':12} {len(rows):5} {tot_s:15.0f} {tot_p:15.1f}")
    city = [r for r in rows if r["key"] == "city"]
    if city:
        print(f"city river alone: {city[0]['standing']:.0f} standing, {city[0]['pulse']:.1f} a Pulse, "
              f"kinds by tier {dict(sorted(city[0]['tiers'].items()))}")
    best = sorted(rows, key=lambda r: -r["standing"])[:3]
    print("richest waters:", ", ".join(f"{r['key']} ({r['kind']}, {r['standing']:.0f})" for r in best))
