"""Comparação do item sob o mouse com o que o jogador usa (texto colorido na descrição do item).

O jogo chama game_get_item_extra_text para cada item mostrado; aqui entra o caso que o mod não trata.
"""
REG, LOCAL, SCRIPT = 72057594037927936, 1224979098644774912, 936748722493063168
PLAYER = 360287970189639680
R0, COLOR, FIRST = REG, REG + 63, REG + 64  # reg63, reg64 e s37 estão livres no mod
OUT, NAME_OF = 37, 38  # o mod usa s38 num só ponto e gasta o valor na hora
# Posição 502 do jogador: quem está com o inventário aberto (0 = o próprio jogador). Livre no mod, como a 501.
SLOT_OWNER, TALK_TROOP = 502, 144115188075855987
GREEN, RED, MIXED = 0x66DD66, 0xFF6666, 0xFFEEDD
NEG, OR = 0x80000000, 0x40000000

EQ, GT, GE, BETWEEN = 31, 32, 30, 33
TRY, ELSE, END, FOR_BACK = 4, 5, 3, 7
ASSIGN, ADD, MOD, MAX, SUB3, ADD3 = 2133, 2105, 2109, 2111, 2121, 2120
PARAM, CALL, TYPE, SLOT, SLOT_MOD = 23, 1, 1570, 1541, 1542
NAME, STORE, TROOP_NAME = 2325, 2320, 2322
SET_SLOT, GET_SLOT = 500, 520
HEAD_ARMOR, BODY_ARMOR, LEG_ARMOR = 2703, 2704, 2705
LENGTH, SPEED, THRUST, SWING = 2707, 2708, 2718, 2720

# Bônus por qualidade. Armadura: por parte protegida. Arma: (dano, velocidade), os mesmos números que o mod usa.
ARMOR_BONUS = {1: -4, 2: -3, 5: -2, 7: -1, 21: -3, 22: -2, 24: 1, 25: 2, 26: 3, 27: 4, 29: 6}
WEAPON_BONUS = {1: (-5, 0), 2: (-3, 0), 3: (-3, -3), 4: (-1, 0), 13: (3, 3), 14: (4, 0), 17: (5, 1), 18: (2, -2), 19: (3, -3)}

TEXTS = [
    ("cmp_out", "{s37}", "{s37}"),
    ("cmp_armor_up", "Protects_better_than_yours_(+{reg64})", "Protege mais que o seu (+{reg64})"),
    ("cmp_armor_down", "Protects_less_than_yours_({reg64})", "Protege menos que o seu ({reg64})"),
    ("cmp_up", "Better_than_yours", "Melhor que o seu"),
    ("cmp_down", "Worse_than_yours", "Pior que o seu"),
    ("cmp_vs", "Compared_to_your_{s37}:", "Comparado a {s37}:"),
    ("cmp_damage", "{s37}_damage_{reg64?+:}{reg0}", "{s37} dano {reg64?+:}{reg0}"),
    ("cmp_speed", "{s37}_speed_{reg64?+:}{reg0}", "{s37} velocidade {reg64?+:}{reg0}"),
    ("cmp_armor_up_of", "Protects_better_than_{s38}'s_(+{reg64})", "Protege mais que o de {s38} (+{reg64})"),
    ("cmp_armor_down_of", "Protects_less_than_{s38}'s_({reg64})", "Protege menos que o de {s38} ({reg64})"),
    ("cmp_up_of", "Better_than_{s38}'s", "Melhor que o de {s38}"),
    ("cmp_down_of", "Worse_than_{s38}'s", "Pior que o de {s38}"),
    ("cmp_vs_of", "Compared_to_{s38}'s_{s37}:", "Comparado a {s37} de {s38}:"),
    ("cmp_length", "{s37}_reach_{reg64?+:}{reg0}", "{s37} alcance {reg64?+:}{reg0}"),
]


# (fala que abre o inventário de outro, fala que vem depois que ele fecha)
OTHER_INVENTORY = [
    ("dlga_member_trade:do_member_trade", "dlga_do_member_trade:member_talk"),
    ("dlga_member_review_castellan_equipment:member_castellan_pretalk", "dlga_member_castellan_pretalk:member_castellan_talk"),
    ("dlga_supported_pretender_equip:supported_pretender_pretalk", "dlga_supported_pretender_pretalk:supported_pretender_talk"),
    ("dlga_lord_talk_equipment:lord_talk_equipment_1", "dlga_lord_talk_equipment_1:lord_pretalk"),
    ("dlga_spouse_talk_equipment:spouse_talk_equipment_1", "dlga_spouse_talk_equipment_1:spouse_talk"),
]
OWNER_OPENS = (SET_SLOT, PLAYER, SLOT_OWNER, TALK_TROOP)
OWNER_CLOSES = (SET_SLOT, PLAYER, SLOT_OWNER, 0)


def L(n: int) -> int:
    return LOCAL + n


def body(items: list[tuple[int, ...]]) -> bytes:
    flat = [str(x) for op, *args in items for x in (op, len(args), *args)]
    return (f" {len(items)} " + " ".join(flat) + " ").encode()


def protection_script() -> list[tuple[int, ...]]:
    """(item, qualidade) -> reg0: proteção somada de cabeça, corpo e pernas."""
    item, imod, bonus, total, part = map(L, range(5))
    out = [(PARAM, item, 1), (PARAM, imod, 2), (ASSIGN, bonus, 0), (ASSIGN, total, 0), (TRY,)]
    for i, (quality, value) in enumerate(ARMOR_BONUS.items()):
        out += ([(ELSE,)] if i else []) + [(EQ, imod, quality), (ASSIGN, bonus, value)]
    out += [(END,)]
    for op in (HEAD_ARMOR, BODY_ARMOR, LEG_ARMOR):
        out += [(op, part, item), (TRY,), (GT, part, 0), (ADD, part, bonus), (MAX, part, 0), (ADD, total, part), (END,)]
    return out + [(ASSIGN, R0, total)]


def weapon_script() -> list[tuple[int, ...]]:
    """(item, qualidade) -> reg0: maior dano; reg64: velocidade."""
    item, imod, damage, thrust, speed = map(L, range(5))
    out = [(PARAM, item, 1), (PARAM, imod, 2), (SWING, damage, item), (THRUST, thrust, item),
           (MOD, damage, 256), (MOD, thrust, 256), (MAX, damage, thrust), (SPEED, speed, item), (TRY,)]
    for i, (quality, (d, s)) in enumerate(WEAPON_BONUS.items()):
        out += ([(ELSE,)] if i else []) + [(EQ, imod, quality), (ADD, damage, d), (ADD, speed, s)]
    return out + [(END,), (ASSIGN, R0, damage), (ASSIGN, FIRST, speed)]


def compare_script(q: dict[str, int], protection: int, weapon: int, mod_score: int) -> list[tuple[int, ...]]:
    """(item, qualidade) -> s37 com o texto e reg63 com a cor; reg63 = 0 quando não há o que mostrar."""
    item, imod, kind, slot, own, own_mod, mine, diff, ups, downs, i, k, speed, keep = map(L, range(14))
    who = L(15)
    out = [(ASSIGN, keep, R0), (PARAM, item, 1), (PARAM, imod, 2), (ASSIGN, COLOR, 0), (TYPE, kind, item),
           # Só vale para quem está na conversa atual; qualquer outra coisa cai no jogador.
           (GET_SLOT, who, PLAYER, SLOT_OWNER), (TRY,), (NEG | EQ, who, TALK_TROOP), (ASSIGN, who, 0), (END,),
           (TRY,), (GT, who, 0), (TROOP_NAME, NAME_OF, who), (END,), (TRY,)]

    # Elmo, corpo, botas e luvas: 12 a 15, nas posições 4 a 7. Posição vazia vale zero de proteção.
    out += [(BETWEEN, kind, 12, 16), (SUB3, slot, kind, 8), (SLOT, own, who, slot), (SLOT_MOD, own_mod, who, slot),
            (ASSIGN, mine, 0), (TRY,), (GE, own, 0), (CALL, protection, own, own_mod), (ASSIGN, mine, R0), (END,),
            (CALL, protection, item, imod), (SUB3, FIRST, R0, mine),
            (TRY,), (GT, FIRST, 0), *choose(who, q, "cmp_armor_up"), (ASSIGN, COLOR, GREEN),
            (ELSE,), (NEG | GE, FIRST, 0), *choose(who, q, "cmp_armor_down"), (ASSIGN, COLOR, RED), (END,)]

    # Cavalo (1, posição 8) e escudo (7, uma das quatro primeiras): nota que o mod usa para equipar sozinho.
    out += [(ELSE,), (OR | EQ, kind, 1), (EQ, kind, 7), (ASSIGN, own, -1),
            (TRY,), (EQ, kind, 1), (SLOT, own, who, 8), (SLOT_MOD, own_mod, who, 8),
            (ELSE,), *find_same_kind(who, own, own_mod, kind, i, k), (END,),
            (GE, own, 0), (CALL, mod_score, own, own_mod), (ASSIGN, mine, R0),
            (CALL, mod_score, item, imod), (SUB3, diff, R0, mine),
            (TRY,), (GT, diff, 0), *choose(who, q, "cmp_up"), (ASSIGN, COLOR, GREEN),
            (ELSE,), (NEG | GE, diff, 0), *choose(who, q, "cmp_down"), (ASSIGN, COLOR, RED), (END,)]

    # Armas de mão (2 a 4), arco (8) e besta (9): só contra arma do mesmo tipo em uso.
    out += [(ELSE,), (OR | BETWEEN, kind, 2, 5), (BETWEEN, kind, 8, 10), (ASSIGN, own, -1),
            *find_same_kind(who, own, own_mod, kind, i, k), (GE, own, 0),
            (NAME, OUT, own), *choose(who, q, "cmp_vs"), (ASSIGN, ups, 0), (ASSIGN, downs, 0),
            (CALL, weapon, own, own_mod), (ASSIGN, mine, R0), (ASSIGN, speed, FIRST), (CALL, weapon, item, imod),
            (SUB3, diff, R0, mine), (SUB3, speed, FIRST, speed)]
    out += stat(diff, ups, downs, q["cmp_damage"]) + stat(speed, ups, downs, q["cmp_speed"])
    out += [(TRY,), (NEG | BETWEEN, kind, 8, 10), (LENGTH, diff, item), (LENGTH, mine, own), (SUB3, diff, diff, mine),
            *stat(diff, ups, downs, q["cmp_length"]), (END,),
            (TRY,), (GT, ups, 0), (GT, downs, 0), (ASSIGN, COLOR, MIXED),
            (ELSE,), (GT, ups, 0), (ASSIGN, COLOR, GREEN),
            (ELSE,), (GT, downs, 0), (ASSIGN, COLOR, RED), (END,)]
    return out + [(END,), (ASSIGN, R0, keep)]


def choose(who: int, q: dict[str, int], text: str) -> list[tuple[int, ...]]:
    return [(TRY,), (GT, who, 0), (STORE, OUT, q[text + "_of"]), (ELSE,), (STORE, OUT, q[text]), (END,)]


def find_same_kind(who: int, own: int, own_mod: int, kind: int, i: int, k: int) -> list[tuple[int, ...]]:
    """De trás para a frente: fica com a primeira posição de arma que tem o mesmo tipo."""
    found = own_mod  # reaproveitado só depois de confirmado o tipo
    return [(FOR_BACK, i, 0, 4), (SLOT, k, who, i), (GE, k, 0), (TYPE, L(14), k), (EQ, L(14), kind),
            (ASSIGN, own, k), (SLOT_MOD, found, who, i), (END,)]


def stat(diff: int, ups: int, downs: int, text: int) -> list[tuple[int, ...]]:
    return [(TRY,), (NEG | EQ, diff, 0), (ASSIGN, FIRST, 0), (ASSIGN, R0, diff),
            (TRY,), (GT, diff, 0), (ASSIGN, FIRST, 1), (ADD, ups, 1), (ELSE,), (ADD, downs, 1), (END,),
            (STORE, OUT, text), (END,)]


def add_comparison(raw: bytes, q: dict[str, int]) -> bytes:
    lines = raw.split(b"\n")
    total = int(lines[1])
    names = [l.split()[0].decode() for l in lines[2::2] if l.strip()]
    if len(names) != total:
        raise SystemExit(f"scripts: declarados {total}, lidos {len(names)}")
    at = 3 + 2 * names.index("game_get_item_extra_text")
    tokens = lines[at].split()
    if tokens[-2:] != [b"3", b"0"]:
        raise SystemExit(f"game_get_item_extra_text não termina como esperado: {tokens[-4:]}")
    protection, weapon, compare = (SCRIPT + total + i for i in range(3))
    hook = [(ELSE,), (EQ, L(1), 0), (CALL, compare, L(0), L(2)), (GT, COLOR, 0), (60, q["cmp_out"]), (2075, COLOR)]
    flat = body(hook).split()[1:]
    lines[at] = b" " + b" ".join([str(int(tokens[0]) + len(hook)).encode(), *tokens[1:-2], *flat, b"3", b"0"]) + b" \r"
    new = [("cad_item_protection", protection_script()), ("cad_weapon_stats", weapon_script()),
           ("cad_compare_item", compare_script(q, protection, weapon, SCRIPT + names.index("dplmc_get_item_score_with_imod")))]
    tail = [l for name, items in new for l in (f"{name} -1\r".encode(), body(items) + b"\r")]
    lines[1] = lines[1].replace(str(total).encode(), str(total + len(new)).encode())
    while not lines[-1].strip():
        lines.pop()
    return b"\n".join([*lines, *tail, b""])
