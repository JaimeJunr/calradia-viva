"""Aldeões pegam em armas quando o jogador é atacado colado a uma vila dele.

Escolhas nossas, combinadas com o Jaime em 26/12/2026: só vila do jogador, a menos de 3 passos do mapa, contra qualquer
inimigo; até 8, 14 ou 20 pessoas conforme a relação com a vila (0, 20, 40) e nunca mais de um terço dos moradores;
uma vez a cada 3 dias; quem morre some da vila, e a relação cai 1 se morrer mais da metade.
Vila saqueada, pilhada ou tomada por bandidos não manda ninguém. Se o atacante ia saquear a vila, o jogo já a põe inteira
na batalha (global 320), e aí não mandamos mais gente.
Os aldeões treinados (`treino.py`) saem primeiro, dentro do mesmo limite.
"""
from collections.abc import Callable

from socorro import ENEMY, FIRST_KINGDOM, GREEN, KINGDOM, L, LAST_KINGDOM, NEG, PARTY, PATROL_TEMPLATE, READY_AT, REG0, RELIEF, SCRIPT, WAIT_HOURS, Ops
from treino import recruit_of

PLAYER = 360287970189639680
PLAYER_FACTION = FIRST_KINGDOM - 1
VILLAGE_JOINED = 144115188075855872 + 320
FIRST_VILLAGE, LAST_VILLAGE = PARTY + 92, PARTY + 202
OWNER, RELATION, STATE, BANDITS, PRISON = 7, 26, 35, 39, 8  # espaços do próprio jogo
SENT = 995  # na vila: quantos saíram
REACH, PART = 3, 3
FEW, SOME, MANY = 8, 14, 20
SEND, RETURN = "cad_villagers_to_arms", "cad_villagers_home"
TEXTS = [
    ("villagers_out", "The_villagers_of_{s37}_take_up_arms_to_defend_their_{lord/lady}!", "Os aldeões de {s37} pegam em armas para defender {seu senhor/sua senhora}!"),
    ("villagers_name", "Villagers_of_{s37}", "Aldeões de {s37}"),
]


def send_script(q: dict[str, int]) -> Ops:
    now, foe, best, near, village, x, total, cap, stacks, i, troop, men, helpers, sent, room, trained, ready = map(L, range(17))
    fit = [(1652, troop, best, i), (NEG | 1507, troop), (1653, men, best, i), (1654, x, best, i), (2106, men, x)]
    return [
        (4,), (39,), (541, PARTY, 501, 0), (31, VILLAGE_JOINED, 0), (132, ENEMY),
        (2204, foe, ENEMY), (2190, x, foe, PLAYER_FACTION), (NEG | 30, x, 0),
        (2270, now), (2133, best, -1), (2133, near, REACH),
        (6, village, FIRST_VILLAGE, LAST_VILLAGE),
        (541, village, OWNER, PLAYER), (541, village, STATE, 0), (NEG | 561, village, BANDITS, 1), (561, village, RELATION, 0),
        (521, x, village, READY_AT), (30, now, x), (2281, x, village, PARTY), (NEG | 30, x, near), (2133, near, x), (2133, best, village),
        (3,),
        (30, best, 0),
        (2133, total, 0), (1650, stacks, best), (6, i, 0, stacks), *fit, (2105, total, men), (3,),
        (2133, cap, FEW), (4,), (561, best, RELATION, 40), (2133, cap, MANY), (5,), (561, best, RELATION, 20), (2133, cap, SOME), (3,),
        (2123, x, total, PART), (2110, cap, x), (30, cap, 1),
        (1103, 0), (1100, PARTY, PATROL_TEMPLATE), (2133, helpers, REG0),
        (4,), (33, KINGDOM, FIRST_KINGDOM, LAST_KINGDOM), (1620, helpers, KINGDOM), (5,), (1620, helpers, PLAYER_FACTION), (3,),
        (2330, 37, best), (1669, helpers, q["villagers_name"]), (1640, helpers, 0), (501, helpers, 0, 0), (501, helpers, READY_AT, best),
        *recruit_of(trained, best), (2133, ready, 0),
        (6, i, 0, stacks), *fit, (31, troop, trained), (2105, ready, men), (3,),
        (2110, ready, cap), (2133, sent, ready), (2106, total, ready), (2121, near, cap, sent),
        (4,), (32, ready, 0), (1615, best, trained, ready), (1610, helpers, trained, ready), (3,),
        (1650, stacks, best),
        (6, i, 0, stacks), *fit, (2122, x, men, near), (2108, x, total), (2105, x, 1), (2110, x, men), (2121, room, cap, sent), (2110, x, room),
        (32, x, 0), (1615, best, troop, x), (1610, helpers, troop, x), (2105, sent, x), (3,),
        (2105, now, WAIT_HOURS), (501, best, READY_AT, now), (501, best, RELIEF, helpers), (501, best, SENT, sent),
        (1663, helpers, 0), (1106, q["villagers_out"], GREEN), (3,),
    ]


def home_script(add_companions: int, free: int, relation: int) -> Ops:
    village, helpers, x, alive, over, stacks, i, troop = map(L, range(8))
    return [
        (6, village, FIRST_VILLAGE, LAST_VILLAGE), (521, helpers, village, RELIEF), (32, helpers, 0),
        (2133, alive, 0), (2133, over, 0),
        (4,), (NEG | 132, helpers), (2133, over, 1),
        (5,), (NEG | 541, helpers, READY_AT, village), (2133, over, 1),  # o número já é de outro grupo
        (5,), (1680, x, helpers), (NEG | 30, x, 0), (1694, x, helpers), (NEG | 30, x, 0), (2133, over, 1),
        (1601, alive, helpers), (1, add_companions, village, helpers), (1651, stacks, helpers),
        # Vila não tem masmorra: lorde preso pelos aldeões sai livre, senão sumiria com o grupo.
        (6, i, 0, stacks), (1656, troop, helpers, i), (1507, troop), (1, free, troop), (3,),
        (1232, helpers), (3,),
        (31, over, 1), (501, village, RELIEF, 0),
        (2107, alive, 2), (521, x, village, SENT), (NEG | 30, alive, x), (1, relation, village, -1),
        (3,),
    ]


def add_villagers(scripts: bytes, menus: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable, find: Callable) -> tuple[bytes, bytes]:
    lines = scripts.split(b"\n")
    total = int(lines[1])
    names = [l.split()[0].decode() for l in lines[2::2] if l.strip()]
    ids = [SCRIPT + names.index(n) for n in ("party_add_party_companions", "remove_troop_from_prison", "change_player_relation_with_center")]
    at = 3 + 2 * names.index("process_village_raids")
    lines[at] = insert(lines[at], 0, encode((1, SCRIPT + total + 1)))
    lines[1] = lines[1].replace(str(total).encode(), str(total + 2).encode())
    while not lines[-1].strip():
        lines.pop()
    tail = [l for name, ops in ((SEND, send_script(q)), (RETURN, home_script(*ids))) for l in (f"{name} -1\r".encode(), body(ops) + b"\r")]
    rows = menus.split(b"\n")
    fight = find(rows, "menu_simple_encounter")
    joined = encode((1, SCRIPT + names.index("let_nearby_parties_join_current_battle"), 0, 0))[1]
    rows[fight] = insert(rows[fight], 4, encode((1, SCRIPT + total)), after=joined)
    return b"\n".join([*lines, *tail, b""]), b"\n".join(rows)
