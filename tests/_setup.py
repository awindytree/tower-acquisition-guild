"""Shared set-up for the test suites (v0.105.0): a stand-in for tcod when it isn't installed, and a
fresh game the way the balance bot makes one. Run a suite from the project root:
    python tests/test_floors.py
"""
import os
import random
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("TAG_NO_STORY", "1")
sys.path.insert(0, str(ROOT))

try:
    import tcod  # noqa: F401
    import tcod.event  # noqa: F401
except ImportError:
    class _AnyKey(type):
        _ids: dict = {}

        def __getattr__(cls, name):
            if name.startswith("__"):
                raise AttributeError(name)
            return cls._ids.setdefault(name, len(cls._ids) + 1)
    ev = types.ModuleType("tcod.event")
    ev.KeySym = _AnyKey("KeySym", (), {})

    class _E: ...
    ev.Event, ev.Quit, ev.KeyDown = _E, type("Quit", (_E,), {}), type("KeyDown", (_E,), {})
    t = types.ModuleType("tcod")
    t.event = ev
    sys.modules["tcod"], sys.modules["tcod.event"] = t, ev

DATA = ROOT / "data"


def make_engine(seed: int = 1, saves=None):
    from game.artifacts import load_workshops
    from game.engine import Engine
    from game.game_map import GameMap
    from game.hunt import load_regions
    from game.items import Catalogue
    from game.monsters import load_monster_types
    from game.player import Player
    from game.shops import load_shops
    random.seed(seed)
    cat = Catalogue.load(DATA / "items.json")
    city, start = GameMap.from_file(DATA / "maps" / "city.txt")
    rng = random.Random(seed)
    new = lambda: Player.new(DATA / "player.json", cat, *start, rng=rng)
    e = Engine(city, new(), cat, load_regions(DATA / "keywords.json"), load_monster_types(DATA / "monsters.json"),
               new_hunter=new, saves=saves, shops=load_shops(DATA / "shops.json", cat),
               workshops=load_workshops(DATA / "workshops.json"))
    e.rng = random.Random(seed + 1)
    e.new_game()
    e.screen = None
    return e
