"""Memória das relações: cada mudança de relação com um nobre fica anotada na página dele, com a data e o motivo.

Quem muda a relação guarda antes o número do motivo em WHY, no jogador; o script central lê, apaga e anota.
Mudança sem motivo conhecido (por exemplo, de gatilhos que não alteramos) é anotada assim mesmo, sem inventar causa.
"""
import re
from collections.abc import Callable

REG, LOCAL, SCRIPT = 72057594037927936, 1224979098644774912, 936748722493063168
TROOP = PLAYER = 360287970189639680
WHY = 503           # espaço do jogador que nenhum arquivo do mod usa (26/12/2026)
# As anotações dividem o rodízio dos boatos do próprio jogo (espaço 45, linhas 4 a 15); a linha 3 é a de política.
TURN, FIRST, LAST = 45, 4, 15
NOBLES = (TROOP + 239, TROOP + 508)
CHANGERS = ("change_player_relation_with_troop", "troop_change_relation_with_troop")

# nome, texto em português, falas e menus (expressão regular sobre o nome da linha)
REASONS = [
    ("absent", "Faltei aos jogos de um nobre.", r"dlga_lord_start:lord_talk\.2 "),
    ("feast", "Estive nos jogos ou no banquete de um nobre.", r"(dlga_lord_start:lord_talk\.[3457] |dlga_start:close_window\.18 )"),
    ("deeds", "Foi pelo que se conta dos meus feitos.", r"(dlga_lord_start:lord_start |hostile_attacker)"),
    ("refused", "Recusei um pedido.", r"(mission_rejected|rejected_rudely|commander_rejected|lady_3_rejected|mno_faction_reject|requests_recruitment_refuse)"),
    ("accepted", "Aceitei um pedido.", r"(_accepted:|commander_fin:)"),
    ("failed", "Falhei em um pedido.", r"(serfs_failed|spy_failed|half_completed |collect_taxes_fail|fugitive_fail|dlga_lord_start:close_window |dlga_lord_start:lord_pretalk\.1 |messenger_cancel)"),
    ("done", "Cumpri um pedido.", r"(completed|lair_quest|collect_debt_pay|merchant_let_go|dlga_lord_start:close_window\.1 |dlga_lord_start:lord_pretalk |dlga_lord_start:lord_pretalk\.2 |_thank|taxes_success|fugitive_reward|lend_companion_end|escort_lady_succeeded|lady_generic_mission|lady_succeeded)"),
    ("rescued", "Libertei alguém do cativeiro.", r"rescue_prisoner_succeed"),
    ("captured", "Fiz um prisioneiro.", r"(freed_lord_answer_1|defeat_lord_answer_1)"),
    ("released", "Deixei um nobre partir em liberdade.", r"(freed_lord_answer_2|defeat_lord_answer_2|prisoner_chat_let_go)"),
    ("exchange", "Tratei da troca ou do resgate de prisioneiros.", r"(exchange_prisoner|prisoner_exchange|ransom_accept|ransom_reject)"),
    ("threat", "Fiz ameaças ou ataquei.", r"(hostile_ultimatum|lord_attack_verify|lord_ultimatum)"),
    ("spared", "Fui deixado em paz na estrada.", r"party_encounter_offer"),
    ("village", "Ataquei ou roubei terras alheias.", r"(village_steal_cattle|take_supplies|village_start_attack|village_raid_attack|village_loot_complete|village_farmer_talk)"),
    ("quarrel", "Tomei partido em uma desavença entre nobres.", r"(choose_friend|quarrel_intervention|internal_politics|denounce|intrigue)"),
    ("message", "Entreguei uma mensagem.", r"lord_message_delivered"),
    ("insult", "Houve ofensa e desafio.", r"(respond_to_insult|challenge_duel|player_duel|lady_duel|suitor_challenge|dlga_start:lady_start(\.1)? )"),
    ("tourney", "Dediquei uma vitória em torneio.", r"tournament_dedication"),
    ("marriage", "Foi assunto de corte ou casamento.", r"(marriage|proposal|courtship|poetry|admiration|dower|spouse|lady_captive|wedding)"),
    ("gift", "Mandei um presente.", r"(restore_relation|dlga_lord_start:close_window\.[34] )"),
    ("pardon", "Foi sobre minha lealdade ao reino.", r"(ask_pardon|ask_leave_service|treason|center_captured_rebellion)"),
    ("persuade", "Usei de persuasão.", r"(convince_friendship|recruit)"),
]
SCRIPT_REASONS = {
    "finish_quest": "done",
    "abort_quest": "undone",
    "give_center_to_lord": "lands",
    "appoint_faction_marshall": "marshal",
    "player_leave_faction": "pardon",
    "indict_lord_for_treason": "pardon",
    "dplmc_player_center_surrender": "surrender",
}
ONLY_SCRIPTS = [
    ("undone", "Deixei um pedido por cumprir."),
    ("lands", "Foi pela partilha de terras do reino."),
    ("marshal", "Foi pela escolha do marechal."),
    ("surrender", "Entreguei uma praça ao inimigo."),
]
# Motivos novos: os textos entram em pista.TEXTS, no fim da lista, para não mudar o número dos que já existiam.
TIP_REASONS = [
    ("trick", "Descobriu que lhe dei uma pista falsa."),
    ("tip", "Dei uma pista que se mostrou verdadeira."),
    ("betray", "Entreguei um nobre do meu reino ao inimigo."),
]
OLD_REASONS = [(n, pt) for n, pt, _ in REASONS] + ONLY_SCRIPTS
# "Foi a conversa" é o motivo só das falas sem regra própria: o último interlocutor do jogo não é apagado ao fim da conversa.
KNOWN = OLD_REASONS + TIP_REASONS + [("talk", "Veio de uma conversa entre nós.")]
TEXTS = [
    ("rel_note", "Relation:_from_{reg1}_to_{reg2}._{s36}", "Relação: de {reg1} para {reg2}. {s36}"),
    ("rel_talk", "It_came_from_a_talk_between_us.", "Veio de uma conversa entre nós."),
    ("rel_unknown", "I_do_not_know_why.", "Não sei ao certo o motivo."),
    *[(f"rel_{name}", f"Reason:_{name}.", pt) for name, pt in OLD_REASONS],
]
NUMBER = {name: i + 1 for i, (name, _) in enumerate(KNOWN)}


def reason_of(name: str) -> int:
    return next((NUMBER[n] for n, _, rule in REASONS if re.search(rule, name + " ")), 0)


def annotate(line: bytes, blocks: Callable[[list[bytes]], list[tuple[int, int]]], why: Callable[[int], int],
             tags: list[bytes], encode: Callable) -> bytes:
    """Põe "guarda o motivo" antes de cada chamada que muda a relação e acerta a contagem do bloco."""
    raw = line.split(b" ")
    idx = [i for i, x in enumerate(raw) if x.strip()]
    tokens = [raw[i].strip() for i in idx]
    for count_at, end in reversed(blocks(tokens)):
        i, calls = count_at + 1, []
        while i < end:
            if tokens[i] == b"1" and tokens[i + 2] in tags and why(count_at):
                calls.append(i)
            i += 2 + int(tokens[i + 1])
        for at in reversed(calls):
            raw[idx[at]:idx[at]] = encode((500, PLAYER, WHY, why(count_at)))[1]
        raw[idx[count_at]] = str(int(tokens[count_at]) + len(calls)).encode()
    return b" ".join(raw)


def add_memory(scripts: bytes, menus: bytes, talk: bytes, q: dict[str, int], insert: Callable, encode: Callable,
               walk: Callable) -> tuple[bytes, bytes, bytes]:
    rows = scripts.split(b"\n")
    names = [l.split()[0].decode() for l in rows[2::2] if l.strip()]
    tags = [str(SCRIPT + names.index(n)).encode() for n in CHANGERS]

    def script_block(tokens: list[bytes]) -> list[tuple[int, int]]:
        return [(0, walk(tokens, 1, int(tokens[0])))]

    def talk_blocks(tokens: list[bytes]) -> list[tuple[int, int]]:
        first = walk(tokens, 4, int(tokens[3]))
        return [(3, first), (first + 2, walk(tokens, first + 3, int(tokens[first + 2])))]

    for name, reason in SCRIPT_REASONS.items():
        at = 3 + 2 * names.index(name)
        rows[at] = annotate(rows[at], script_block, lambda _, r=reason: NUMBER[r], tags, encode)

    said = talk.split(b"\n")
    for i, line in enumerate(said):
        if line.startswith(b"dlga_") and any(t in line for t in tags):
            why = reason_of(line.split()[0].decode()) or NUMBER["talk"]
            said[i] = annotate(line, talk_blocks, lambda _, w=why: w, tags, encode)

    listed = menus.split(b"\n")
    for i, line in enumerate(listed):
        if any(t in line for t in tags):
            owner: dict[int, int] = {}
            is_menu = line.startswith(b"menu_")

            def menu_blocks(tokens: list[bytes]) -> list[tuple[int, int]]:
                if is_menu:
                    owner[4] = reason_of(tokens[0].decode())
                    return [(4, walk(tokens, 5, int(tokens[4])))]
                found, at = [], 0
                while at < len(tokens):
                    first = walk(tokens, at + 2, int(tokens[at + 1]))
                    acts = first + 1
                    last = walk(tokens, acts + 1, int(tokens[acts]))
                    owner[at + 1] = owner[acts] = reason_of(tokens[at].decode())
                    found += [(at + 1, first), (acts, last)]
                    at = last + 1  # depois das operações vem o nome da porta
                    if at < len(tokens) and not tokens[at].startswith(b"mno_"):
                        raise SystemExit(f"o mod mudou: opção de menu inesperada {tokens[at]!r}")
                return found

            listed[i] = annotate(line, menu_blocks, lambda c: owner[c], tags, encode)

    # Mudança entre dois nobres não passa pela anotação: sem isto, o motivo dela sobraria para a próxima mudança do jogador.
    between = 3 + 2 * names.index(CHANGERS[1])
    rows[between] = insert(rows[between], 0, encode((500, PLAYER, WHY, 0)))

    noble, reason, turn, after = LOCAL, LOCAL + 5, LOCAL + 6, LOCAL + 4
    at = 3 + 2 * names.index(CHANGERS[0])
    chain: list[tuple[int, ...]] = [(4,)]
    for name, _ in KNOWN:
        chain += [(31, reason, NUMBER[name]), (2320, 36, q[f"rel_{name}"]), (5,)]
    chain += [(2320, 36, q["rel_unknown"]), (3,)]
    rows[at] = insert(rows[at], 0, encode(
        (4,), (33, noble, *NOBLES), *chain,
        (520, turn, noble, TURN), (2105, turn, 1), (4,), (0x80000000 | 33, turn, FIRST, LAST + 1), (2133, turn, FIRST), (3,),
        (500, noble, TURN, turn), (1117, noble, turn, q["rel_note"], 1), (3,)),
        after=encode((2133, REG + 2, after))[1])
    rows[at] = insert(rows[at], 0, encode((520, reason, PLAYER, WHY), (500, PLAYER, WHY, 0)),
                      after=encode((22, LOCAL + 1))[1])
    return b"\n".join(rows), b"\n".join(listed), b"\n".join(said)
