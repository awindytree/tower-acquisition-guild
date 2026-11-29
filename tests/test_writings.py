"""The writings written with the user, and Clover (v0.112.0; claude/writings-drafts.md, claude/writings-batch1.md).

Every writing loads, can be read (line breaks kept, paragraphs apart), and teaches only words that exist and
aren't the story's own. Clover is a feature word: its places grow glowing clover all through every area,
the same each trip; in the dark it lights its own patch and can be seen beyond the torch's reach.
"""
import _setup  # noqa: F401
from _setup import make_engine

from game import glow, keywords
from game.hunt import make_contracts


def check(cond, what):
    if not cond:
        raise AssertionError(what)
    print("  ok:", what)


def main():
    e = make_engine(6)
    print("The writings")
    ws = [t for t in e.catalogue.types.values() if getattr(t, "writing", None)]
    check(len(ws) >= 49, f"{len(ws)} writings load")
    kw = e.regions.keywords
    story = {wid for wid in kw.all_ids() if kw.word(wid).data.get("story")}
    for t in ws:
        for wid in t.writing.get("teaches", []):
            check(wid in kw.all_ids(), f"{t.name}: teaches {wid}, a word that exists")
            if not t.properties.get("story"):
                check(wid not in story, f"{t.name}: doesn't give away a story word")
    from game.screens import ReadingScreen
    ledger = next(t for t in ws if t.id == "workshop_ledger")
    lines = [s for s, _ in ReadingScreen(ledger.writing["title"], ledger.writing["text"]).lines(e, 60)]
    check(lines[:5] == ["R, mapping, consigned", "C, light, purchased", "U, light, purchased",
                        "C, armor, consigned", "VR, windcatcher, couldn't afford to buy"],
          "a ledger's rows stay one to a line")
    check(lines[5] == "" and lines[6].startswith("Entries continue"), "and a blank line starts a paragraph")
    note = next(t for t in ws if t.id == "clover_reminder")
    check(note.writing.get("teaches") == ["clover"], "the mysterious reminder teaches Clover")

    print("Clover")
    check(kw.slot_of("clover") == "feature" and "clover" not in story, "Clover is an ordinary feature word")
    region = e.regions.place("quiet", "hollow", "clover")
    check(region.plants and region.plants[0][0] == "y", "a Clover place grows glowing clover")
    from game.hunt import Hunt
    c = make_contracts(region, e.day, e.catalogue, 1)[0]
    gm = Hunt(c, e.monster_types).area(0, e.catalogue)
    n = sum(1 for x in range(gm.width) for y in range(gm.height) if gm.tile_at(x, y).symbol == "y")
    check(n > 40, f"all through the area ({n} cells)")
    c2 = make_contracts(region, e.day + 9, e.catalogue, 1)[0]
    gm2 = Hunt(c2, e.monster_types).area(0, e.catalogue)
    check((gm2.kinds == gm.kinds).all(), "the same each trip: the words fix it")
    lit = glow.light(gm)
    check(lit is not None and lit.max() == 1.0 and (lit > 0).sum() > n, "it lights its own patch and around it")
    plain = Hunt(make_contracts(e.regions.place("quiet", "hollow", "silence"), e.day, e.catalogue, 1)[0],
                 e.monster_types).area(0, e.catalogue)
    check(glow.light(plain) is None, "a place without it doesn't glow")

    print("Seen in the dark")
    check(gm.light == "dark", "Hollow is dark")
    e.hunt = None
    e.game_map = gm
    gm.fog = True
    ex = next((x, y) for x in range(gm.width) for y in range(gm.height) if gm.tile_at(x, y).symbol == "H")
    e.player.x, e.player.y = ex
    e.update_fov()
    import numpy as np
    xs, ys = np.indices((gm.width, gm.height))
    far = np.hypot(xs - ex[0], (ys - ex[1]) * 2) > e.light_radius + 3
    check((e.visible & far & (lit > 0)).any(), "glowing clover beyond the torch's reach can be seen")
    check(not (e.visible & far & (lit == 0)).any(), "but dark ground out there still can't")
    print("test_writings: all passed")


if __name__ == "__main__":
    main()
