"""Write the Academy's floors above the ground: data/maps/academy_2.txt to academy_<TOP>.txt (v0.106.0).

The plans are in layout.py, which tools/city_plan/build_city.py also reads for the ground floor, so the
stairs line up. Re-running it overwrites hand edits to the floor maps.

    python tools/academy/build_academy.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout  # noqa: E402

OUT = HERE.parents[1] / "data" / "maps"


def write(n: int) -> Path:
    title, g, lines = layout.floor(n)
    rows = ["".join(ch if ch is not None else "#" for ch in row) for row in g]
    header = [
        f"; The Academy, floor {n} (tools/academy/build_academy.py; plans in tools/academy/layout.py).",
        f";title={title}",
        ";light=lit",
        ";safe=yes",
        "; Stairs, signs and locked doors (game/floors.py).",
        *[f";{kind}={x},{y} {text}" for kind, x, y, text in lines if kind != "npc"],
        *[f";npc={x},{y} {who}" for kind, x, y, who in lines if kind == "npc"],
    ]
    path = OUT / f"academy_{n}.txt"
    path.write_text("\n".join(header) + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    for n in range(2, layout.TOP + 1):
        print("wrote", write(n).relative_to(HERE.parents[1]))
