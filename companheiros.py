"""Listas dos companheiros e dos pretendentes procurados, sem limite de quantos cabem no caderno.

Os companheiros ficam numa entrada só deles no diário de missões, que abre com a primeira notícia e some quando
todos voltam. Os pretendentes ficam na página de viagem, que só tem 8 linhas. Por isso cada lista vai numa anotação
só, refeita a cada 2 horas do jogo a partir do que ficou guardado em cada pessoa. Quem volta ao grupo sai da lista.
"""
from collections.abc import Callable

REG, LOCAL, SCRIPT, GLOBAL = 72057594037927936, 1224979098644774912, 936748722493063168, 144115188075855872
TROOP = PLAYER = 360287970189639680
COMPANIONS = (TROOP + 239, TROOP + 255)
PLACE, SEEN, JAILED = 996, 997, 998  # no companheiro; SEEN é a hora + 1, para 0 significar "nunca"
NO_DATE = 1  # em SEEN: anotação antiga, que não guardou o dia
BROUGHT = 506  # no jogador: 1 depois que as anotações antigas vieram para a lista
CLAIMANTS = (TROOP + 381, TROOP + 387)
PAGE = 0
QUEST = 504403158265495552 + 61  # qst_blank_quest_3: vaga do mod que nada usa e que a partida já guarda
QUEST_LINE, QUEST_LOG_UPDATED = 2, 216172782113783808 + 406
QUEST_NAME = ("Companions_I_am_looking_for", "Companheiros que procuro")
# quem, título, linha da página (None: diário de missões), espaço do jogador que diz se a lista está na página, linhas da versão antiga (só três)
LISTS = [
    (COMPANIONS, "mate_head", None, 504, (1, 2, 3)),
    (CLAIMANTS, "claim_head", 6, 505, ()),
]
ASKED, MET_BY_TRAVELER = GLOBAL + 135, GLOBAL + 247
CUR_CENTER = 12
NEG = 0x80000000
REMEMBER, WRITE = "cad_remember_companion", "cad_write_companions"

TEXTS = [
    ("mate_head", "What_I_heard_of_them:", "O que ouvi sobre eles:"),
    ("claim_head", "Claimants_to_the_thrones:", "Pretendentes aos tronos:"),
    ("mate_line", "{s36}^-_{s38}:_{s37}", "{s36}^- {s38}: {s37}"),
    ("mate_jail", "{s36},_in_the_dungeon", "{s36}, no calabouço"),
    ("mate_today", "{s36}_(heard_today)", "{s36} (soube hoje)"),
    ("mate_day", "{s36}_(heard_yesterday)", "{s36} (soube há 1 dia)"),
    ("mate_days", "{s36}_(heard_{reg63}_days_ago)", "{s36} (soube há {reg63} dias)"),
    ("mate_note", "{s36}", "{s36}"),
]
Ops = list[tuple[int, ...]]
Old = list[tuple[int, int, int]]  # companheiro, lugar, preso (0 ou 1)


def script_ops(q: dict[str, int], write_id: int, cancel_id: int, old: Old) -> list[tuple[str, Ops]]:
    mate, place, jailed, now = (LOCAL + i for i in range(4))
    remember = [
        (23, mate, 1), (23, place, 2), (23, jailed, 3),
        (4,), (32, place, 0), (132, place), (2270, now), (2105, now, 1),
        (500, mate, PLACE, place), (500, mate, SEEN, now), (500, mate, JAILED, jailed), (3,),
        (1, write_id),
    ]
    write = bring_old(old) + [op for group in LISTS for op in list_ops(q, cancel_id, *group)]
    return [(REMEMBER, remember), (WRITE, write)]


def bring_old(old: Old) -> Ops:
    """Traz uma vez, para a lista nova, o que a versão antiga só deixou escrito na página de viagem."""
    if not old:
        return []
    each = [op for mate, place, jailed in old for op in [
        (4,), (540, TROOP + mate, SEEN, 0), (500, TROOP + mate, PLACE, place), (500, TROOP + mate, JAILED, jailed),
        (500, TROOP + mate, SEEN, NO_DATE), (3,)]]
    return [(4,), (540, PLAYER, BROUGHT, 0), (500, PLAYER, BROUGHT, 1), *each, (3,)]


def list_ops(q: dict[str, int], cancel_id: int, who: tuple[int, int], head: str, line: int | None, shown: int, old_lines: tuple[int, ...]) -> Ops:
    mate, count, seen, place, now, days = (LOCAL + i for i in range(6))
    days_reg = REG + 63
    clean = [(4,), (30, count, 3), (2319, 36), *[(1092, PAGE, old, q["mate_note"], 0) for old in old_lines], (3,)]
    if line is None:
        put = [(4,), (0x80000000 | 200, QUEST), (1290, QUEST), (1280, QUEST, -1), (506, QUEST, 2, -1), (506, QUEST, 4, -1),
               (506, QUEST, 6, -1), (1106, QUEST_LOG_UPDATED), (3,), (1113, QUEST, QUEST_LINE, q["mate_note"], 0)]
        drop = [(1, cancel_id, QUEST)]
    else:
        put = [(1092, PAGE, line, q["mate_note"], 0)]
        drop = [(2319, 36), *put]
    return [
        (2133, count, 0), (2270, now), (2320, 36, q[head]),
        (6, mate, *who),
        (520, seen, mate, SEEN), (32, seen, 0),
        (4,), (110, mate), (500, mate, SEEN, 0), (2133, seen, 0), (3,), (32, seen, 0),
        (520, place, mate, PLACE), (132, place),
        (2105, count, 1), (2322, 38, mate), (2330, 37, place), (2320, 36, q["mate_line"]),
        (4,), (540, mate, JAILED, 1), (2320, 36, q["mate_jail"]), (3,),
        (2121, days, now, seen), (2105, days, 1), (2108, days, 24), (2133, days_reg, days),
        (4,), (31, seen, NO_DATE), (5,), (NEG | 30, days, 1), (2320, 36, q["mate_today"]), (5,), (31, days, 1), (2320, 36, q["mate_day"]),
        (5,), (2320, 36, q["mate_days"]), (3,),
        (3,),
        (4,), (32, count, 0), *put, (500, PLAYER, shown, 1),
        (5,), (540, PLAYER, shown, 1), *drop, (500, PLAYER, shown, 0), (3,),
        *(clean if old_lines else []),
    ]


def add_list(scripts: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable,
             find: Callable, consequence_at: Callable, old: Old) -> tuple[bytes, bytes]:
    rows = scripts.split(b"\n")
    while not rows[-1].strip():
        rows.pop()
    total = int(rows[1])
    names = [l.split()[0].decode() for l in rows[2::2]]
    remember_id, write_id = SCRIPT + total, SCRIPT + total + 1
    raids = 3 + 2 * names.index("process_village_raids")
    rows[raids] = insert(rows[raids], 0, encode((1, write_id)))
    rows[1] = rows[1].replace(str(total).encode(), str(total + 2).encode())
    rows += [l for name, ops in script_ops(q, write_id, SCRIPT + names.index("cancel_quest"), old) for l in (f"{name} -1\r".encode(), body(ops) + b"\r")]

    said = talk.split(b"\n")
    at = find(said, "dlga_tavern_traveler_companion_location_tell:tavern_traveler_pretalk")
    place, jailed = LOCAL, LOCAL + 1
    said[at] = insert(said[at], consequence_at(said[at]), encode(
        (2133, jailed, 1), (4,), (560, ASKED, CUR_CENTER, 1), (2133, jailed, 0), (3,),
        (1, remember_id, ASKED, place, jailed)))
    at = find(said, "dlga_tavern_traveler_pretender_location_tell:tavern_traveler_pretalk")
    said[at] = insert(said[at], consequence_at(said[at]), encode((1, remember_id, ASKED, place, 0)))
    # Esta fala zera o companheiro nas consequências; por isso guardamos no fim das condições.
    at = find(said, "dlga_start:tavern_traveler_lost_companion_thanks")
    said[at] = insert(said[at], 3, encode((1, remember_id, MET_BY_TRAVELER, place, 0)))
    return b"\n".join([*rows, b""]), b"\n".join(said)


def name_quest(raw: bytes) -> bytes:
    old, new = b"qst_blank_quest_3 {!}blank_quest 2 {!}placeholder ", f"qst_blank_quest_3 {QUEST_NAME[0]} 2 {QUEST_NAME[0]} ".encode()
    if raw.count(old) != 1:
        raise SystemExit("o mod mudou: a missão vazia qst_blank_quest_3 não está como esperado")
    return raw.replace(old, new)


def name_quest_pt(raw: bytes) -> bytes:
    rows = f"qst_blank_quest_3|{QUEST_NAME[1]}\r\nqst_blank_quest_3_text|{QUEST_NAME[1]}\r\n"
    return raw.rstrip(b"\r\n") + b"\r\n" + rows.encode()
