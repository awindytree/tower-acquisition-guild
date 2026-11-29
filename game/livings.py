"""How a Hunter makes their living, and the middle name that follows it (user, 2026-11-23, v0.95.0;
the framework, v0.108.0: claude/design-livings.md).

The user: a middle name is how a person makes their living. "If more than 50% of the last 1,000 shards
earned comes from fishing, the calling changes to Angler. If it comes from hunts, it does the weapon
calling. Then whatever other callings we add later would be in that pool too."

- Every shard earned (`Player.earn`, `Player.guild_pay`) is noted with how it was made (its source, a
  living's id) in a ledger of the last `WINDOW` shards (`Player.ledger`, oldest first).
- When one living holds **more than half** of the window, and its **gate** (if any) is open, it becomes
  the Hunter's living (`Player.living`). Until then the living stays what it was: a new Hunter is a
  hunter, and no one flips back and forth on a near-even split.
- The livings are `data/livings.json`: the middle name (hunting has none: the weapon used most decides,
  game/names.py), the sheet's word, the affiliation (for surnames later), a **perk** that holds only
  while it's your living, and an optional **gate** (user: income plus gates, for guild trades like the
  Artificer).
"""
from __future__ import annotations

import json
from pathlib import Path

WINDOW = 1000                    # the last this-many shards earned (user)
DATA = Path(__file__).resolve().parent.parent / "data" / "livings.json"
_data: dict | None = None


def data() -> dict:
    global _data
    if _data is None:
        d = json.loads(DATA.read_text(encoding="utf-8"))
        _data = {k: v for k, v in d.items() if not k.startswith("_")}
    return _data


def entry(living: str) -> dict:
    return data().get(living, {})


def word(living: str) -> str:
    return entry(living).get("word", living)


# ---- Gates -----------------------------------------------------------------------------------------
def _holds(player, cond: str) -> bool:
    neg = cond.startswith("!")
    kind, _, rest = cond.lstrip("!").partition(":")
    if kind == "flag":
        scope, _, name = rest.partition(":")
        if scope != "hunter":
            raise ValueError(f"livings.json: a gate can only test the Hunter's own flags ({cond!r})")
        ok = name in player.flags
    elif kind == "skill":
        sid, _, n = rest.partition(":")
        ok = player.skill(sid).rank >= int(n)
    elif kind == "rank":
        ok = player.rank + 1 >= int(rest)
    elif kind == "level":
        ok = player.stats.level >= int(rest)
    else:
        raise ValueError(f"livings.json: unknown gate condition {cond!r}")
    return ok != neg


def gate_open(player, living: str) -> bool:
    return all(_holds(player, c) for c in entry(living).get("gate", []))


def note(player, source: str, amount: int) -> None:
    """Shards earned this way: into the ledger, and the living follows if one now holds more than half."""
    if amount <= 0:
        return
    led = player.ledger
    if led and led[-1][0] == source:
        led[-1][1] += amount
    else:
        led.append([source, amount])
    total = sum(n for _, n in led)
    while total > WINDOW and led:            # trim the oldest down to the window
        over = total - WINDOW
        if led[0][1] <= over:
            total -= led.pop(0)[1]
        else:
            led[0][1] -= over
            total = WINDOW
    review(player)


def leader(player) -> str | None:
    """The living holding more than half of the window, gate or no gate."""
    for how, n in shares_of(player).items():
        if n * 2 > WINDOW:
            return how
    return None


def review(player) -> None:
    """The living follows the majority, if its gate is open (also after a gate opens: a flag set, a rank)."""
    how = leader(player)
    if how is not None and how in data() and gate_open(player, how):
        player.living = how


def shares_of(player) -> dict:
    """Shards in the window, by how they were made."""
    out: dict = {}
    for how, n in player.ledger:
        out[how] = out.get(how, 0) + n
    return out


def calling(player) -> str | None:
    """The middle name for the Hunter's living, or None for hunting (the weapon decides)."""
    return entry(getattr(player, "living", "hunting")).get("name")


# ---- Perks (only while it's your living) -----------------------------------------------------------
def _perk(player) -> dict:
    return entry(getattr(player, "living", "hunting")).get("perk", {})


def creature_part(item_type) -> bool:
    """A material from a creature (the Butcher's trade), not iron or vine (livings.json: butchery's "not")."""
    return item_type.kind == "material" and item_type.id not in entry("butchery").get("not", [])


def sells_more(player, item_type) -> float:
    """How much more an item of this type sells for (0.1 = 10%), by its kind; materials only if from
    a creature."""
    kind = item_type.kind
    if kind == "material" and not creature_part(item_type):
        return 0.0
    return float(_perk(player).get("sells", {}).get(kind, 0))


def pays_more(player, source: str) -> float:
    """How much more this work pays, if it's your living."""
    return float(_perk(player).get("pays", 0)) if getattr(player, "living", "hunting") == source else 0.0


def skill_bonus(player, skill_id: str) -> int:
    return int(_perk(player).get("skills", {}).get(skill_id, 0))


def perk_line(player) -> str | None:
    """For the sheet: what the living's perk does, in words."""
    pk = _perk(player)
    bits = [f"{_kind(k)} sell for {round(v * 100)}% more" for k, v in pk.get("sells", {}).items()]
    if pk.get("pays"):
        bits.append(f"{PAYS.get(player.living, word(player.living))} {round(pk['pays'] * 100)}% more")
    bits += [f"your {s.capitalize()} counts {n} rank{'s' if n != 1 else ''} higher" for s, n in pk.get("skills", {}).items()]
    return ("Your calling's perk: " + ", ".join(bits) + ".") if bits else None


PAYS = {"escorting": "caravans pay you", "scholarship": "the library pays you"}


def _kind(k: str) -> str:
    return {"fish": "Fish", "material": "Creature parts"}.get(k, k.capitalize())


def sheet_line(player) -> str:
    """For the character sheet: the living, how the last shards were made, the perk, a shut gate."""
    sh = shares_of(player)
    total = sum(sh.values())
    living = getattr(player, "living", "hunting")
    head = f"You make your living by {word(living)}."
    perk = perk_line(player)
    if perk:
        head += " " + perk
    if not total:
        return head + " (Your middle name follows whatever earns you more than half of your last 1,000 shards.)"
    parts = ", ".join(f"{word(h)} {round(100 * n / total)}%" for h, n in sorted(sh.items(), key=lambda kv: -kv[1]))
    line = (f"{head} Your last {total:,} shards: {parts}. More than half of the last 1,000 from one kind "
            "of work, and your middle name follows it.")
    lead = leader(player)
    if lead and lead != living and lead in data() and not gate_open(player, lead):
        line += " " + entry(lead).get("why", f"Most of your shards come from {word(lead)}, but you can't take up that calling yet.")
    return line
