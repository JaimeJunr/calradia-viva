"""Missões de gado: a tropa conduz o rebanho atrás do jogador, e as três missões pagam melhor.

No jogo, o rebanho foge do jogador e tem de ser empurrado. O comportamento 10 (seguir) já existe nele.
Preço de compra, lido em `game_get_item_buy_price_factor`: 160 denares por cabeça mais o ágio, uns 208 numa vila
com mercado normal e sem perícia de comércio.
Limites (escolhas nossas): um homem são para cada 5 cabeças; exército 300 denares por cabeça (o jogo dá 100);
vila 100 por cabeça e 3 de relação a mais (o jogo não dá dinheiro); viagem entre cidades, o dobro.
A experiência das três fica igual à do jogo.
"""
import re
from collections.abc import Callable

from vilas import GLOBAL, GREEN, L, LOCAL, NEG, PARTY, PLAYER, REG, SCRIPT, Ops

HERD, CURRENT_TOWN, QUEST = GLOBAL + 401, GLOBAL + 341, 504403158265495552
CATTLE = PLAYER + 24
ARMY_QUEST, ROAD_QUEST, VILLAGE_QUEST = QUEST + 19, QUEST + 28, QUEST + 37
DRIVEN, HEADS = 7, 10  # espaços do próprio jogo: rebanho conduzido e cabeças pedidas
FOLLOW = 10
HEADS_PER_MAN = 5
ARMY_PAY, VILLAGE_PAY, VILLAGE_RELATION = 300, 100, 8
S_VILLAGE = 37
MEN, NEEDED, MANY, PAID = REG + 5, REG + 6, REG + 7, REG + 8

TEXTS = [
    ("herd_follows", "Your_men_gather_the_herd_and_drive_it_along_behind_you.", "Seus homens cercam o rebanho e o tocam atrás de você."),
    ("herd_army_offer", "The_quartermaster_pays_{reg8}_denars_for_each_head_of_cattle.", "O intendente paga {reg8} denares por cabeça de gado."),
    ("herd_village_offer", "The_villagers_can_scrape_together_{reg8}_denars_for_each_head_of_cattle.",
     "Os aldeões conseguem juntar {reg8} denares por cabeça de gado."),
    ("herd_village_paid", "The_villagers_of_{s37}_gathered_what_they_had_to_help_with_the_cost:_{reg8}_denars.",
     "Os aldeões de {s37} juntaram o que tinham para ajudar no custo: {reg8} denares."),
]
MENU_TEXTS = {
    "mno_cad_herd_follow": ("Have_my_men_drive_the_herd_behind_us.", "Mandar meus homens tocarem o gado atrás de nós."),
    "mno_cad_herd_few": (
        "I_need_at_least_{reg6}_able_{reg7?men:man}_to_drive_this_herd.",
        "Preciso de ao menos {reg6} {reg7?homens sãos:homem são} para tocar este rebanho."),
}


def herd_met(count_fit: int) -> Ops:
    return [
        (1, count_fit, PARTY), (2133, MEN, REG),
        (1631, NEEDED, HERD, CATTLE), (2105, NEEDED, HEADS_PER_MAN - 1), (2108, NEEDED, HEADS_PER_MAN), (2111, NEEDED, 1),
        (2121, MANY, NEEDED, 1),
    ]


def follow(q: dict[str, int]) -> Ops:
    return [(501, HERD, DRIVEN, 1), (1640, HERD, FOLLOW), (1641, HERD, PARTY), (1106, q["herd_follows"], GREEN), (2040,)]


def swap(line: bytes, old: tuple[int, ...], new: tuple[int, ...]) -> bytes:
    """Troca uma operação por outra do mesmo tamanho; a contagem do bloco não muda."""
    was, now = ([str(x).encode() for x in (op[0], len(op) - 1, *op[1:])] for op in (old, new))
    out, hits = re.subn(rb"(?<!\S)" + rb" +".join(was) + rb"(?!\S)", b" ".join(now), line)
    if hits != 1 or len(old) != len(new):
        raise SystemExit(f"o mod mudou: {hits} ocorrências de {old} em {line[:60]!r}")
    return out


def pay_better(talk: bytes, q: dict[str, int], relation: int, add_gold: int, insert: Callable, encode: Callable, find: Callable,
               consequence_at: Callable) -> bytes:
    lines = talk.split(b"\n")
    for key in ("dlga_mayor_begin:close_window", "dlga_mayor_begin1:close_window"):
        at = find(lines, key)
        lines[at] = swap(lines[at], (2123, L(1), L(0), 3), (2123, L(1), L(0), 6))

    at = find(lines, "dlga_lord_start:lord_deliver_cattle_to_army_thank")
    lines[at] = swap(lines[at], (2122, L(1), L(0), 100), (2122, L(1), L(0), ARMY_PAY))
    lines[at] = swap(lines[at], (2108, L(1), 5), (2108, L(1), ARMY_PAY // 20))

    at = find(lines, "dlga_start:village_elder_deliver_cattle_thank")
    lines[at] = swap(lines[at], (1, relation, CURRENT_TOWN, 5), (1, relation, CURRENT_TOWN, VILLAGE_RELATION))
    lines[at] = insert(lines[at], consequence_at(lines[at]), encode(
        (526, PAID, VILLAGE_QUEST, HEADS), (2107, PAID, VILLAGE_PAY), (1, add_gold, PLAYER, PAID),
        (2330, S_VILLAGE, CURRENT_TOWN), (1106, q["herd_village_paid"], GREEN),
    ), after=[b"1064", b"1", b"400"])

    for key, pay, text in (("dlga_lord_start:lord_mission_told_deliver_cattle_to_army", ARMY_PAY, "herd_army_offer"),
                           ("dlga_village_elder_tell_mission:village_elder_tell_deliver_cattle_mission", VILLAGE_PAY, "herd_village_offer")):
        at = find(lines, key)
        lines[at] = insert(lines[at], consequence_at(lines[at]), encode((2133, PAID, pay), (1106, q[text])))
    return b"\n".join(lines)


def add_herding(scripts: bytes, menus: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable, find: Callable,
                consequence_at: Callable) -> tuple[bytes, bytes, bytes]:
    lines = scripts.split(b"\n")
    names = [l.split()[0].decode() for l in lines[2::2] if l.strip()]
    fit, relation, add_gold = (SCRIPT + names.index(n) for n in
                               ("party_count_fit_for_battle", "change_player_relation_with_center", "troop_add_gold"))
    at = 3 + 2 * names.index("get_quest")
    # 50/20 é só da missão do rebanho; a da caravana usa 25/20.
    reward = LOCAL + 31
    lines[at] = swap(lines[at], (2107, reward, 50), (2107, reward, 100))

    def block(ops: Ops) -> str:
        count, tokens = encode(*ops)
        return b" ".join([str(count).encode(), *tokens]).decode()

    def option(name: str, conditions: Ops, does: Ops) -> str:
        return f" {name}  {block(conditions)}  {MENU_TEXTS[name][0]}  {block(does)}  . "

    rows = menus.split(b"\n")
    head = find(rows, "menu_cattle_herd")
    if rows[head + 1].count(b" mno_cattle_drive_away ") != 1:
        raise SystemExit("o mod mudou: menu do rebanho não encontrado")
    rows[head] = insert(rows[head], 4, encode(*herd_met(fit)))
    kept, _, end = rows[head].rstrip().rpartition(b" ")
    rows[head] = kept + b" " + str(int(end) + 2).encode() + b"\r"
    choices = option("mno_cad_herd_follow", [(30, MEN, NEEDED)], follow(q)) + option("mno_cad_herd_few", [(NEG | 30, MEN, NEEDED), (2061,)], [])
    rows[head + 1] = rows[head + 1].replace(b" mno_cattle_drive_away ", choices.encode() + b" mno_cattle_drive_away ")
    talk = pay_better(talk, q, relation, add_gold, insert, encode, find, consequence_at)
    return b"\n".join(lines), b"\n".join(rows), talk
