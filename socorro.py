"""A guarnição de uma cidade ou castelo aliado socorre o jogador atacado perto dos portões.

Limites (a ajuda é pequena de propósito, para não desequilibrar o jogo): só contra lordes de reino inimigo que atacam o jogador,
no máximo 25 homens da cidade ou 12 do castelo, uma vez a cada 3 dias, e quem morrer some da guarnição.
"""
from collections.abc import Callable

REG0, LOCAL, SCRIPT = 72057594037927936, 1224979098644774912, 936748722493063168
PARTY = 648518346341351424
KINGDOM, ENEMY = 144115188075855872 + 415, 144115188075855872 + 316
PATROL_TEMPLATE = 576460752303423488 + 45
FIRST_KINGDOM, LAST_KINGDOM = 432345564227567616 + 15, 432345564227567616 + 21
FIRST_WALLED, FIRST_CASTLE, LAST_WALLED = PARTY + 22, PARTY + 44, PARTY + 92
READY_AT, RELIEF = 990, 991  # na cidade; no grupo de socorro, READY_AT guarda a cidade de origem
WAIT_HOURS, MIN_GARRISON = 72, 40
NEG, OR = 0x80000000, 0x40000000
GREEN = 0x66DD66
SEND, RETURN = "cad_garrison_relief", "cad_garrison_return"

TEXTS = [
    ("relief_out", "The_garrison_of_{s37}_opens_the_gates_and_rides_to_your_aid!", "A guarnição de {s37} abre os portões e vem em seu socorro!"),
    ("relief_name", "Garrison_of_{s37}", "Guarnição de {s37}"),
]

Ops = list[tuple[int, ...]]


def L(n: int) -> int:
    return LOCAL + n


def send_script(q: dict[str, int], relation: int) -> Ops:
    reach, now, foe, best, near, town, x, total, cap, stacks, i, troop, men, relief, sent = map(L, range(15))
    return [
        (4,), (39,), (541, PARTY, 501, 0), (33, KINGDOM, FIRST_KINGDOM, LAST_KINGDOM), (132, ENEMY),
        (2204, foe, ENEMY), (33, foe, FIRST_KINGDOM, LAST_KINGDOM), (2190, x, foe, KINGDOM), (NEG | 30, x, 0),
        (2133, reach, 4), (4,), (2273,), (2133, reach, 2), (3,),  # de noite os portões estão fechados
        (2270, now), (2133, best, -1),
        (6, town, FIRST_WALLED, LAST_WALLED), (2204, x, town), (31, x, KINGDOM), (541, town, 54, -1),
        (NEG | 561, town, READY_AT, now), (2281, near, town, PARTY), (NEG | 30, near, reach),
        (2133, reach, near), (2133, best, town), (3,),
        (30, best, 0),
        # O senhor do lugar não manda ninguém por quem ele detesta.
        (521, x, best, 7), (2133, near, 0), (4,), (32, x, 0), (1, relation, x), (2133, near, REG0), (3,), (30, near, 0),
        (2133, total, 0), (1650, stacks, best),
        (6, i, 0, stacks), (1652, troop, best, i), (NEG | 1507, troop), (1653, men, best, i), (1654, x, best, i),
        (2106, men, x), (2105, total, men), (3,),
        (30, total, MIN_GARRISON), (2123, cap, total, 8), (4,), (33, best, FIRST_WALLED, FIRST_CASTLE), (2110, cap, 25), (5,), (2110, cap, 12), (3,),
        (1103, 0), (1100, PARTY, PATROL_TEMPLATE), (2133, relief, REG0), (1620, relief, KINGDOM),
        (2330, 37, best), (1669, relief, q["relief_name"]), (1640, relief, 0), (501, relief, 0, 0), (501, relief, READY_AT, best),
        (2133, sent, 0),
        (7, i, 0, stacks), (NEG | 30, sent, cap), (1652, troop, best, i), (NEG | 1507, troop), (1653, men, best, i), (1654, x, best, i),
        (2106, men, x), (2122, x, men, cap), (2108, x, total), (2105, x, 1), (2110, x, men), (2121, near, cap, sent), (2110, x, near),
        (32, x, 0), (1615, best, troop, x), (1610, relief, troop, x), (2105, sent, x), (3,),
        (2105, now, WAIT_HOURS), (501, best, READY_AT, now), (501, best, RELIEF, relief),
        (1663, relief, 0), (1106, q["relief_out"], GREEN), (3,),
    ]


def return_script(add_companions: int) -> Ops:
    """Depois da batalha, os sobreviventes (e os prisioneiros deles) voltam para a guarnição."""
    town, relief, x, stacks, i, troop, men = map(L, range(7))
    return [
        (6, town, FIRST_WALLED, LAST_WALLED), (521, relief, town, RELIEF), (32, relief, 0),
        (4,), (NEG | 132, relief), (501, town, RELIEF, 0),
        (5,), (NEG | 541, relief, READY_AT, town), (501, town, RELIEF, 0),
        (5,), (1680, x, relief), (NEG | 30, x, 0), (1694, x, relief), (NEG | 30, x, 0), (501, town, RELIEF, 0),
        (4,), (2204, x, town), (2204, men, relief), (31, x, men),
        (1, add_companions, town, relief), (1651, stacks, relief),
        (6, i, 0, stacks), (1656, troop, relief, i), (1657, men, relief, i), (1611, town, troop, men),
        (4,), (1507, troop), (500, troop, 8, town), (3,), (3,),
        (3,), (1232, relief), (3,), (3,),
    ]


def add_relief(scripts: bytes, menus: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable) -> tuple[bytes, bytes]:
    lines = scripts.split(b"\n")
    total = int(lines[1])
    names = [l.split()[0].decode() for l in lines[2::2] if l.strip()]

    def script(name: str) -> int:
        return SCRIPT + names.index(name)

    at = 3 + 2 * names.index("process_village_raids")
    lines[at] = insert(lines[at], 0, encode((1, SCRIPT + total + 1)))
    lines[1] = lines[1].replace(str(total).encode(), str(total + 2).encode())
    while not lines[-1].strip():
        lines.pop()
    new = [(SEND, send_script(q, script("troop_get_player_relation"))), (RETURN, return_script(script("party_add_party_companions")))]
    tail = [l for name, ops in new for l in (f"{name} -1\r".encode(), body(ops) + b"\r")]
    menu_lines = menus.split(b"\n")
    where = [i for i, l in enumerate(menu_lines) if l.startswith(b"menu_simple_encounter ")]
    if len(where) != 1:
        raise SystemExit(f"menu_simple_encounter: esperado 1, achei {len(where)}")
    after = encode((1, script("let_nearby_parties_join_current_battle"), 0, 0))[1]
    menu_lines[where[0]] = insert(menu_lines[where[0]], 4, encode((1, SCRIPT + total)), after=after)
    return b"\n".join([*lines, *tail, b""]), b"\n".join(menu_lines)
