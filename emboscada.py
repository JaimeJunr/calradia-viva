"""Emboscada na escolta de caravana e nas missões de gado: um bando da região persegue o jogador uma vez por missão.

O mercador fala de bandidos na estrada, mas o jogo não programa ataque nenhum. O encontro é o do próprio jogo:
quem é alcançado pelo bando luta ou paga a passagem (10% do ouro e das mercadorias).
Limites (escolhas nossas): 40% das missões, a mais de 4 de distância de cidade, castelo e vila; de 60% a 90% da tropa,
no máximo 60 homens; o bando desiste depois de um dia. Vencer rende metade do pagamento da missão, até 200 denares:
o teto existe porque o preço do gado do exército cobre a compra, e metade dele passaria de mil.
Uma missão por vez. A escolta por navio tem as mesmas regras, só no mar e com os bandos que têm navio; eles não têm
a conversa de cobrar passagem: o jogador luta ou foge.
"""
from collections.abc import Callable

from recados import contained
from vilas import CAPTIVE, GLOBAL, GREEN, L, NEG, OR, PARTY, PLAYER, REG, SCRIPT, Ops

TEMPLATE, TROOP, QUEST, MET = 576460752303423488, PLAYER, 504403158265495552, GLOBAL + 401
ARMY, CITY, ESCORT, VILLAGE = (QUEST + n for n in (19, 28, 29, 37))
CENTERS = (PARTY + 22, PARTY + 202)
# Bando, lugar de onde ele sai e tropa. Só os que têm a conversa de cobrar passagem.
GANGS = [(12, 235, 130), (13, 236, 131), (14, 241, 132), (15, 237, 128), (16, 238, 127)]
SEA_GANGS = [(18, 242, 129), (19, 243, 1078)]
PORT_OF, WATER, RIVER = 459, 0, 8  # porto da cidade; tipos de terreno do mapa
ROLLED, PLAN, GANG, UNTIL = 508, 509, 510, 511  # no jogador: missão sorteada, andamento, grupo e hora de desistir
WAITING, SENT, BEATEN, OVER = 1, 2, 3, 4
PAID_UNTIL, HERD_KIND, DRIVEN, SHIP = 3, 17, 7, 28  # espaços e valores do próprio jogo
CHANCE, STEPS = 40, 4  # por cento das missões; depois, 1 em 4 a cada 2 horas, para não ser sempre no mesmo ponto
AWAY, CARGO_NEAR, HOURS, SMALLEST, BIGGEST = 4, 10, 24, 3, 60
MOST_PAID = 200
ATTACK, PATROL, DEFAULT_BEHAVIOR = 4, 2, 65536
RED, BONUS = 0xFF6666, REG + 9
TICK, WON, PAY = "cad_ambush_round", "cad_ambush_won", "cad_ambush_pay"

TEXTS = [
    ("ambush_seen", "Your_scouts_spot_bandits_closing_in_on_you._They_are_after_your_cargo!",
     "Seus batedores avistam bandidos vindo em sua direção. Eles querem a carga!"),
    ("ambush_sails", "Your_lookout_spots_raiders'_sails_closing_in_on_you._They_are_after_the_cargo!",
     "Seu vigia avista velas de saqueadores vindo em sua direção. Eles querem a carga!"),
    ("ambush_paid", "For_beating_the_raiders_on_the_way_you_receive_another_{reg9}_denars.",
     "Por vencer os bandidos no caminho, você recebe mais {reg9} denares."),
]


def forget() -> Ops:
    return [(500, PLAYER, ROLLED, 0), (500, PLAYER, PLAN, 0)]


def chase(gang: int) -> Ops:
    return [(1640, gang, ATTACK), (1641, gang, PARTY), (1603, gang, DEFAULT_BEHAVIOR, 0)]


def let_go(gang: int) -> Ops:
    """O bando larga a perseguição e passa a rondar onde está."""
    return [
        (1625, 1, gang), (1640, gang, PATROL), (1643, gang, 10), (1642, gang, 1), (1603, gang, DEFAULT_BEHAVIOR, 1), (1639, gang, 100),
    ]


def watch_gang(ended: int, gang: int, x: int, now: int) -> Ops:
    """Solta o bando se a missão acabou, se ele já recebeu, se cansou ou se o jogador foi preso."""
    return [
        (4,), (540, PLAYER, PLAN, SENT), (520, gang, PLAYER, GANG), (2133, x, 0),
        (4,), (132, gang), (1609, x, gang), (OR | 33, x, 12, 17), (33, x, 18, 20), (2133, x, 1), (5,), (2133, x, 0), (3,),
        (4,), (31, x, 0), (500, PLAYER, PLAN, OVER),  # outro grupo acabou com ele, ou o número já é de outro
        (5,), (2270, now), (2133, x, ended),
        (4,), (520, gang, PLAYER, UNTIL), (30, now, gang), (2133, x, 1), (3,),
        (520, gang, PLAYER, GANG),
        (4,), (521, L(9), gang, PAID_UNTIL), (32, L(9), now), (2133, x, 1), (3,),
        (4,), (NEG | 31, CAPTIVE, 0), (2133, x, 1), (3,),
        (4,), (31, x, 1), *let_go(gang), (500, PLAYER, PLAN, OVER),
        (5,), *chase(gang), (3,), (3,),  # a cada hora o jogo mexe no rumo dos navios (adjust_sea_travellers)
        (3,),
    ]


def find_cargo(quest: int, x: int, i: int) -> Ops:
    """Missão cuja carga está com o jogador agora; -1 se nenhuma."""
    herd = [(4,), (31, x, 1)]
    for n, kind in enumerate((CITY, ARMY, VILLAGE)):
        herd += [(4,) if n == 0 else (5,), (200, kind), (2133, quest, kind)]
    return [
        (2133, quest, -1),
        (4,), (200, ESCORT), (526, i, ESCORT, 8), (32, i, 0), (132, i),
        (2281, x, i, PARTY), (NEG | 32, x, CARGO_NEAR), (2133, quest, ESCORT),
        (5,), (2133, x, 0),
        (11, i), (541, i, 0, HERD_KIND), (541, i, DRIVEN, 1), (2281, L(9), i, PARTY), (NEG | 32, L(9), CARGO_NEAR), (2133, x, 1), (3,),
        *herd, (3,), (3,), (3,),
    ]


def nearest_gang(gangs: list[tuple[int, int, int]], near: int, x: int, template: int, troop: int) -> Ops:
    pick: Ops = [(2133, near, 100000)]
    for kind, lair, men in gangs:
        pick += [(4,), (2281, x, PARTY + lair, PARTY), (NEG | 30, x, near), (2133, near, x),
                 (2133, template, TEMPLATE + kind), (2133, troop, TROOP + men), (3,)]
    return pick


def send_gang(q: dict[str, int], near: int, size: int, gang: int, now: int, x: int, sea: int) -> Ops:
    template, troop = L(7), L(8)
    return [
        (4,), (31, sea, 1), *nearest_gang(SEA_GANGS, near, x, template, troop),
        (5,), *nearest_gang(GANGS, near, x, template, troop), (3,),
        (2157, size, PARTY), (2136, x, 60, 91), (2107, size, x), (2108, size, 100), (2112, size, SMALLEST, BIGGEST + 1),
        (1103, 3), (1100, PARTY, template), (2133, gang, REG),
        (4,), (31, sea, 1), (1625, 1, PARTY), (1629, 2, 1, 5), (1626, gang, 2), (3,),
        (1617, gang), (1610, gang, troop, size), (501, gang, PAID_UNTIL, 0),
        (1606, gang, 15), (1607, gang, 15), (1639, gang, 0),
        *chase(gang),
        (2270, now), (2105, now, HOURS), (500, PLAYER, UNTIL, now), (500, PLAYER, GANG, gang), (500, PLAYER, PLAN, SENT),
        (4,), (31, sea, 1), (1106, q["ambush_sails"], RED), (5,), (1106, q["ambush_seen"], RED), (3,),
    ]


def round_ops(q: dict[str, int]) -> Ops:
    quest, rolled, ended, x, i, gang, now = map(L, range(7))
    sea = L(10)
    return [
        (520, rolled, PLAYER, ROLLED), (2133, ended, 0),
        (4,), (32, rolled, 0), (NEG | 200, rolled), (2133, ended, 1), (3,),
        *watch_gang(ended, gang, x, now),
        (4,), (31, ended, 1), *forget(), (3,),
        (31, CAPTIVE, 0), (NEG | 131, PARTY),
        *find_cargo(quest, x, i), (32, quest, 0),
        (2133, sea, 0), (1608, x, PARTY), (4,), (OR | 31, x, WATER), (31, x, RIVER), (2133, sea, 1), (3,),
        (2133, i, 0), (4,), (31, quest, ESCORT), (546, ESCORT, SHIP, 1), (2133, i, 1), (3,), (31, sea, i),
        (4,), (540, PLAYER, ROLLED, 0), (500, PLAYER, ROLLED, quest), (500, PLAYER, PLAN, OVER),
        (2136, x, 0, 100), (NEG | 30, x, CHANCE), (500, PLAYER, PLAN, WAITING), (3,),
        (540, PLAYER, ROLLED, quest), (540, PLAYER, PLAN, WAITING),
        (2133, gang, 1), (6, i, *CENTERS),
        (4,), (521, x, i, PORT_OF), (32, x, 0), (2281, x, x, PARTY), (NEG | 32, x, AWAY), (2133, gang, 0), (3,),
        (2281, x, i, PARTY), (NEG | 32, x, AWAY), (2133, gang, 0), (3,), (31, gang, 1),
        (2136, x, 0, STEPS), (31, x, 0),
        *send_gang(q, ended, rolled, gang, now, x, sea),
    ]


def won_ops() -> Ops:
    gang = L(0)
    return [(540, PLAYER, PLAN, SENT), (520, gang, PLAYER, GANG), (31, MET, gang), (500, PLAYER, PLAN, BEATEN)]


def pay_ops(q: dict[str, int], add_gold: int) -> Ops:
    quest, pay = L(0), L(1)
    return [
        (21, quest), (22, pay), (540, PLAYER, ROLLED, quest), (540, PLAYER, PLAN, BEATEN), (500, PLAYER, PLAN, OVER),
        (2108, pay, 2), (2110, pay, MOST_PAID), (32, pay, 0),
        (1, add_gold, PLAYER, pay), (2133, BONUS, pay), (1106, q["ambush_paid"], GREEN),
    ]


def pay_at_delivery(talk: bytes, pay: int, add_gold: int, insert: Callable, encode: Callable, find: Callable,
                    consequence_at: Callable) -> bytes:
    rows = talk.split(b"\n")
    for key, quest, amount in (
        ("dlga_start:close_window.43", ESCORT, L(3)), ("dlga_start:close_window.45", ESCORT, L(3)),
        ("dlga_mayor_begin:close_window", CITY, L(0)), ("dlga_mayor_begin1:close_window", CITY, L(0)),
        ("dlga_lord_start:lord_deliver_cattle_to_army_thank", ARMY, L(1)),
        ("dlga_start:village_elder_deliver_cattle_thank", VILLAGE, REG + 8),
    ):
        at = find(rows, key)
        # Logo depois do pagamento, enquanto o valor ainda está no mesmo lugar.
        rows[at] = insert(rows[at], consequence_at(rows[at]), encode((1, pay, quest, amount)), after=encode((1, add_gold, PLAYER, amount))[1])
    return b"\n".join(rows)


def add_ambush(scripts: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable, find: Callable,
               consequence_at: Callable) -> tuple[bytes, bytes]:
    rows = scripts.split(b"\n")
    while not rows[-1].strip():
        rows.pop()
    total = int(rows[1])
    names = [l.split()[0].decode() for l in rows[2::2]]
    add_gold = SCRIPT + names.index("troop_add_gold")
    new = [(TICK, contained(round_ops(q))), (WON, contained(won_ops())), (PAY, contained(pay_ops(q, add_gold)))]
    raids, victory = (3 + 2 * names.index(n) for n in ("process_village_raids", "party_give_xp_and_gold"))
    rows[raids] = insert(rows[raids], 0, encode((1, SCRIPT + total)))
    rows[victory] = insert(rows[victory], 0, encode((1, SCRIPT + total + 1)), after=encode((21, L(0)))[1])
    rows[1] = rows[1].replace(str(total).encode(), str(total + len(new)).encode())
    rows += [l for name, ops in new for l in (f"{name} -1\r".encode(), body(ops) + b"\r")]
    return b"\n".join([*rows, b""]), pay_at_delivery(talk, SCRIPT + total + 2, add_gold, insert, encode, find, consequence_at)
