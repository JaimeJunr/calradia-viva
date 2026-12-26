"""Experiência na derrota: o jogador e os heróis aprendem com os inimigos que caíram na batalha perdida.

O jogo só dá esse bônus na vitória (script party_give_xp_and_gold), de 50% a 100% do valor dos caídos, para o grupo todo.
Limite (escolha nossa): um quarto da média da vitória, e a parte dos soldados não vai para ninguém.
Divisão do próprio jogo, lida no mb_warband.exe 1.174 (função em 0x5490f0): o jogador vale 10 partes, cada herói 3 e
cada soldado 1. Conta o grupo como entrou na luta, então a derrota nunca rende mais que o pior sorteio da vitória.
A conta por inimigo, o teto e a parte do jogador na luta são os do jogo.
"""
from collections.abc import Callable

LOCAL, SCRIPT, GLOBAL, PARTY = 1224979098644774912, 936748722493063168, 144115188075855872, 648518346341351424
OUR_SHARE = GLOBAL + 374  # quanto da luta coube ao jogador, em %
BEFORE = PARTY + 9  # p_main_party_backup: o grupo como entrou na luta
FALLEN = PARTY + 18  # p_total_enemy_casualties
CAP, SHARE, OUT_OF = 40000, 3, 16  # 75% (média da vitória) x 1/4
PLAYER_PARTS, HERO_PARTS = 10, 3
NEG, YELLOW = 0x80000000, 0xE0C060
LESSON = "cad_defeat_lesson"
TEXTS = [("defeat_lesson", "There_is_a_lesson_in_defeat,_too.", "Da derrota também se tira lição.")]

Ops = list[tuple[int, ...]]


def count_parts(target: int, party: int, stacks: int, i: int, troop: int, amount: int) -> Ops:
    return [
        (2133, target, 0), (1650, stacks, party),
        (6, i, 0, stacks),
        (1652, troop, party, i), (1653, amount, party, i),
        (4,), (1507, troop), (31, i, 0), (2133, amount, PLAYER_PARTS), (5,), (1507, troop), (2133, amount, HERO_PARTS), (3,),
        (2105, target, amount),
        (3,),
    ]


def lesson_script(q: dict[str, int]) -> Ops:
    total, stacks, i, troop, amount, value, parts = (LOCAL + n for n in range(7))
    return [
        (2133, total, 0), (1650, stacks, FALLEN),
        (6, i, 0, stacks),
        (1652, troop, FALLEN, i), (NEG | 1507, troop), (1653, amount, FALLEN, i),
        (2171, value, troop), (2105, value, 10), (2107, value, value), (2108, value, 10),
        (2107, value, amount), (2105, total, value),
        (3,),
        (2107, total, OUR_SHARE), (2108, total, 100), (2110, total, CAP), (2107, total, SHARE), (2108, total, OUT_OF),
        (1617, FALLEN),  # a mesma batalha não paga duas vezes
        *count_parts(parts, BEFORE, stacks, i, troop, amount), *count_parts(value, PARTY, stacks, i, troop, amount),
        (2111, parts, value), (2111, parts, 1),
        (2122, value, total, PLAYER_PARTS), (2108, value, parts), (2107, total, HERO_PARTS), (2108, total, parts),
        (4,), (30, value, 1),
        (6, i, 0, stacks),
        (1652, troop, PARTY, i), (1507, troop),
        (4,), (31, i, 0), (1062, value, troop), (5,), (30, total, 1), (1062, total, troop), (3,),
        (3,),
        (1106, q["defeat_lesson"], YELLOW),
        (3,),
    ]


def add_lesson(scripts: bytes, menus: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable, find: Callable) -> tuple[bytes, bytes]:
    lines = scripts.split(b"\n")
    total = int(lines[1])
    lines[1] = lines[1].replace(str(total).encode(), str(total + 1).encode())
    while not lines[-1].strip():
        lines.pop()
    scripts = b"\n".join([*lines, f"{LESSON} -1\r".encode(), body(lesson_script(q)) + b"\r", b""])

    call = encode((1, SCRIPT + total))
    rows = menus.split(b"\n")
    lost = find(rows, "menu_total_defeat")
    rows[lost] = insert(rows[lost], 4, call, after=rows[lost].split()[5:9])
    allies = find(rows, "menu_join_battle")  # perder ao ajudar um aliado: o jogo só sai do encontro
    captive = [b"2133", b"2", str(GLOBAL + 321).encode(), str(864691128455135232 + 153).encode(), b"5", b"0"]
    rows[allies] = insert(rows[allies], 4, call, after=captive)
    return scripts, b"\n".join(rows)
