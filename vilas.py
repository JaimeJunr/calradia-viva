"""Ajuda à vila pilhada: pagar madeira e carpinteiros, pôr a tropa na obra, ou os dois.

O jogo soma 1 à obra a cada 2 horas e reergue a vila quando passa de 100 (uns 8 dias e meio).
Limites (escolhas nossas, o jogo não tem nada parecido): vilas do jogador ou do reino dele; um pagamento por saque;
100 denares por dia que falta; ao menos 10 homens de pé; a tropa dobra, triplica (40 homens) ou quadruplica (60) o ritmo.
"""
from collections.abc import Callable

REG, LOCAL, SCRIPT = 72057594037927936, 1224979098644774912, 936748722493063168
GLOBAL, PARTY, PLAYER, MENU = 144115188075855872, 648518346341351424, 360287970189639680, 864691128455135232
CURRENT_TOWN, KINGDOM, CAPTIVE = GLOBAL + 341, GLOBAL + 415, GLOBAL + 411
AUTO_ENTER, LAST_REST = GLOBAL + 216, GLOBAL + 373
FIRST_VILLAGE, LAST_VILLAGE = PARTY + 92, PARTY + 202
OWNER, STATE, PROGRESS, LOOTED = 7, 35, 37, 2  # espaços do próprio jogo na vila
PAID, WORKED = 1010, 1011  # na vila
WORKING = 507  # no jogador: a vila em que a tropa trabalha (0 = nenhuma)
DONE_AT, TICKS_A_DAY, DAY_COST = 101, 12, 100
MIN_MEN, MEN_PER_STEP, MAX_EXTRA = 10, 20, 3
PAY_RELATION, PAY_PROSPERITY = 3, 15
NEG, OR, GREEN = 0x80000000, 0x40000000, 0x66DD66
TICK, HELP_MENU = "cad_village_works", "menu_cad_rebuild"
S_VILLAGE, S_PAID = 37, 38
LEFT, MANY, COST, PAY_DAYS, PAY_MANY, MEN, WORK_DAYS, WORK_MANY = (REG + n for n in range(5, 13))

TEXTS = [
    ("works_paid", "_The_carpenters_you_paid_for_are_already_at_work.", " Os carpinteiros que você pagou já estão na obra."),
    ("works_sent", "Timber_and_carpenters_are_on_their_way_to_{s37}.", "Madeira e carpinteiros estão a caminho de {s37}."),
    ("works_done", "{s37}_stands_again._The_villagers_will_not_forget_your_help.", "{s37} está de pé outra vez. Os aldeões não esquecerão a sua ajuda."),
]
MENU_TEXTS = {
    "mno_cad_rebuild": ("Help_rebuild_the_village.", "Ajudar a reerguer a vila."),
    HELP_MENU: (
        "Little_but_charred_walls_is_left_of_{s37}._The_villagers_reckon_it_will_take_{reg5}_{reg6?days:day}_to_rebuild_their_homes.{s38}",
        "De {s37} restam pouco mais que paredes queimadas. Os aldeões calculam que levarão {reg5} {reg6?dias:dia} para reerguer suas casas.{s38}"),
    "mno_cad_rebuild_pay": (
        "Send_for_timber_and_carpenters_({reg7}_denars,_{reg8}_{reg9?days:day}).",
        "Mandar vir madeira e carpinteiros ({reg7} denares, {reg8} {reg9?dias:dia} de obra)."),
    "mno_cad_rebuild_poor": (
        "I_don't_have_the_{reg7}_denars_for_timber_and_carpenters.",
        "Não tenho os {reg7} denares para a madeira e os carpinteiros."),
    "mno_cad_rebuild_work": (
        "Put_my_{reg10}_able_men_to_work_({reg11}_{reg12?days:day}).",
        "Acampar aqui e pôr meus {reg10} homens sãos na obra ({reg11} {reg12?dias:dia})."),
    "mno_cad_rebuild_few": (
        "I_need_at_least_ten_able_men_to_help_with_the_work.",
        "Preciso de ao menos dez homens sãos para ajudar na obra."),
    "mno_cad_rebuild_back": ("Go_back.", "Voltar."),
}

Ops = list[tuple[int, ...]]


def L(n: int) -> int:
    return LOCAL + n


def extra_pace(target: int, men: int) -> Ops:
    return [(2123, target, men, MEN_PER_STEP), (2112, target, 1, MAX_EXTRA + 1)]


def days(target: int, many: int, ticks: int) -> Ops:
    """Dias inteiros, para cima, e se é plural."""
    return [(2120, target, ticks, TICKS_A_DAY - 1), (2108, target, TICKS_A_DAY), (2121, many, target, 1)]


def tick_script(q: dict[str, int], count_fit: int, relation: int) -> Ops:
    """Roda a cada 2 horas, logo depois de o jogo avançar as obras."""
    village, near, pace, progress, worked, place = map(L, range(6))
    return [
        (520, place, PLAYER, WORKING),
        (4,), (32, place, 0), (2281, near, place, PARTY), (4,), (OR | 30, near, 2), (NEG | 31, CAPTIVE, 0),
        (500, PLAYER, WORKING, 0), (2133, place, 0), (3,), (3,),
        (6, village, FIRST_VILLAGE, LAST_VILLAGE),
        (4,), (541, village, STATE, LOOTED),
        (4,), (31, village, place),
        (1, count_fit, PARTY), (2133, near, REG), (30, near, MIN_MEN), *extra_pace(pace, near),
        (521, progress, village, PROGRESS), (2105, progress, pace), (501, village, PROGRESS, progress),
        (521, worked, village, WORKED), (2105, worked, 1), (501, village, WORKED, worked),
        (2119, near, worked, TICKS_A_DAY), (31, near, 0), (1, relation, village, 1), (3,),
        (5,), (521, near, village, PAID), (521, worked, village, WORKED), (2105, near, worked), (32, near, 0),
        (501, village, PAID, 0), (501, village, WORKED, 0),
        (2330, S_VILLAGE, village), (1106, q["works_done"], GREEN),
        (4,), (31, village, place), (500, PLAYER, WORKING, 0), (1030, 0, 0, 0), (3,), (3,),
        (3,),
    ]


def can_help() -> Ops:
    faction = L(0)
    return [
        (541, CURRENT_TOWN, STATE, LOOTED), (2204, faction, CURRENT_TOWN),
        (OR | 541, CURRENT_TOWN, OWNER, PLAYER), (31, faction, KINGDOM),  # num bloco 4/5 a falha não barraria a opção
    ]


def menu_opens(q: dict[str, int], count_fit: int) -> Ops:
    progress, left, half, pace = map(L, range(4))
    return [
        (521, progress, CURRENT_TOWN, PROGRESS), (2121, left, DONE_AT, progress), (2111, left, 1), *days(LEFT, MANY, left),
        (2122, COST, left, DAY_COST), (2108, COST, TICKS_A_DAY), (2123, half, left, 2), (2111, half, 1), *days(PAY_DAYS, PAY_MANY, half),
        (1, count_fit, PARTY), (2133, MEN, REG), *extra_pace(pace, MEN), (2105, pace, 1), (2105, left, pace), (2106, left, 1), (2108, left, pace),
        *days(WORK_DAYS, WORK_MANY, left),
        (2330, S_VILLAGE, CURRENT_TOWN), (2319, S_PAID),
        (4,), (541, CURRENT_TOWN, PAID, 1), (2320, S_PAID, q["works_paid"]), (3,),
    ]


def pay(q: dict[str, int], relation: int, prosperity: int, menu: int) -> Ops:
    progress, left = L(0), L(1)
    return [
        (1529, PLAYER, COST), (501, CURRENT_TOWN, PAID, 1),
        (521, progress, CURRENT_TOWN, PROGRESS), (2121, left, DONE_AT, progress), (2108, left, 2),
        (2121, progress, DONE_AT, left), (501, CURRENT_TOWN, PROGRESS, progress),
        (1, relation, CURRENT_TOWN, PAY_RELATION), (1, prosperity, CURRENT_TOWN, PAY_PROSPERITY),
        (2330, S_VILLAGE, CURRENT_TOWN), (1106, q["works_sent"], GREEN), (2060, menu),
    ]


def work() -> Ops:
    """Acampa na vila como em "Esperar aqui", só que um inimigo pode atacar."""
    return [
        (500, PLAYER, WORKING, CURRENT_TOWN), (2133, AUTO_ENTER, CURRENT_TOWN), (2133, LAST_REST, CURRENT_TOWN),
        (1031, 24 * 7, 5, 1), (2040,),
    ]


def add_help(scripts: bytes, menus: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable) -> tuple[bytes, bytes]:
    lines = scripts.split(b"\n")
    total = int(lines[1])
    names = [l.split()[0].decode() for l in lines[2::2] if l.strip()]
    fit, relation, prosperity = (SCRIPT + names.index(n) for n in
                                 ("party_count_fit_for_battle", "change_player_relation_with_center", "change_center_prosperity"))
    at = 3 + 2 * names.index("process_village_raids")
    lines[at] = insert(lines[at], 0, encode((1, SCRIPT + total)))
    lines[1] = lines[1].replace(str(total).encode(), str(total + 1).encode())
    while not lines[-1].strip():
        lines.pop()
    scripts = b"\n".join([*lines, f"{TICK} -1\r".encode(), body(tick_script(q, fit, relation)) + b"\r", b""])

    def block(ops: Ops) -> str:
        count, tokens = encode(*ops)
        return b" ".join([str(count).encode(), *tokens]).decode()

    def option(name: str, conditions: Ops, does: Ops) -> str:
        return f" {name}  {block(conditions)}  {MENU_TEXTS[name][0]}  {block(does)}  . "

    rows = menus.split(b"\n")
    count = int(rows[1])
    menu, village_menu = MENU + count, MENU + [l.split(b" ")[0] for l in rows[2::2]].index(b"menu_village")
    where = [i for i, l in enumerate(rows) if l.startswith(b"menu_village ")]
    if len(where) != 1 or rows[where[0] + 1].count(b" mno_village_wait ") != 1:
        raise SystemExit("o mod mudou: menu da vila não encontrado")
    head, options = where[0], where[0] + 1
    kept, amount, end = rows[head].rstrip().rpartition(b" ")
    rows[head] = kept + b" " + str(int(end) + 1).encode() + b"\r"
    rows[options] = rows[options].replace(b" mno_village_wait ", option("mno_cad_rebuild", can_help(), [(2060, menu)]).encode() + b" mno_village_wait ")
    gold = L(0)
    unpaid = [(541, CURRENT_TOWN, PAID, 0), (2149, gold, PLAYER)]
    choices = [
        option("mno_cad_rebuild_pay", [*unpaid, (30, gold, COST)], pay(q, relation, prosperity, menu)),
        option("mno_cad_rebuild_poor", [*unpaid, (NEG | 30, gold, COST), (2061,)], []),
        option("mno_cad_rebuild_work", [(30, MEN, MIN_MEN)], work()),
        option("mno_cad_rebuild_few", [(NEG | 30, MEN, MIN_MEN), (2061,)], []),
        option("mno_cad_rebuild_back", [], [(2060, village_menu)]),
    ]
    rows[1] = rows[1].replace(str(count).encode(), str(count + 1).encode())
    while not rows[-1].strip():
        rows.pop()
    new = [f"{HELP_MENU} 0 {MENU_TEXTS[HELP_MENU][0]} none {block(menu_opens(q, fit))} {len(choices)}\r".encode(), "".join(choices).encode() + b"\r", b""]
    return scripts, b"\n".join([*rows, *new])


def add_portuguese(raw: bytes, texts: dict[str, tuple[str, str]]) -> bytes:
    return raw.rstrip(b"\r\n") + b"\r\n" + "".join(f"{key}|{pt}\r\n" for key, (_, pt) in texts.items()).encode()
