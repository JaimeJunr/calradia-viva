"""Mercenários da taverna guardam uma vila do jogador por uma semana, enquanto ele não tem castelo nem cidade.

É um quebra-galho e não pode competir com o comissário do Diplomacy, que só aparece com castelo ou cidade e cria patrulhas:
um grupo por vez, até 10 homens, uma semana paga adiantado pelo preço normal da taverna, sem receber ordens no mapa.
Limites combinados com o Jaime em 26/12/2026. O grupo não é do tipo patrulha (7), para não cair nas ordens do comissário.
"""
from collections.abc import Callable

from recados import ANYONE, CLOSE, EACH_PARTY, GLOBAL, KINGDOM, KINGDOMS, L, LEAVE, NEG, PARTY, PLAYER, PLAYER_LINE, REG, REG0, SCRIPT, Ops, contained

HERE = GLOBAL + 401  # cidade da taverna ou grupo encontrado
VILLAGES, WALLED = (PARTY + 92, PARTY + 202), (PARTY + 22, PARTY + 92)
OWNER, TROOP_KIND, TROOP_COUNT = 7, 446, 447  # espaços do próprio jogo
GUARD, PLACE = 996, 997  # no grupo do jogador: a guarda e a vila dela; na guarda, GUARD repete a vila
UNTIL = 998
TEMPLATE, TEMPLATE_ID = 576460752303423488 + 45, 45
PLAYER_FACTION = 432345564227567616 + 14
MOST, WEEK, HOURS_PER_STEP = 10, 168, 3
GREEN, RED = 0x66DD66, 0xFF5555
MERCENARIES = 1445
WHERE, PLACES, TERMS, AGREE, DEAL = range(1910, 1915)
MEN, PRICE, DAYS_LEFT = REG + 10, REG + 11, REG + 12
NAMES = ("cad_guard_offer", "cad_guard_hire", "cad_guard_round")

TEXTS = [
    ("guard_ask", "I_want_you_to_guard_a_village_of_mine.", "Quero que guardem uma vila minha por uma semana."),
    ("guard_where", "Which_village?", "Serviço de guarda? Já fizemos muitos. Qual é a vila?"),
    ("guard_place", "{s37}.", "{s37}."),
    ("guard_no", "Never_mind.", "Deixem para lá."),
    ("guard_terms", "{reg10}_men,_{reg11}_denars,_one_week_in_{s37}.", "Por {reg11} denares, pagos agora, {reg10} {reg14?homens:homem} daqui {reg14?guardam:guarda} {s37} por uma semana. Depois disso, seguimos nosso caminho."),
    ("guard_deal", "Agreed._Here_is_your_pay.", "Combinado. Aqui está o pagamento."),
    ("guard_bye", "We_leave_for_{s37}.", "Partimos para {s37} agora mesmo. Nenhum bandido vai achar a vida fácil por lá."),
    ("guard_name", "Guards_of_{s37}", "Guarda de {s37}"),
    ("guard_talk", "All_quiet_near_{s37}._{reg12}_days_left.", "Estamos de olho em {s37}, {playername}. O contrato acaba em {reg12} {reg13?dias:dia}."),
    ("guard_over", "The_guards_of_{s37}_have_finished_their_contract.", "Os mercenários que guardavam {s37} cumpriram o contrato e seguiram seu caminho."),
    ("guard_lost", "The_guards_of_{s37}_were_defeated.", "Os mercenários que guardavam {s37} foram derrotados."),
]


def offer_ops(sid: Callable[[str], int]) -> Ops:
    """Devolve em reg0 quantos aceitam guardar uma vila (0 se não cabe) e em MEN e PRICE os números da proposta."""
    place, x, men, kind, gold, village, castle = map(L, range(7))
    return [
        (2133, men, 0), (2133, village, 0), (2133, castle, 0),
        (6, place, *VILLAGES), (541, place, OWNER, PLAYER), (2133, village, 1), (3,),
        (6, place, *WALLED), (541, place, OWNER, PLAYER), (2133, castle, 1), (3,),
        (2133, PRICE, 0),
        (4,), (31, village, 1), (31, castle, 0), (541, PARTY, GUARD, 0),
        (521, men, HERE, TROOP_COUNT), (2110, men, MOST), (521, kind, HERE, TROOP_KIND),
        (1, sid("game_get_join_cost"), kind), (2133, x, REG0), (2111, x, 1),
        (2149, gold, PLAYER), (2108, gold, x), (2110, men, gold), (2111, men, 0), (2122, PRICE, men, x), (3,),
        (2133, MEN, men), (2121, REG + 14, men, 1), (2133, REG0, men),
    ]


def loyal(guard: int) -> Ops:
    return [(4,), (33, KINGDOM, *KINGDOMS), (1620, guard, KINGDOM), (5,), (1620, guard, PLAYER_FACTION), (3,)]


def hire_ops(q: dict[str, int], mine: dict[str, int]) -> Ops:
    place, men, kind, left, guard, until = map(L, range(6))
    return [
        (1, mine["cad_guard_offer"]), (2133, men, REG0), (30, men, 1),
        (521, place, PARTY, PLACE), (521, kind, HERE, TROOP_KIND), (521, left, HERE, TROOP_COUNT),
        (2106, left, men), (501, HERE, TROOP_COUNT, left), (1529, PLAYER, PRICE),
        (1103, 1), (1100, HERE, TEMPLATE), (2133, guard, REG0), (1610, guard, kind, men),
        *loyal(guard),
        (2330, 37, place), (1669, guard, q["guard_name"]),
        (1625, 1, place), (1640, guard, 2), (1643, guard, 1), (1642, guard, 1), (1639, guard, 100),
        # O caminho não conta na semana paga.
        (2281, until, place, HERE), (2108, until, HOURS_PER_STEP), (2105, until, WEEK), (2270, left), (2105, until, left),
        (501, guard, 0, 0), (501, guard, GUARD, place), (501, guard, UNTIL, until), (501, PARTY, GUARD, guard),
    ]


def round_ops(q: dict[str, int], free: int) -> Ops:
    guard, place, x, now, over, stacks, i, troop = map(L, range(8))
    return [
        (521, guard, PARTY, GUARD), (32, guard, 0), (521, place, PARTY, PLACE), (2330, 37, place), (2270, now), (2133, over, 0),
        (4,), (NEG | 132, guard), (2133, over, 2),
        (5,), (NEG | 541, guard, GUARD, place), (2133, over, 2),  # o número já é de outro grupo
        (5,), (1609, x, guard), (NEG | 31, x, TEMPLATE_ID), (2133, over, 2),
        (5,), (521, x, guard, UNTIL), (30, now, x), (1680, x, guard), (NEG | 30, x, 0), (2133, over, 1), (3,),
        # Se o jogador troca de reino, a guarda continua do lado de quem pagou.
        (4,), (31, over, 0), *loyal(guard), (3,),
        (32, over, 0), (501, PARTY, GUARD, 0),
        (4,), (31, over, 1),
        # Lorde preso por eles sai livre, senão sumiria com o grupo.
        (1651, stacks, guard), (6, i, 0, stacks), (1656, troop, guard, i), (1507, troop), (1, free, troop), (3,),
        (1232, guard), (1106, q["guard_over"], GREEN),
        (5,), (1106, q["guard_lost"], RED), (3,),
    ]


def lines(q: dict[str, int], mine: dict[str, int]) -> dict[str, list[tuple]]:
    def say(text: str) -> tuple[int, ...]:
        return (2320, 38, q[text])

    x, y = L(0), L(1)
    offer = (1, mine["cad_guard_offer"])
    hire = [
        ("mercenary_tavern_talk:cad_guard_where", PLAYER_LINE, MERCENARIES, [offer, (30, REG0, 1), say("guard_ask")], WHERE, []),
        ("cad_guard_where:cad_guard_places", ANYONE, WHERE, [say("guard_where")], PLACES, []),
        ("cad_guard_places:cad_guard_terms", EACH_PARTY, PLACES,
         [(50, x), (33, x, *VILLAGES), (541, x, OWNER, PLAYER), (2330, 37, x), say("guard_place")], TERMS, [(50, x), (501, PARTY, PLACE, x)]),
        ("cad_guard_places:close_window", PLAYER_LINE, PLACES, [say("guard_no")], CLOSE, []),
        ("cad_guard_terms:cad_guard_agree", ANYONE, TERMS, [offer, (521, x, PARTY, PLACE), (2330, 37, x), say("guard_terms")], AGREE, []),
        ("cad_guard_agree:cad_guard_deal", PLAYER_LINE, AGREE, [say("guard_deal")], DEAL, []),
        ("cad_guard_agree:close_window", PLAYER_LINE, AGREE, [say("guard_no")], CLOSE, []),
        ("cad_guard_deal:close_window", ANYONE, DEAL, [(521, x, PARTY, PLACE), (2330, 37, x), say("guard_bye")], CLOSE, [(1, mine["cad_guard_hire"])]),
    ]
    met = [
        ("start:cad_guard_met", ANYONE, 0,
         [(521, x, PARTY, GUARD), (32, x, 0), (31, HERE, x), (521, y, PARTY, PLACE), (541, HERE, GUARD, y), (2330, 37, y),
          (521, DAYS_LEFT, HERE, UNTIL), (2270, y), (2106, DAYS_LEFT, y), (2105, DAYS_LEFT, 23), (2108, DAYS_LEFT, 24), (2111, DAYS_LEFT, 1),
          (2121, REG + 13, DAYS_LEFT, 1), say("guard_talk")], CLOSE, [(2133, LEAVE, 1)]),
    ]
    return {"dlga_mercenary_tavern_talk:mercenary_tavern_talk_hire.1": hire, "dlga_start:dplmc_patrol_talk": met}


def add_guards(scripts: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable,
               find: Callable) -> tuple[bytes, bytes]:
    rows = scripts.split(b"\n")
    while not rows[-1].strip():
        rows.pop()
    total = int(rows[1])
    names = [l.split()[0].decode() for l in rows[2::2]]
    mine = {name: SCRIPT + total + i for i, name in enumerate(NAMES)}

    def sid(name: str) -> int:
        return SCRIPT + names.index(name)

    raids = 3 + 2 * names.index("process_village_raids")
    rows[raids] = insert(rows[raids], 0, encode((1, mine["cad_guard_round"])))
    rows[1] = rows[1].replace(str(total).encode(), str(total + len(NAMES)).encode())
    new = zip(NAMES, (offer_ops(sid), contained(hire_ops(q, mine)), contained(round_ops(q, sid("remove_troop_from_prison")))))
    rows += [l for name, ops in new for l in (f"{name} -1\r".encode(), body(ops) + b"\r")]

    said = talk.split(b"\n")
    eol = b"\r" if said[1].endswith(b"\r") else b""
    added = 0
    for place, group in lines(q, mine).items():
        built = []
        for name, who, state, conds, then, acts in group:
            (nc, c), (na, a) = encode(*conds), encode(*acts)
            built.append(b" ".join([f"dlga_{name} {who} {state} ".encode(), b" ".join([str(nc).encode(), *c]), b"{s38} ",
                                    str(then).encode() + b" ", b" ".join([str(na).encode(), *a]), b"NO_VOICEOVER " + eol]))
        at = find(said, place) + 1
        said[at:at] = built
        added += len(built)
    said[1] = str(int(said[1]) + added).encode() + eol
    return b"\n".join([*rows, b""]), b"\n".join(said)
