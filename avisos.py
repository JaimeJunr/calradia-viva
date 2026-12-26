"""Avisos destacados quando o perigo é numa terra do jogador (vila, castelo ou cidade)."""
from collections.abc import Callable

LOCAL, SCRIPT, PLAYER = 1224979098644774912, 936748722493063168, 360287970189639680
GONG = 1152921504606846976 + 3
OWNER_SLOT = 7
RED, ORANGE = 0xFF3030, 0xFFA020
RAID, LOOTED, SIEGE, NEAR = 1, 2, 3, 4
SCRIPT_NAME = "cad_own_land_alert"

TEXTS = [
    ("own_raid", "Your_villagers_beg_for_help:_{s38}_is_raiding_{s37},_on_your_lands!", "Os camponeses pedem socorro: {s38} está saqueando {s37}, em suas terras!"),
    ("own_looted", "Grim_news_from_your_lands:_{s38}_has_looted_{s37}.", "Más notícias de suas terras: {s38} pilhou {s37}."),
    ("own_siege", "Your_garrison_calls_for_aid:_{s38}_has_laid_siege_to_{s37}!", "Sua guarnição pede reforços: {s38} cercou {s37}!"),
    ("own_near_small", "Your_people_have_sighted_a_small_enemy_band_near_{s37}.", "Sua gente avistou um pequeno bando inimigo perto de {s37}."),
    ("own_near_group", "Your_people_have_sighted_a_company_of_enemies_near_{s37}.", "Sua gente avistou uma companhia inimiga perto de {s37}."),
    ("own_near_army", "Your_people_have_sighted_an_enemy_army_near_{s37}!", "Sua gente avistou um exército inimigo perto de {s37}!"),
]

Ops = list[tuple[int, ...]]


def L(n: int) -> int:
    return LOCAL + n


def alert_script(q: dict[str, int]) -> Ops:
    """(lugar, tipo, inimigo ou força): só fala se o lugar for do jogador."""
    place, kind, enemy = L(0), L(1), L(2)
    out: Ops = [(23, place, 1), (23, kind, 2), (23, enemy, 3), (4,), (541, place, OWNER_SLOT, PLAYER), (2342, 37, place), (4,)]
    out += [(31, kind, NEAR), (4,), (0x80000000 | 30, enemy, 1000), (1106, q["own_near_small"], ORANGE),
            (5,), (0x80000000 | 30, enemy, 4000), (1106, q["own_near_group"], ORANGE),
            (5,), (1106, q["own_near_army"], RED), (3,)]
    out += [(5,), (30, enemy, 0), (2330, 38, enemy), (4,)]
    for i, (value, text) in enumerate(((RAID, "own_raid"), (LOOTED, "own_looted"), (SIEGE, "own_siege"))):
        out += ([(5,)] if i else []) + [(31, kind, value), (1105, q[text], RED)]
    return out + [(3,), (600, GONG), (3,), (3,)]


def add_alerts(raw: bytes, q: dict[str, int], q_game: dict[str, int], insert: Callable, encode: Callable, body: Callable) -> bytes:
    lines = raw.split(b"\n")
    total = int(lines[1])
    names = [l.split()[0].decode() for l in lines[2::2] if l.strip()]
    alert = SCRIPT + total

    def call(place: int, kind: int, enemy: int) -> tuple[int, ...]:
        return (1, alert, L(place), kind, L(enemy))

    points = [
        ("process_village_raids", (501, L(1), 38, 1), [call(1, RAID, 11)], []),
        ("process_village_raids", (1105, q_game["looted"]), [call(1, LOOTED, 11)], []),
        ("process_hero_ai", (1105, q_game["besieged"]), [call(4, SIEGE, 1)], []),
        ("process_alarms", (521, L(23), L(1), 67), [(541, L(1), OWNER_SLOT, PLAYER), call(1, NEAR, 23), (5,)], [b"4", b"0"]),
    ]
    for name, after, new, extra in points:
        at = 3 + 2 * names.index(name)
        lines[at] = insert(lines[at], 0, encode(*new), after=encode(after)[1] + extra)
    lines[1] = lines[1].replace(str(total).encode(), str(total + 1).encode())
    while not lines[-1].strip():
        lines.pop()
    return b"\n".join([*lines, f"{SCRIPT_NAME} -1\r".encode(), body(alert_script(q)) + b"\r", b""])
