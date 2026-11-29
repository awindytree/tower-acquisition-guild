"""The Academy's floor plans (v0.106.0; claude/design-academy.md). One source for both builders:
tools/city_plan/build_city.py carves the ground floor into the city, and tools/academy/build_academy.py
writes the floors above (data/maps/academy_2.txt to academy_4.txt).

The outline is a T on its side (user, 2026-11-28: grow it, but the Tower Gate's road boxes in the east):
the front, 40 wide, faces the plaza as before; behind it a back hall 60 wide reaches west over what was
open ground outside the wall. Every floor has the same outline, so the stairs line up.

    x 0                 20                                      59
  y 0 +---------------------------------------------------------+
      |  back hall: three rooms (the library and a reading room   |
      |  on the ground floor), doors onto the corridor at y 9     |
  y 9 +-------------------+-------------------------------------+
                          | corridor (y 10-11)                  |
                          | rooms (y 13-19) | stair hall | rooms|
  y20                     +-----------------------------------+-+

Coordinates here are the building's own (0-59, 0-20). The city places the outline with its top-left at
(ORIGIN); the floors above use these coordinates as they are.
Every name and line below is the assistant's placeholder, for the user to rewrite.

Furniture (v0.107.0): p desk, v bench, o laboratory bench, l a Judge's seat, b shelves. People: ("npc",
x, y, folk id) lines (data/townsfolk.json); the ground floor's go into the city map with the librarian.
"""
W, H = 60, 21
FRONT_X0 = 20          # the front (the part on the plaza) runs x 20-59, y 9-20
BACK_Y1 = 9            # the back hall runs y 0-9, x 0-59
STAIRS = (39, 15)      # stairs up (and, upstairs, down) in the middle of the front
ORIGIN = (88, 3)       # where the outline's corner sits on the city map (build_city.py)
TOP = 4                # the highest floor


def inside(x, y):
    """Is (x, y) part of the building's outline (walls included)?"""
    return 0 <= x < W and 0 <= y < H and (y <= BACK_Y1 or x >= FRONT_X0)


def blank():
    """The outline: outer walls, nothing inside yet. Cells outside it are None."""
    g = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if inside(x, y):
                edge = any(not inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                g[y][x] = "#" if edge else "."
    for x in range(FRONT_X0, W):          # the wall between the back hall and the front
        g[BACK_Y1][x] = "#"
    return g


def fill(g, x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch


def wall_x(g, x, y0, y1):
    for y in range(y0, y1 + 1):
        g[y][x] = "#"


def wall_y(g, y, x0, x1):
    for x in range(x0, x1 + 1):
        g[y][x] = "#"


# ---- The rooms of an upper floor: three in the back hall, two in the front, the stair hall between ----
BACK_ROOMS = [(1, 28, 24), (30, 43, 36), (45, 58, 51)]   # (x0, x1, door x) along y 1-8; doors at y 9
FRONT_ROOMS = [(21, 31, 26), (48, 58, 53)]               # along y 13-19; doors at y 12


def upper(names, floor_ch="w", locked=()):
    """An upper floor. names: five (label, text) for the back rooms (west to east) and the front rooms
    (west, east). locked: indexes (0-4) of rooms whose door stays shut, as (index, why)."""
    g = blank()
    fill(g, 1, 1, W - 2, BACK_Y1 - 1, floor_ch)          # the back hall's rooms
    for x0, x1, _ in BACK_ROOMS[:-1]:
        wall_x(g, x1 + 1, 1, BACK_Y1 - 1)
    fill(g, FRONT_X0 + 1, 10, W - 2, 11, ".")             # the corridor
    wall_y(g, 12, FRONT_X0 + 1, W - 2)
    fill(g, FRONT_X0 + 1, 13, W - 2, H - 2, floor_ch)
    wall_x(g, 32, 12, H - 2)
    wall_x(g, 47, 12, H - 2)
    fill(g, 33, 12, 46, H - 2, ".")                       # the stair hall, open to the corridor
    lines = []
    shut = dict(locked)
    doors = [(dx, BACK_Y1) for _, _, dx in BACK_ROOMS] + [(dx, 12) for _, _, dx in FRONT_ROOMS]
    for i, ((dx, dy), (label, text)) in enumerate(zip(doors, names)):
        if i in shut:
            g[dy][dx] = "x"
            lines.append(("locked", dx, dy, shut[i]))
        else:
            g[dy][dx] = "+"
        g[dy][dx - 1] = "t"                               # the sign beside the door, on the corridor side
        lines.append(("sign", dx - 1, dy, f"{label}|{text}"))
    return g, lines


def ground():
    """The ground floor: the library and the reading room behind, the Great Hall in front."""
    g = blank()
    fill(g, 1, 1, W - 2, BACK_Y1 - 1, ".")
    wall_x(g, 43, 1, BACK_Y1 - 1)                         # library | reading room
    for y in (2, 4, 6):                                   # the library's stacks, with aisles through
        for x in range(2, 42):
            if x not in (11, 12, 22, 23, 32, 33, 41):
                g[y][x] = "b"
    fill(g, 44, 1, W - 2, BACK_Y1 - 1, "w")               # the reading room: wooden floor, shelves along the back
    for x in range(45, W - 2):
        g[1][x] = "b"
    fill(g, FRONT_X0 + 1, 10, W - 2, H - 2, ".")          # the Great Hall
    for y in (12, 17):                                    # two rows of pillars
        for x in range(23, W - 2, 4):
            if abs(x - STAIRS[0]) > 2:
                g[y][x] = "#"
    lines = []
    for door_x, label, text in ((35, "The library", "The Academy library. Lore, history, the artifacts: "
                                 "what's known of the Overland is kept here."),
                                (51, "The reading room", "The reading room. Quiet, please.")):
        g[BACK_Y1][door_x] = "+"
        g[BACK_Y1][door_x - 1] = "t"
        lines.append(("sign", door_x - 1, BACK_Y1, f"{label}|{text}"))
    for x in (35, 39, 40, 44):                            # the doors onto the plaza
        g[H - 1][x] = "+"
    for y in (4, 6):                                      # the reading room's desks
        for x in range(46, W - 3, 3):
            g[y][x] = "p"
    sx, sy = STAIRS
    g[sy][sx] = "{"
    lines.append(("stairs", sx, sy, "academy:2"))
    lines.append(("npc", 37, 8, "librarian"))             # in the library, by its door
    lines += [("npc", x, y, who) for x, y, who in PEOPLE[1]]
    return g, lines


FLOORS = {
    2: ("The Academy, second floor: classrooms", [
        ("The artifice lecture hall", "The artifice lecture hall. Anyone may study artifice here."),
        ("A classroom: the Starsong and letters", "A classroom. The Starsong and letters (placeholder)."),
        ("A classroom: the Overland's history", "A classroom. The history of the Overland (placeholder)."),
        ("A classroom: the creatures of the miasma", "A classroom. The creatures of the miasma (placeholder)."),
        ("The teachers' common room", "The teachers' common room (placeholder)."),
    ], ()),
    3: ("The Academy, third floor: laboratories", [
        ("The artifice laboratory", "The artifice laboratory. Broken artifacts on every bench."),
        ("A laboratory", "A laboratory (placeholder: its work is for later)."),
        ("A sealed laboratory", "A sealed laboratory."),
        ("A laboratory", "A laboratory (placeholder: its work is for later)."),
        ("The stores", "The laboratories' stores (placeholder)."),
    ], ((2, "Sealed by order of the CHLP. Something in there is still humming."),)),
    4: ("The Academy, fourth floor: the courts", [
        ("The full bench", "The Council for Higher Litigation and Precedent's great courtroom: twelve seats."),
        ("A courtroom", "A courtroom, for trials before one Judge."),
        ("The Judges' chambers", "The Judges' chambers."),
        ("The records office", "The Kritarchy's records office (placeholder)."),
        ("The clerk of the court", "The clerk of the court's office (placeholder)."),
    ], ((2, "The Judges' chambers. A Judge's business is their own."),)),
}


def floor(n):
    """Floor n (2-TOP): its title, map rows and lines."""
    title, names, locked = FLOORS[n]
    g, lines = upper(names, locked=locked)
    for x, y, ch in FURNITURE[n]:
        g[y][x] = ch
    lines += [("npc", x, y, who) for x, y, who in PEOPLE[n]]
    sx, sy = STAIRS
    g[sy][sx] = "}"
    lines.append(("stairs", sx, sy, "city" if n == 2 else f"academy:{n - 1}"))
    if n < TOP:
        g[sy][sx + 1] = "{"
        lines.append(("stairs", sx + 1, sy, f"academy:{n + 1}"))
    if n == TOP:                                          # windows north, toward Myligast
        for wx in (8, 18):
            g[0][wx] = "t"
            lines.append(("sign", wx, 0, "The north windows|North, over the rooftops and the wall: "
                                         "Myligast, rising until it's lost from sight."))
    return title, g, lines


# ---- Furniture and people (v0.107.0) ---------------------------------------------------------------
def _row(y, x0, x1, ch, skip=()):
    return [(x, y, ch) for x in range(x0, x1 + 1) if x not in skip]


def _grid(xs, ys, ch):
    return [(x, y, ch) for y in ys for x in xs]


FURNITURE = {
    2: (_row(2, 12, 16, "p")                                      # the lecturer's desk
        + _row(4, 3, 26, "v", skip=(13, 14)) + _row(6, 3, 26, "v", skip=(13, 14))   # benches, an aisle
        + _grid(range(32, 43, 3), (3, 6), "p")                    # classrooms: desks
        + _grid(range(47, 58, 3), (3, 6), "p")
        + _grid(range(23, 31, 3), (15, 17), "p")
        + _row(15, 50, 52, "p") + _row(15, 54, 56, "p")),         # the common room: two tables
    3: (_row(3, 3, 26, "o", skip=(13, 14)) + _row(6, 3, 26, "o", skip=(13, 14))   # the artifice laboratory
        + _row(3, 32, 41, "o") + _row(6, 32, 41, "o")
        + _row(3, 47, 56, "o") + _row(6, 47, 56, "o")
        + _row(15, 23, 30, "o")
        + _row(14, 49, 57, "b") + _row(16, 49, 57, "b") + _row(18, 49, 57, "b")),  # the stores' shelves
    4: (_row(2, 8, 19, "l")                                       # the full bench: twelve seats
        + _row(5, 3, 26, "v", skip=(13, 14)) + _row(7, 3, 26, "v", skip=(13, 14))  # the public gallery
        + [(36, 2, "l")] + _row(5, 32, 41, "v") + _row(7, 32, 41, "v")             # a courtroom: one seat
        + _row(3, 47, 56, "p")                                    # the Judges' chambers
        + _row(14, 22, 30, "b", skip=(26,)) + _row(18, 22, 30, "b") + _row(16, 24, 28, "p")   # the records
        + _row(15, 52, 54, "p")),                                 # the clerk of the court's desk
}

PEOPLE = {   # (x, y, folk id); 1 is the ground floor (the librarian is placed in ground())
    1: [(42, 14, "academy_steward"), (52, 5, "academy_reader"), (18, 3, "academy_browser")],
    2: [(14, 1, "academy_lecturer"), (8, 5, "academy_student"), (20, 7, "academy_student2"),
        (36, 2, "academy_teacher"), (53, 17, "academy_teacher2")],
    3: [(10, 4, "academy_researcher"), (36, 4, "academy_researcher2"), (26, 17, "academy_assistant")],
    4: [(26, 15, "records_clerk"), (53, 14, "court_clerk"), (30, 10, "petitioner")],
}
