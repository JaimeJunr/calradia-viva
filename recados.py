"""Recados a lordes aliados: avisar um lorde na estrada de um inimigo perto e mandar um companheiro levar uma carta.

A palavra do lorde fica guardada no grupo dele (OBJECT, STATE, UNTIL) e vale por algumas horas ou dias:
`cad_keep_word` roda logo depois da decisão normal do jogo, senão ela desfaria o pedido em seguida.

O lorde pesa o que está fazendo (`cad_lord_plan`): quanto mais importante o plano, maior a relação para largá-lo.
Números combinados com o Jaime em 26/12/2026; o jogo não tem essa conta. O cerco abandonado acaba pelo próprio jogo,
em `process_sieges`, quando quem cercava se afasta.

O socorro a um castelo cercado do reino só existe enquanto o jogador não pode nomear um chanceler, que já manda mensagens
a qualquer lorde: a carta não substitui o Diplomacy. Combinado com o Jaime em 26/12/2026.
"""
from collections.abc import Callable

REG, GLOBAL, LOCAL, SCRIPT = 72057594037927936, 144115188075855872, 1224979098644774912, 936748722493063168
PARTY, TROOP, FACTION, PLAYER = 648518346341351424, 360287970189639680, 432345564227567616, 360287970189639680
REG0, REG1 = REG, REG + 1
SPEAKER, KINGDOM, CONTEXT, MET, LEAVE = GLOBAL + 115, GLOBAL + 415, GLOBAL + 238, GLOBAL + 121, GLOBAL + 139
RETURNING, TALKER = GLOBAL + 114, GLOBAL + 152
COMPANIONS, LORDS = (TROOP + 239, TROOP + 255), (TROOP + 239, TROOP + 508)
CENTERS, KINGDOMS = (PARTY + 22, PARTY + 202), (FACTION + 15, FACTION + 21)
OBJECT, STATE, UNTIL = 992, 993, 994          # no grupo do lorde; no grupo do jogador, OBJECT é o inimigo avistado
KEPT = ((OBJECT, 995), (STATE, 1002), (UNTIL, 1003))  # no grupo do lorde: a guarda ou o socorro que um aviso interrompeu
KEPT_UNTIL = 1003
LORD, LAND, ARRIVES, ANSWER = 992, 993, 994, 995  # no companheiro que leva a carta
KIND = 1001  # no companheiro: 1 se a carta é falsa (pista.py), 2 se pede socorro a um castelo cercado
HELP = 2
LATE, WEAK, HELPS = 7, 8, 9  # respostas ao pedido de socorro
TOWNS, CASTLES = (PARTY + 22, PARTY + 44), (PARTY + 44, PARTY + 92)
WALLED = (PARTY + 22, PARTY + 92)
OWNER, BESIEGER, SPOUSE, LORD_PARTY = 7, 54, 30, 13  # espaços do jogo
AROUND = 4  # distância em que um grupo inimigo conta como parte do cerco
DAYS, MISSION, MISSION_FACTION, LETTER = 150, 151, 152, 40
ATTACK, PATROL = 10, 4
RELIEF = 21  # palavra de quem aceitou socorrer um castelo cercado
HUNT = 20  # palavra de um lorde inimigo que acreditou numa pista (pista.py)
AI_PLAN, AI_GOAL = 4, 5  # no grupo do lorde: o que ele está fazendo e onde (espaços do jogo)
BESIEGE, RAID, FOLLOW, SCREEN, RETREAT = 1, 5, 11, 12, 14
NEVER = 1000
NEED_RAID, NEED_CAMPAIGN, NEED_SIEGE = 10, 20, 40  # relação mínima, de -100 a 100
SIGHT, ATTACK_HOURS, GUARD_HOURS, MIN_FIT = 10, 8, 120, 30
NEG, OR = 0x80000000, 0x40000000
ANYONE, PLAYER_LINE, EACH_TROOP, EACH_PARTY = 4095, 69631, 81919, 77823
# Estados de conversa que já existem e os nossos, depois do último do mod (1785).
CLOSE, MEMBER_TALK, MEMBER_ASK, LORD_TALK, LORD_PRETALK, REJOIN = 6, 189, 199, 671, 223, 520
WARNED, WHOM, LORD_LIST, WHICH, LAND_LIST, READY, CONFIRM, FAREWELL = range(1900, 1908)
NAMES = ("cad_find_threat", "cad_keep_word", "cad_deliver_letter", "cad_deliver_letters", "cad_lord_plan", "cad_needs_help",
         "cad_can_relieve")

TEXTS = [
    ("warn_ask", "My_lord,_{s37}_is_close_by!_Ride_with_me_against_them!", "Milorde, {s37} está aqui perto! Cavalgue comigo contra o inimigo!"),
    ("warn_hate", "Fight_your_own_battles,_{playername}.", "Trave suas próprias batalhas, {playername}. Não arriscarei meus homens por você."),
    ("warn_weak", "They_are_too_many_for_us.", "São muitos para nós, {playername}. Seria levar meus homens à morte."),
    ("warn_yes", "Then_they_shall_have_a_battle!_To_arms!", "Então que tenham a batalha que procuram! Homens, às armas!"),
    ("let_ask", "I_need_you_to_carry_a_letter_to_a_lord_of_our_realm.", "Leve a um lorde do nosso reino uma carta com um pedido de ajuda."),
    ("let_whom", "To_whom_should_I_deliver_it?", "Às mãos de quem devo entregá-la?"),
    ("let_name", "To_{s37}.", "A {s37}."),
    ("let_which", "And_what_will_you_ask_of_{s37}?", "E o que a carta pedirá a {s37}?"),
    ("let_land", "To_come_and_guard_my_lands_in_{s37}.", "Que venha guardar minhas terras em {s37}."),
    ("let_no", "Never_mind.", "Deixe para lá."),
    ("let_ready", "I_will_find_{s37}_and_ask_for_{s36}.", "Encontrarei {s37} onde quer que esteja e pedirei proteção para {s36}. Ficarei alguns dias na estrada. Parto agora?"),
    ("let_go", "Go,_and_be_careful_on_the_road.", "Vá, e tome cuidado na estrada."),
    ("let_stay", "On_second_thought,_stay_with_me.", "Pensando bem, fique comigo por enquanto."),
    ("let_bye", "I_will_bring_you_the_answer.", "A carta chegará ao seu destino. Até a volta, {playername}."),
    ("let_yes_back", "{s37}_gave_his_word_for_{s36}.", "Até que enfim, {playername}! {s37} leu sua carta e deu a palavra de que guardaria {s36} por alguns dias."),
    ("let_no_back", "{s37}_read_your_letter_and_refused.", "Até que enfim, {playername}! {s37} leu sua carta e a devolveu. Disse que tem assuntos mais urgentes."),
    ("let_lost_back", "I_could_not_reach_{s37}.", "Até que enfim, {playername}! Procurei {s37} por toda parte, mas não consegui entregar a carta."),
]
# Em lista própria, no fim de aplicar.TEXTS, para não mudar o número dos textos que já existiam.
PLAN_TEXTS = [
    ("busy_raid", "My_men_are_raiding_{s37}._Only_for_a_good_friend_would_I_leave_it.", "Meus homens já estão saqueando {s37}, {playername}. Só por um bom amigo eu largaria isso agora."),
    ("busy_campaign", "I_ride_on_campaign_with_{s37}._Only_for_a_good_friend_would_I_leave.", "Estou em campanha ao lado de {s37}, {playername}. Só por um bom amigo eu deixaria meu posto."),
    ("busy_siege", "I_have_laid_siege_to_{s37}._Only_for_a_dear_friend_would_I_lift_it.", "Estou com o cerco de {s37} armado, {playername}. Só por um grande amigo eu o abandonaria agora."),
    ("busy_retreat", "We_are_falling_back_to_{s37}._My_men_cannot_fight_now.", "Estamos recuando para {s37}, {playername}. Meus homens não têm condições de lutar agora."),
    ("busy_fight", "I_am_already_after_another_enemy.", "Já estou no encalço de outro inimigo, {playername}. Não posso cuidar de dois ao mesmo tempo."),
    ("let_busy_back", "{s37}_read_your_letter_but_could_not_leave_his_plans.", "Até que enfim, {playername}! {s37} leu sua carta, mas tinha planos em andamento e não quis largá-los. Talvez o fizesse por um amigo mais próximo."),
]

HELP_TEXTS = [
    ("help_land", "To_come_to_the_relief_of_{s37},_which_is_under_siege.", "Que venha em socorro de {s37}, que está sob cerco."),
    ("help_ready", "I_will_find_{s37}_and_ask_him_to_relieve_{s36}.", "Encontrarei {s37} onde quer que esteja e pedirei socorro para {s36}. Queira Deus que as muralhas aguentem até lá. Parto agora?"),
    ("help_yes_back", "{s37}_marched_to_the_relief_of_{s36}.", "Até que enfim, {playername}! {s37} leu sua carta e deu a palavra de que marcharia em socorro de {s36}."),
    ("help_late_back", "The_siege_of_{s36}_was_over_when_I_found_{s37}.", "Até que enfim, {playername}! Quando achei {s37}, o cerco de {s36} já tinha acabado. A carta chegou tarde."),
    ("help_weak_back", "{s37}_had_too_few_men_to_relieve_{s36}.", "Até que enfim, {playername}! {s37} leu sua carta, mas não tem homens bastantes para romper o cerco de {s36}."),
]

Ops = list[tuple[int, ...]]


def L(n: int) -> int:
    return LOCAL + n


def contained(ops: Ops) -> Ops:
    """Fecha as operações num bloco: condição falsa solta no script interrompe também o script do jogo que o chamou."""
    return [(4,), *ops, (3,)]


def plan_ops(q: dict[str, int]) -> Ops:
    """Recebe o grupo do lorde e o alvo do pedido; devolve em reg0 a relação para largar o plano e em s38 a recusa."""
    host, asked, plan, goal, need, leader = map(L, range(6))

    def busy(relation: int, text: str) -> Ops:
        return [(2133, need, relation), (2320, 38, q[text])]

    return [
        (23, host, 1), (23, asked, 2), (521, plan, host, AI_PLAN), (521, goal, host, AI_GOAL), (2133, need, 0),
        (4,), (32, goal, 0), (132, goal), (NEG | 31, goal, asked),  # goal 0 é o jogador: já está com ele
        (4,), (OR | 31, plan, FOLLOW), (31, plan, SCREEN), (1652, leader, goal, 0), (2322, 37, leader), *busy(NEED_CAMPAIGN, "busy_campaign"),
        (5,), (31, plan, RAID), (2330, 37, goal), *busy(NEED_RAID, "busy_raid"),
        (5,), (31, plan, BESIEGE), (2330, 37, goal), *busy(NEED_SIEGE, "busy_siege"),
        (5,), (31, plan, RETREAT), (2330, 37, goal), *busy(NEVER, "busy_retreat"),
        (5,), (31, plan, ATTACK), *busy(NEVER, "busy_fight"),
        (3,), (3,),
        (2133, REG0, need),
    ]


def needs_help_ops() -> Ops:
    """Recebe um castelo ou cidade; devolve 1 se é do reino, está cercado e o jogador não pode ter chanceler."""
    center, x, castle, answer = map(L, range(4))
    return [
        (23, center, 1), (2133, answer, 1), (2133, castle, 0),
        # A mesma exigência de `dplmc_talk_appoint_chancellor`: uma cidade, ou um castelo e casamento.
        (6, x, *TOWNS), (541, x, OWNER, PLAYER), (2133, answer, 0), (3,),
        (6, x, *CASTLES), (541, x, OWNER, PLAYER), (2133, castle, 1), (3,),
        (4,), (31, castle, 1), (560, PLAYER, SPOUSE, TROOP + 239), (2133, answer, 0), (3,),
        (4,), (2204, x, center), (31, x, KINGDOM), (521, x, center, BESIEGER), (32, x, 0), (132, x), (5,), (2133, answer, 0), (3,),
        (2133, REG0, answer),
    ]


def can_relieve_ops(strength: int) -> Ops:
    """Recebe o grupo do lorde e o castelo; devolve 1 se ele e a guarnição igualam os inimigos em volta."""
    host, center, ours, foes, party, x, y = map(L, range(7))
    return [
        (23, host, 1), (23, center, 2), (2133, foes, 0),
        (1, strength, host, 0), (2133, ours, REG0), (1, strength, center, 0), (2105, ours, REG0),
        (11, party), (132, party), (541, party, 0, LORD_PARTY), (2204, x, party), (2190, y, x, KINGDOM), (NEG | 30, y, 0),
        (2281, x, party, center), (NEG | 32, x, AROUND), (1, strength, party, 0), (2105, foes, REG0), (3,),
        (4,), (30, ours, foes), (2133, REG0, 1), (5,), (2133, REG0, 0), (3,),
    ]


def scripts_ops(q: dict[str, int], sid: Callable[[str], int], mine: dict[str, int]) -> list[tuple[str, Ops]]:
    lord, host, best, party, near, x, y = map(L, range(7))
    find = [
        (23, lord, 1), (520, host, lord, 10), (2133, best, -1), (2133, near, SIGHT),
        (4,), (32, host, 0), (132, host), (11, party), (132, party), (541, party, 0, 13),
        (1694, x, party), (NEG | 30, x, 0), (2204, x, party), (2190, y, x, KINGDOM), (NEG | 30, y, 0),
        (2281, x, party, host), (NEG | 30, x, near), (2133, near, x), (2133, best, party), (3,), (3,),
        (2133, REG0, best),
    ]
    lord, host, act, goal, now, x, y, wish, target, asked, mine_, theirs = map(L, range(12))

    def at_war(other: int) -> Ops:  # a paz ou a troca de reino desfaz a palavra
        return [(2204, mine_, host), (2204, theirs, other), (2190, theirs, mine_, theirs), (NEG | 30, theirs, 0)]

    keep = [
        (23, lord, 1), (23, host, 2), (2133, act, REG0), (2133, goal, REG1),
        (2270, now),
        (4,), (NEG | 561, host, UNTIL, now), (561, host, KEPT_UNTIL, now),
        *[op for slot, kept in KEPT for op in ((521, x, host, kept), (501, host, slot, x))], (501, host, KEPT_UNTIL, 0), (3,),
        (4,), (132, host), (561, host, UNTIL, now), (521, wish, host, STATE), (521, target, host, OBJECT),
        (132, target), (1694, x, host), (4,), (33, x, *CENTERS), (521, y, x, 54), (5,), (2133, y, -1), (3,), (NEG | 30, y, 0),
        (4,), (31, wish, ATTACK), *at_war(target), (1694, x, target), (NEG | 30, x, 0), (2281, x, target, host), (NEG | 30, x, 2 * SIGHT),
        (2133, act, wish), (2133, goal, target),
        (5,), (31, wish, RELIEF), (521, y, target, BESIEGER), (32, y, 0), (132, y),
        (2204, x, host), (2204, asked, target), (31, x, asked), *at_war(y),
        (1, sid("party_count_fit_for_battle"), host), (30, REG0, MIN_FIT), (2133, act, ATTACK), (2133, goal, y),
        (5,), (31, wish, HUNT), *at_war(target), (2133, act, PATROL), (2133, goal, target),
        (5,), (31, wish, PATROL), (2204, x, host), (2204, y, target), (31, x, y),
        (1, sid("party_count_fit_for_battle"), host), (30, REG0, MIN_FIT), (2133, act, wish), (2133, goal, target), (3,), (3,),
        (2133, REG0, act), (2133, REG1, goal),
    ]
    friend, lord, host, land, x, answer, liking, asked, word = map(L, range(9))
    deliver = [
        (23, friend, 1), (520, lord, friend, LORD), (520, land, friend, LAND), (520, host, lord, 10), (2133, answer, 3),
        (4,), (NEG | 560, lord, 8, 0), (32, host, 0), (132, host), (2204, x, host), (31, x, KINGDOM), (2133, answer, 2),
        (NEG | 542, KINGDOM, 8, lord), (2133, asked, land), (2133, word, PATROL),
        (4,), (540, friend, KIND, HELP), (2133, answer, LATE), (2133, word, RELIEF), (2204, x, land), (31, x, KINGDOM),
        (521, asked, land, BESIEGER), (32, asked, 0), (132, asked), (2133, answer, 2), (3,), (NEG | 31, answer, LATE),
        (2204, x, land), (31, x, KINGDOM),
        (1, sid("troop_get_player_relation"), lord), (30, REG0, 0), (2133, liking, REG0), (2133, answer, 4),
        (1, mine["cad_lord_plan"], host, asked), (30, liking, REG0), (2133, answer, 1),
        (4,), (31, word, RELIEF), (2133, answer, WEAK), (1, mine["cad_can_relieve"], host, land), (31, REG0, 1), (2133, answer, HELPS), (3,),
        (NEG | 31, answer, WEAK),
        (2270, x), (2105, x, GUARD_HOURS), (501, host, UNTIL, x), (501, host, OBJECT, land), (501, host, STATE, word), (3,),
        (500, friend, ANSWER, answer), (500, friend, ARRIVES, 0),
    ]
    friend, now, x = map(L, range(3))
    round_ = [
        (2270, now), (6, friend, *COMPANIONS), (540, friend, MISSION, LETTER), (520, x, friend, ARRIVES), (32, x, 0),
        (30, now, x), (1, mine["cad_deliver_letter"], friend), (3,),
    ]
    return list(zip(NAMES, (find, keep, deliver, round_, plan_ops(q), needs_help_ops(), can_relieve_ops(sid("party_calculate_strength")))))


def lines(q: dict[str, int], sid: Callable[[str], int], mine: dict[str, int]) -> dict[str, list[tuple]]:
    """Falas por ponto do arquivo: (nome, quem fala, estado, condições, próximo estado, consequências)."""
    def say(text: str) -> tuple[int, ...]:
        return (2320, 38, q[text])

    x, y, owned = L(0), L(1), L(2)
    strength = sid("party_calculate_strength")
    warn = [
        ("lord_talk:cad_warned", PLAYER_LINE, LORD_TALK,
         [(31, CONTEXT, 2), (33, KINGDOM, *KINGDOMS), (31, GLOBAL + 117, KINGDOM), (NEG | 542, KINGDOM, 8, SPEAKER),
          (1, mine["cad_find_threat"], SPEAKER), (30, REG0, 0), (501, PARTY, OBJECT, REG0), (2330, 37, REG0), say("warn_ask")], WARNED, []),
        ("cad_warned:lord_pretalk", ANYONE, WARNED,
         [(1, sid("troop_get_player_relation"), SPEAKER), (NEG | 30, REG0, 0), say("warn_hate")], LORD_PRETALK, []),
        ("cad_warned:lord_pretalk.2", ANYONE, WARNED,
         [(1, sid("troop_get_player_relation"), SPEAKER), (2133, x, REG0), (521, y, PARTY, OBJECT),
          (1, mine["cad_lord_plan"], MET, y), (NEG | 30, x, REG0)], LORD_PRETALK, []),
        ("cad_warned:lord_pretalk.1", ANYONE, WARNED,
         [(1, strength, MET, 0), (2133, x, REG0), (1, strength, PARTY, 0), (2105, x, REG0),
          (521, y, PARTY, OBJECT), (1, strength, y, 0), (NEG | 30, x, REG0), say("warn_weak")], LORD_PRETALK, []),
        ("cad_warned:close_window", ANYONE, WARNED, [say("warn_yes")], CLOSE,
         [(2270, y),
          (4,), (561, MET, UNTIL, y), (NEG | 541, MET, STATE, ATTACK),  # guarda ou socorro em andamento volta a valer depois
          *[op for slot, kept in KEPT for op in ((521, x, MET, slot), (501, MET, kept, x))], (3,),
          (521, x, PARTY, OBJECT), (501, MET, OBJECT, x), (501, MET, STATE, ATTACK),
          (2270, y), (2105, y, ATTACK_HOURS), (501, MET, UNTIL, y),
          (1, sid("party_set_ai_state"), MET, ATTACK, x), (2133, LEAVE, 1)]),
    ]
    a_companion = (33, SPEAKER, *COMPANIONS)
    never_mind = lambda state, name: (name, PLAYER_LINE, state, [say("let_no")], MEMBER_TALK, [])
    letter = [
        ("member_question_2:cad_whom", PLAYER_LINE, MEMBER_ASK,
         [a_companion, (33, KINGDOM, *KINGDOMS), (1, sid("get_number_of_hero_centers"), PLAYER), (2133, owned, REG0),
          (6, x, *WALLED), (1, mine["cad_needs_help"], x), (31, REG0, 1), (2133, owned, 1), (3,), (32, owned, 0), say("let_ask")], WHOM, []),
        ("cad_whom:cad_lords", ANYONE, WHOM, [say("let_whom")], LORD_LIST, []),
        ("cad_lords:cad_which", EACH_TROOP, LORD_LIST,
         [(50, x), (33, x, *LORDS), (540, x, 2, 2), (2173, y, x), (31, y, KINGDOM), (NEG | 542, KINGDOM, 8, x), (NEG | 560, x, 8, 0),
          (520, y, x, 10), (32, y, 0), (132, y), (2322, 37, x), say("let_name")], WHICH, [(50, x), (500, SPEAKER, LORD, x), (500, SPEAKER, KIND, 0)]),
        never_mind(LORD_LIST, "cad_lords:do_member_trade"),
        ("cad_which:cad_lands", ANYONE, WHICH, [(520, x, SPEAKER, LORD), (2322, 37, x), say("let_which")], LAND_LIST, []),
        ("cad_lands:cad_ready", EACH_PARTY, LAND_LIST,
         [(50, x), (33, x, *CENTERS), (541, x, 7, PLAYER), (2330, 37, x), say("let_land")], READY, [(50, x), (500, SPEAKER, LAND, x)]),
        ("cad_lands:cad_ready.1", EACH_PARTY, LAND_LIST,
         [(50, x), (33, x, *WALLED), (1, mine["cad_needs_help"], x), (31, REG0, 1),
          (520, y, SPEAKER, LORD), (520, y, y, 10), (1694, y, y), (NEG | 31, y, x),  # quem já está lá dentro não precisa de carta
          (2330, 37, x), say("help_land")], READY, [(50, x), (500, SPEAKER, LAND, x), (500, SPEAKER, KIND, HELP)]),
        never_mind(LAND_LIST, "cad_lands:do_member_trade"),
        ("cad_ready:cad_confirm.1", ANYONE, READY,
         [(540, SPEAKER, KIND, HELP), (520, x, SPEAKER, LORD), (2322, 37, x), (520, x, SPEAKER, LAND), (2330, 36, x), say("help_ready")],
         CONFIRM, []),
        ("cad_ready:cad_confirm", ANYONE, READY,
         [(520, x, SPEAKER, LORD), (2322, 37, x), (520, x, SPEAKER, LAND), (2330, 36, x), say("let_ready")], CONFIRM, []),
        ("cad_confirm:cad_farewell", PLAYER_LINE, CONFIRM, [say("let_go")], FAREWELL, []),
        ("cad_confirm:do_member_trade", PLAYER_LINE, CONFIRM, [say("let_stay")], MEMBER_TALK, []),
        # O jogo tira 2 ou 3 de DAYS por dia; a carta chega (5 h por ponto) antes da volta mais rápida (8 h por ponto).
        ("cad_farewell:close_window", ANYONE, FAREWELL, [say("let_bye")], CLOSE,
         [(520, x, SPEAKER, LORD), (520, x, x, 10), (2133, y, 50), (4,), (32, x, 0), (132, x), (2281, y, x, PARTY), (3,),
          (2108, y, 10), (2105, y, 3), (2110, y, 12), (500, SPEAKER, DAYS, y), (500, SPEAKER, MISSION, LETTER),
          (500, SPEAKER, MISSION_FACTION, KINGDOM), (500, SPEAKER, ANSWER, 0),
          (2107, y, 5), (2270, x), (2105, y, x), (500, SPEAKER, ARRIVES, y), (1210, SPEAKER, PARTY)]),
    ]
    back = [
        ("event_triggered:cad_letter_back", ANYONE, 5,
         [(2200, TALKER), (31, TALKER, RETURNING), (540, TALKER, MISSION, LETTER),
          (4,), (560, TALKER, ARRIVES, 1), (1, mine["cad_deliver_letter"], TALKER), (3,),
          (520, x, TALKER, LORD), (2322, 37, x), (520, x, TALKER, LAND), (2330, 36, x),
          (4,), (540, TALKER, ANSWER, 1), say("let_yes_back"), (5,), (540, TALKER, ANSWER, 2), say("let_no_back"),
          (5,), (540, TALKER, ANSWER, 4), say("let_busy_back"),
          (5,), (540, TALKER, ANSWER, 5), say("tip_yes_back"), (5,), (540, TALKER, ANSWER, 6), say("tip_no_back"),
          *[op for answer, text in ((LATE, "help_late_back"), (WEAK, "help_weak_back"), (HELPS, "help_yes_back"))
            for op in ((5,), (540, TALKER, ANSWER, answer), say(text))],
          (5,), say("let_lost_back"), (3,)], REJOIN, []),
    ]
    return {"dlga_lord_talk:lord_ask_follow": warn, "dlga_member_question_2:member_intelgathering_1": letter,
            "dlga_event_triggered:companion_rejoin_response": back}


def add_messages(scripts: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable, body: Callable,
                 find: Callable) -> tuple[bytes, bytes]:
    rows = scripts.split(b"\n")
    while not rows[-1].strip():
        rows.pop()
    total = int(rows[1])
    names = [l.split()[0].decode() for l in rows[2::2]]
    mine = {name: SCRIPT + total + i for i, name in enumerate(NAMES)}

    def sid(name: str) -> int:
        return SCRIPT + names.index(name)

    ai = 3 + 2 * names.index("calculate_troop_ai")
    decision = encode((1, sid("npc_decision_checklist_party_ai"), L(0)))[1]
    rows[ai] = insert(rows[ai], 0, encode((1, mine["cad_keep_word"], L(0), L(1))), after=decision)
    raids = 3 + 2 * names.index("process_village_raids")
    rows[raids] = insert(rows[raids], 0, encode((1, mine["cad_deliver_letters"])))
    rows[1] = rows[1].replace(str(total).encode(), str(total + len(NAMES)).encode())
    rows += [l for name, ops in scripts_ops(q, sid, mine) for l in (f"{name} -1\r".encode(), body(ops) + b"\r")]

    said = talk.split(b"\n")
    eol = b"\r" if said[1].endswith(b"\r") else b""
    added = 0
    for place, new in lines(q, sid, mine).items():
        at = find(said, place)
        built = []
        for name, who, state, conds, then, acts in new:
            (nc, c), (na, a) = encode(*conds), encode(*acts)
            parts = [f"dlga_{name} {who} {state} ".encode(), b" ".join([str(nc).encode(), *c]), b"{s38} ", str(then).encode() + b" ",
                     b" ".join([str(na).encode(), *a]), b"NO_VOICEOVER " + eol]
            built.append(b" ".join(parts))
        # A volta do companheiro vem antes das outras; as demais, depois da fala vizinha.
        said[at + (0 if "event_triggered" in place else 1):at + (0 if "event_triggered" in place else 1)] = built
        added += len(built)
    count = int(said[1])
    said[1] = str(count + added).encode() + eol
    return b"\n".join([*rows, b""]), b"\n".join(said)
