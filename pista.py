"""Pista ao inimigo: dizer a um lorde inimigo, na estrada ou por carta falsa, que há presa maior perto de um lugar do reino.

Ninguém sabe se é mentira ou traição até ele chegar lá: `cad_tip_battle` vê se ele atacou um lorde do reino (traição) e
`cad_tip_round`, se esperou à toa (mentira). Se havia alguém e ele não atacou, nada muda.
Números combinados com o Jaime em 26/12/2026. A relação somada à persuasão segue a conta do próprio jogo nas conversas.
Rei, marechal e quem está num cerco ou seguindo outro exército não escutam.
"""
from collections.abc import Callable

from recados import (AI_PLAN, ANSWER, ANYONE, BESIEGE, CENTERS, CLOSE, CONFIRM, EACH_PARTY, EACH_TROOP, FOLLOW, GLOBAL, HUNT, KIND,
                     KINGDOM, KINGDOMS, L, LAND, LEAVE, LORD, LORDS, MEMBER_ASK, MEMBER_TALK, NEG, OBJECT, PARTY, PATROL, PLAYER,
                     PLAYER_LINE, REG0, SCREEN, SCRIPT, SPEAKER, STATE, UNTIL, Ops, contained)
from relacoes import NUMBER, TIP_REASONS, WHY

HERE, HOMAGE = GLOBAL + 401, GLOBAL + 194
PERSUASION = (19 << 56) + 7
KING, MARSHAL, REPUTATION, CUNNING, LED_PARTY, PRISONER = 11, 8, 52, 4, 10, 8  # espaços do próprio jogo
LORD_PARTY, PEACE_UNTIL = 13, 3
ARRIVED, SEEN = 999, 1001  # no grupo do lorde
TOLD_PLACE, BELIEVED = 993, 994  # no grupo do jogador: o lugar dito na conversa e se o lorde acreditou
FOOLED = 999               # no lorde: até quando não acredita de novo
ACCUSED = 999              # no jogador: 1 quando o rei vai acusá-lo de traição
PEACE, WAIT, GRUDGE = 12, 6, 720
NEAR_PLAYER, NEAR_LORD, LETTER_REACH, AT_PLACE, IN_SIGHT = 30, 40, 60, 4, 8
ATTACKED = 631
WHERE, PLACES, TOLD, WHOM, LORD_LIST, WHICH, LAND_LIST, READY = range(1920, 1928)
RED = 0xFF5555
NAMES = ("cad_tip_listens", "cad_tip_roll", "cad_tip_go", "cad_tip_battle", "cad_tip_round", "cad_tip_letter")

TEXTS = [
    ("tip_ask", "Wait!_I_am_small_prey._I_know_where_there_is_better.", "Espere! Sou peixe pequeno. Deixe-me ir, e direi onde há presa bem maior."),
    ("tip_where", "Speak_quickly._Where?", "Fale depressa, antes que eu perca a paciência. Onde?"),
    ("tip_place", "Near_{s37}.", "Perto de {s37}."),
    ("tip_no", "Forget_it.", "Esqueça o que eu disse."),
    ("tip_believed", "If_you_lied,_I_will_remember_it.", "Perto de {s37}, então. Siga seu caminho, {playername}. Se for mentira, eu não vou me esquecer."),
    ("tip_doubted", "A_coward's_tale!_To_arms!", "Conversa de quem quer salvar a pele! Homens, às armas!"),
    ("tip_hit", "{s37}_has_attacked_{s36},_thanks_to_your_word.", "{s37} atacou {s36}, graças à pista que você deu."),
    ("tip_out", "Your_realm_has_learned_that_you_gave_up_{s36}.", "Seu reino descobriu que foi você quem entregou {s36} ao inimigo!"),
    ("tip_lie", "{s37}_found_no_one_near_{s36}._He_knows_you_lied.", "{s37} não encontrou ninguém perto de {s36} e sabe que você mentiu."),
    ("tip_letter_ask", "I_need_you_to_carry_a_false_letter_to_an_enemy_lord.", "Leve uma carta falsa para atrair um lorde inimigo."),
    ("tip_letter_whom", "A_dangerous_game._Who_is_it_for?", "É um jogo perigoso. A quem devo entregá-la?"),
    ("tip_letter_name", "To_{s37}.", "A {s37}."),
    ("tip_letter_which", "And_where_should_the_letter_send_{s37}?", "E para onde a carta deve mandar {s37}?"),
    ("tip_letter_ready", "The_letter_will_tell_{s37}_of_easy_prey_near_{s36}.", "A carta dirá a {s37} que há presa fácil perto de {s36}. Se não achar ninguém, saberá que foi enganado. Se atacar um dos nossos, será traição. Ficarei alguns dias na estrada. Parto agora?"),
    ("tip_yes_back", "{s37}_believed_the_letter_and_rode_for_{s36}.", "Até que enfim, {playername}! {s37} acreditou na carta e mandou selar os cavalos para {s36}."),
    ("tip_no_back", "{s37}_did_not_believe_the_letter.", "Até que enfim, {playername}! {s37} leu a carta, riu e a jogou no fogo. Não acreditou em uma palavra."),
    *[(f"rel_{name}", f"Reason:_{name}.", pt) for name, pt in TIP_REASONS],
]


def scripts_ops(q: dict[str, int], sid: Callable[[str], int], mine: dict[str, int]) -> list[tuple[str, Ops]]:
    relation, honor = sid("change_player_relation_with_troop"), sid("change_player_honor")
    liking = sid("troop_get_player_relation")

    def change(lord: int, amount: int, why: str) -> Ops:
        return [(500, PLAYER, WHY, NUMBER[why]), (1, relation, lord, amount)]

    lord, host, realm, x, plan, answer = map(L, range(6))
    listens = [
        (23, lord, 1), (2133, answer, 0),
        (4,), (33, KINGDOM, *KINGDOMS), (520, host, lord, LED_PARTY), (32, host, 0), (132, host), (NEG | 560, lord, PRISONER, 0),
        (2173, realm, lord), (33, realm, *KINGDOMS), (2190, x, realm, KINGDOM), (NEG | 30, x, 0),
        (NEG | 542, realm, KING, lord), (NEG | 542, realm, MARSHAL, lord), (2270, x), (NEG | 560, lord, FOOLED, x),
        (521, plan, host, AI_PLAN), (NEG | 31, plan, BESIEGE), (NEG | 31, plan, FOLLOW), (NEG | 31, plan, SCREEN),
        (2133, answer, 1), (3,),
        (2133, REG0, answer),
    ]
    lord, skill, like, x, chance = map(L, range(5))
    roll = [
        (23, lord, 1), (2170, skill, PERSUASION, PLAYER), (1, liking, lord), (2133, like, REG0),
        (4,), (32, like, 0), (2120, x, 10, skill), (2107, like, x), (2108, like, 10),
        (5,), (2121, x, 20, skill), (2107, like, x), (2108, like, 20), (3,),
        (2108, like, 2), (2122, chance, skill, 2), (2105, chance, 10), (2105, chance, like), (2112, chance, 5, 51),
        (4,), (540, lord, REPUTATION, CUNNING), (2108, chance, 2), (3,),
        (2136, x, 0, 100), (4,), (NEG | 30, x, chance), (2133, REG0, 1), (5,), (2133, REG0, 0), (3,),
    ]
    lord, place, host, x = map(L, range(4))
    go = [
        (23, lord, 1), (23, place, 2), (520, host, lord, LED_PARTY),
        (2281, x, host, place), (2108, x, 3), (2105, x, 24), (2270, L(4)), (2105, x, L(4)),
        (501, host, OBJECT, place), (501, host, STATE, HUNT), (501, host, UNTIL, x), (501, host, ARRIVED, 0), (501, host, SEEN, 0),
        (1, sid("party_set_ai_state"), host, PATROL, place),
    ]
    prey, host, now, x, lord, victim, king, like = map(L, range(8))
    battle = [
        (23, prey, 1), (23, host, 2), (30, prey, 1), (30, host, 1), (132, prey), (132, host),
        (541, host, STATE, HUNT), (2270, now), (561, host, UNTIL, now),
        (541, prey, 0, LORD_PARTY), (2204, x, prey), (31, x, KINGDOM), (521, x, host, OBJECT), (2281, x, prey, x), (NEG | 32, x, IN_SIGHT),
        (1652, lord, host, 0), (1652, victim, prey, 0), (33, lord, *LORDS), (33, victim, *LORDS),
        (501, host, STATE, 0), (2322, 37, lord), (2322, 36, victim), (1106, q["tip_hit"], RED),
        *change(lord, 3, "tip"), (1, honor, -3),
        (2136, x, 0, 3), (31, x, 0), (2322, 36, victim), (1106, q["tip_out"], RED),
        (522, king, KINGDOM, KING), (2133, like, 0), (4,), (30, king, 1), (1, liking, king), (2133, like, REG0), (3,),
        *change(victim, -20, "betray"),
        (30, king, 1), (4,), (NEG | 31, king, victim), *change(king, -10, "betray"), (3,),
        # Só o vassalo juramentado é acusado. Fica para `cad_tip_round`: aqui o jogo ainda está no meio da luta.
        (NEG | 30, like, 0), (31, HOMAGE, 1), (500, PLAYER, ACCUSED, 1),
    ]
    lord, host, now, place, x, other, y = map(L, range(7))
    round_ = [
        (4,), (540, PLAYER, ACCUSED, 1), (500, PLAYER, ACCUSED, 0), (31, HOMAGE, 1), (33, KINGDOM, *KINGDOMS),
        (1, sid("indict_lord_for_treason"), PLAYER, KINGDOM), (3,),
        (2270, now), (6, lord, *LORDS), (520, host, lord, LED_PARTY), (32, host, 0), (132, host), (541, host, STATE, HUNT),
        (1680, x, host), (NEG | 30, x, 0),
        # Com a paz ou a troca de reino, a pista é esquecida sem cobrança.
        (4,), (2204, x, host), (2190, x, x, KINGDOM), (30, x, 0), (501, host, STATE, 0), (3,), (541, host, STATE, HUNT),
        (521, place, host, OBJECT),
        (4,), (541, host, ARRIVED, 0),
        (4,), (NEG | 561, host, UNTIL, now), (501, host, STATE, 0),  # não chegou: esquece a pista
        (5,), (2281, x, host, place), (NEG | 32, x, AT_PLACE), (2120, x, now, WAIT), (501, host, ARRIVED, x),
        (2105, x, WAIT), (501, host, UNTIL, x), (3,),
        (3,),
        (541, host, STATE, HUNT), (NEG | 541, host, ARRIVED, 0),
        (11, other), (541, other, 0, LORD_PARTY), (2204, y, other), (31, y, KINGDOM), (2281, y, other, place), (NEG | 32, y, IN_SIGHT),
        (501, host, SEEN, 1), (3,),
        (521, x, host, ARRIVED), (30, now, x), (501, host, STATE, 0), (541, host, SEEN, 0),
        (2120, x, now, GRUDGE), (500, lord, FOOLED, x), (2322, 37, lord), (2330, 36, place), (1106, q["tip_lie"], RED),
        *change(lord, -5, "trick"), (1, honor, -1), (3,),
    ]
    friend, lord, place, host = map(L, range(4))
    letter = [
        (23, friend, 1), (540, friend, KIND, 1), (500, friend, KIND, 0), (520, lord, friend, LORD), (520, place, friend, LAND),
        (520, host, lord, LED_PARTY), (32, host, 0), (132, host), (NEG | 560, lord, PRISONER, 0), (500, friend, ANSWER, 6),
        (1, mine["cad_tip_listens"], lord), (31, REG0, 1), (1, mine["cad_tip_roll"], lord), (31, REG0, 1),
        (500, friend, ANSWER, 5), (1, mine["cad_tip_go"], lord, place),
    ]
    return list(zip(NAMES, (listens, roll, go, contained(battle), round_, contained(letter))))


def lines(q: dict[str, int], mine: dict[str, int]) -> dict[str, list[tuple]]:
    def say(text: str) -> tuple[int, ...]:
        return (2320, 38, q[text])

    x, y, found = L(0), L(1), L(2)

    def ours_near(center: int, reach: int) -> Ops:
        return [(2204, y, x), (31, y, KINGDOM), (2281, y, x, center), (NEG | 32, y, reach)]

    road = [
        ("party_encounter_lord_hostile_attacker_2:cad_tip_where", PLAYER_LINE, ATTACKED,
         [(33, SPEAKER, *LORDS), (1, mine["cad_tip_listens"], SPEAKER), (31, REG0, 1), (2133, found, 0),
          (6, x, *CENTERS), *ours_near(PARTY, NEAR_PLAYER), (2133, found, 1), (3,), (31, found, 1), say("tip_ask")], WHERE, []),
        ("cad_tip_where:cad_tip_places", ANYONE, WHERE, [say("tip_where")], PLACES, []),
        ("cad_tip_places:cad_tip_told", EACH_PARTY, PLACES,
         [(50, x), (33, x, *CENTERS), *ours_near(PARTY, NEAR_PLAYER), (2330, 37, x), say("tip_place")], TOLD,
         [(50, x), (501, PARTY, TOLD_PLACE, x), (1, mine["cad_tip_roll"], SPEAKER), (501, PARTY, BELIEVED, REG0)]),
        ("cad_tip_places:close_window", PLAYER_LINE, PLACES, [say("tip_no")], CLOSE, []),
        ("cad_tip_told:close_window", ANYONE, TOLD, [(541, PARTY, BELIEVED, 1), (521, x, PARTY, TOLD_PLACE), (2330, 37, x), say("tip_believed")], CLOSE,
         [(521, x, PARTY, TOLD_PLACE), (1, mine["cad_tip_go"], SPEAKER, x), (2270, y), (2105, y, PEACE), (501, HERE, PEACE_UNTIL, y),
          (1644, HERE, PEACE), (2133, LEAVE, 1)]),
        ("cad_tip_told:close_window.1", ANYONE, TOLD, [say("tip_doubted")], CLOSE, []),
    ]
    letter = [
        ("member_question_2:cad_tip_whom", PLAYER_LINE, MEMBER_ASK,
         [(33, SPEAKER, PLAYER + 239, PLAYER + 255), (33, KINGDOM, *KINGDOMS), say("tip_letter_ask")], WHOM, []),
        ("cad_tip_whom:cad_tip_lords", ANYONE, WHOM, [say("tip_letter_whom")], LORD_LIST, []),
        ("cad_tip_lords:cad_tip_which", EACH_TROOP, LORD_LIST,
         [(50, x), (33, x, *LORDS), (540, x, 2, 2), (1, mine["cad_tip_listens"], x), (31, REG0, 1), (520, y, x, LED_PARTY),
          (2281, y, y, PARTY), (NEG | 32, y, LETTER_REACH), (2322, 37, x), say("tip_letter_name")], WHICH, [(50, x), (500, SPEAKER, LORD, x)]),
        ("cad_tip_lords:do_member_trade", PLAYER_LINE, LORD_LIST, [say("tip_no")], MEMBER_TALK, []),
        ("cad_tip_which:cad_tip_lands", ANYONE, WHICH, [(520, x, SPEAKER, LORD), (2322, 37, x), say("tip_letter_which")], LAND_LIST, []),
        ("cad_tip_lands:cad_tip_ready", EACH_PARTY, LAND_LIST,
         [(50, x), (33, x, *CENTERS), (520, found, SPEAKER, LORD), (520, found, found, LED_PARTY), (32, found, 0), (132, found),
          *ours_near(found, NEAR_LORD), (2330, 37, x), say("tip_place")], READY, [(50, x), (500, SPEAKER, LAND, x), (500, SPEAKER, KIND, 1)]),
        ("cad_tip_lands:do_member_trade", PLAYER_LINE, LAND_LIST, [say("tip_no")], MEMBER_TALK, []),
        ("cad_tip_ready:cad_confirm", ANYONE, READY,
         [(520, x, SPEAKER, LORD), (2322, 37, x), (520, x, SPEAKER, LAND), (2330, 36, x), say("tip_letter_ready")], CONFIRM, []),
    ]
    return {"dlga_party_encounter_lord_hostile_attacker_2:party_encounter_offer_dont_fight": road, "dlga_member_question_2:cad_whom": letter}


def add_tips(scripts: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable,
             find: Callable) -> tuple[bytes, bytes]:
    rows = scripts.split(b"\n")
    while not rows[-1].strip():
        rows.pop()
    total = int(rows[1])
    names = [l.split()[0].decode() for l in rows[2::2]]
    mine = {name: SCRIPT + total + i for i, name in enumerate(NAMES)}

    def hook(script: str, *op: int, after: list[bytes] | None = None) -> None:
        at = 3 + 2 * names.index(script)
        rows[at] = insert(rows[at], 0, encode(op), after=after)

    hook("process_village_raids", 1, mine["cad_tip_round"])
    hook("cad_deliver_letter", 1, mine["cad_tip_letter"], L(0))
    hook("game_event_simulate_battle", 1, mine["cad_tip_battle"], L(0), L(1), after=encode((22, L(1)))[1])
    rows[1] = rows[1].replace(str(total).encode(), str(total + len(NAMES)).encode())
    ops = scripts_ops(q, lambda name: SCRIPT + names.index(name), mine)
    rows += [l for name, new in ops for l in (f"{name} -1\r".encode(), body(new) + b"\r")]

    said = talk.split(b"\n")
    eol = b"\r" if said[1].endswith(b"\r") else b""
    for place, group in lines(q, mine).items():
        built = []
        for name, who, state, conds, then, acts in group:
            (nc, c), (na, a) = encode(*conds), encode(*acts)
            built.append(b" ".join([f"dlga_{name} {who} {state} ".encode(), b" ".join([str(nc).encode(), *c]), b"{s38} ",
                                    str(then).encode() + b" ", b" ".join([str(na).encode(), *a]), b"NO_VOICEOVER " + eol]))
        at = find(said, place) + 1
        said[at:at] = built
        said[1] = str(int(said[1]) + len(built)).encode() + eol
    return b"\n".join([*rows, b""]), b"\n".join(said)
