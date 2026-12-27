"""Roda, numa cópia do mod, a pista ao inimigo: quem escuta, a chance, a mentira, a traição e a carta falsa.

Uso: python3 tests/test_pista.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, parse  # noqa: E402
import aplicar  # noqa: E402
import pista as p  # noqa: E402
import recados as r  # noqa: E402

ENEMY, ALLY, KING, FRIEND, HOST, PREY, PLACE, NEAR, REALM, FOE = 300, 301, 260, 240, 600, 601, 100, 101, 16, 17
ROAD = "party_encounter_lord_hostile_attacker_2:cad_tip_where"


class FakeRoad(FakeGame):
    def __init__(self, files: dict[str, bytes], relation: int = 0, skill: int = 0, plan: int = 4, roll: int = 0, king_likes: int = 5):
        super().__init__(files)
        self.talk = [l.split() for l in files["conversation.txt"].decode("latin1").split("\n")]
        assert int(self.talk[1][0]) == len([t for t in self.talk[2:] if t]), "contagem de falas"
        self.texts = [l.split(" ")[0] for l in files["quick_strings.txt"].decode("latin1").split("\n")[1:]]
        self.likes, self.skill, self.rolls = {ENEMY: relation, KING: king_likes, ALLY: 0}, skill, [roll]
        self.hour, self.honor, self.accused, self.said, self.changes, self.sides = 1000, 0, False, [], [], []
        self.lords = {ENEMY: FOE, ALLY: REALM, KING: REALM}
        self.where = {0: 0, HOST: 0, PREY: 50, PLACE: 20, NEAR: 200}
        self.fighting, self.picked = {}, PLACE
        self.slots = {("p", HOST): {0: 13, 4: plan, 5: -1}, ("p", PREY): {0: 13}, ("p", 0): {}, ("t", 0): {},
                      ("t", ENEMY): {2: 2, 10: HOST, 8: -1}, ("t", ALLY): {2: 2, 10: PREY, 8: -1}, ("t", KING): {2: 2, 10: -1, 8: -1},
                      ("t", FRIEND): {}, ("f", REALM): {11: KING, 8: -1}, ("f", FOE): {11: 299, 8: 298}}
        self.globals = {115: ENEMY, 401: HOST, 415: REALM, 194: 1, 139: 0, 341: -1}
        self.args: list[int] = []

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 132:
            return get(a[0]) in self.where
        if code in (522, 542):
            value = self.slots["f", get(a[code == 522])].get(get(a[2 if code == 522 else 1]), 0)
            if code == 542:
                return value == get(a[2])
            put(a[0], value)
            return True
        side = lambda x: {HOST: self.lords[ENEMY], PREY: REALM, 0: REALM}.get(x, REALM if x in (PLACE, NEAR) else FOE)
        reads = {23: lambda: self.args[get(a[1]) - 1], 2173: lambda: self.lords.get(get(a[1]), FOE), 2204: lambda: side(get(a[1])),
                 2190: lambda: 10 if get(a[1]) == get(a[2]) else -10, 2170: lambda: self.skill, 2270: lambda: self.hour,
                 2136: lambda: self.rolls.pop(0), 2281: lambda: abs(self.where[get(a[1])] - self.where[get(a[2])]),
                 1680: lambda: self.fighting.get(get(a[1]), -1), 1652: lambda: {HOST: ENEMY, PREY: ALLY}[get(a[1])], 50: lambda: self.picked,
                 2200: lambda: FRIEND, 1694: lambda: -1}
        if code in reads:
            put(a[0], reads[code]())
        elif code in (1106, 2320):
            self.said.append(self.texts[a[-1 if code == 2320 else 0] & 0xFFFFFF])
        elif code == 1644:
            assert get(a[0]) == HOST
            self.truce = get(a[1])
        elif code not in (2322, 2330, 1210):
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name == "troop_get_player_relation":
            self.reg[0] = self.likes[args[0]]
        elif name == "change_player_relation_with_troop":
            self.changes.append((args[0], args[1]))
            assert self.slots["t", 0].pop(p.WHY), "mudança de relação sem motivo anotado"
        elif name == "change_player_honor":
            self.honor += args[0]
        elif name == "indict_lord_for_treason":
            assert args == [0, REALM]
            self.accused = True
        elif name == "party_set_ai_state":
            self.sides.append(args)
        elif name in p.NAMES or name in r.NAMES:
            before, self.args = self.args, args
            self.script(name)
            self.args = before

    def run(self, ops) -> bool:
        """Os laços por grupo (operação 11) passam só pelos grupos que existem."""
        flat = []
        for raw, a in ops:
            flat += [(6, [a[0], 0, 700]), (132, [a[0]])] if raw == 11 else [(raw, a)]
        return super().run(flat)

    def say(self, name: str) -> bool:
        tokens = next(t for t in self.talk if t and t[0] == "dlga_" + name)
        conditions, at = parse(tokens, 3)
        if not self.run(conditions):
            return False
        self.run(parse(tokens, at + 2)[0])
        return True

    def tip(self) -> bool:
        assert self.say(ROAD) and self.say("cad_tip_where:cad_tip_places") and self.say("cad_tip_places:cad_tip_told")
        believed = self.say("cad_tip_told:close_window")
        assert believed or self.say("cad_tip_told:close_window.1")
        return believed

    def pass_hours(self, hours: int) -> None:
        self.hour += hours
        self.call("cad_tip_round", [])

    def attack(self) -> None:
        self.call("cad_tip_battle", [PREY, HOST])


def chance(files: dict[str, bytes], relation: int, skill: int, cunning: bool = False) -> int:
    game = FakeRoad(files, relation, skill)
    game.slots["t", ENEMY][52] = 4 if cunning else 1
    wins = 0
    for roll in range(100):
        game.rolls = [roll]
        game.call("cad_tip_roll", [ENEMY])
        wins += game.reg[0]
    return wins


def check_talk(files: dict[str, bytes]) -> None:
    table = {(-20, 0): 5, (-20, 5): 13, (-20, 10): 25, (0, 0): 10, (0, 5): 20, (0, 10): 30, (20, 0): 20, (20, 5): 35, (20, 10): 50}
    for (relation, skill), expected in table.items():
        got = chance(files, relation, skill)
        assert abs(got - expected) <= 1, (relation, skill, got, expected)
    assert chance(files, 100, 10) == 50 and chance(files, -100, 0) == 5, "mínimo e máximo"
    assert chance(files, 0, 10, cunning=True) == 15, "lorde astuto"

    for plan, listens in ((4, True), (7, True), (5, True), (1, False), (11, False), (12, False)):
        assert FakeRoad(files, plan=plan).say(ROAD) == listens, plan
    for role in (11, 8):
        game = FakeRoad(files)
        game.slots["f", FOE][role] = ENEMY
        assert not game.say(ROAD), "rei e marechal não escutam"
    game = FakeRoad(files)
    game.globals[115] = 20
    assert not game.say(ROAD), "bandido não é lorde"
    game = FakeRoad(files)
    game.where[PLACE] = 31
    assert not game.say(ROAD), "sem lugar do reino por perto"

    game = FakeRoad(files, roll=99)
    assert not game.tip() and game.globals[139] == 0 and not game.sides, "não acreditou: a batalha começa"
    game = FakeRoad(files)
    assert game.tip() and game.truce == 12 and game.globals[139] == 1 and game.slots["p", HOST][3] == 1012
    assert game.sides == [[HOST, 4, PLACE]]
    game.reg.update({0: 7, 1: -1})
    game.call("cad_keep_word", [ENEMY, HOST])
    assert (game.reg[0], game.reg[1]) == (4, PLACE), "a decisão normal do jogo desfaria a viagem"


def check_outcomes(files: dict[str, bytes]) -> None:
    game = FakeRoad(files)
    game.tip()
    game.pass_hours(2)
    assert not game.changes, "ainda não chegou"
    game.where[HOST] = 20
    game.where[PREY] = 90
    game.pass_hours(2)
    game.pass_hours(5)
    assert not game.changes, "espera seis horas"
    game.pass_hours(2)
    assert game.changes == [(ENEMY, -5)] and game.honor == -1 and game.said[-1] == "qstr_tip_lie"
    game.pass_hours(10)
    assert len(game.changes) == 1, "cobraria a mentira duas vezes"
    assert not game.say(ROAD), "não acredita de novo por 30 dias"
    game.hour += 720
    game.where[HOST] = 0
    assert game.say(ROAD)

    game = FakeRoad(files)
    game.tip()
    game.where.update({HOST: 20, PREY: 25})
    game.pass_hours(2)
    game.where[PREY] = 90
    game.pass_hours(9)
    assert not game.changes and game.honor == 0 and game.say(ROAD), "havia alguém e ele não atacou: nada muda"

    game = FakeRoad(files)
    game.tip()
    game.pass_hours(100)
    game.where[HOST] = 20
    game.attack()
    assert not game.changes, "nunca chegou: a pista caduca"

    for found, likes, homage, changes, accused in (
            (1, 5, 1, [(ENEMY, 3)], False), (0, 5, 1, [(ENEMY, 3), (ALLY, -20), (KING, -10)], False),
            (0, -1, 1, [(ENEMY, 3), (ALLY, -20), (KING, -10)], True), (0, -1, 0, [(ENEMY, 3), (ALLY, -20), (KING, -10)], False)):
        game = FakeRoad(files, king_likes=likes)
        game.globals[194] = homage
        game.tip()
        game.where.update({HOST: 20, PREY: 22})
        game.rolls = [found]
        game.attack()
        assert game.changes == changes and game.honor == -3 and not game.accused, (found, likes, game.changes)
        game.attack()
        game.pass_hours(1)
        assert game.changes == changes and game.accused == accused, "uma vez só; a acusação vem depois da luta"
        game.accused = False
        game.pass_hours(1)
        assert not game.accused, "acusaria duas vezes"

    game = FakeRoad(files)
    game.tip()
    game.where[PREY] = 60
    game.attack()
    assert not game.changes, "luta longe do lugar indicado não é por causa da pista"
    game = FakeRoad(files)
    game.where[PREY] = 20
    game.attack()
    assert not game.changes and game.honor == 0, "sem pista, a batalha é do jogo"


def check_second_tip(files: dict[str, bytes]) -> None:
    game = FakeRoad(files)
    game.tip()
    game.hour += 13
    game.rolls, game.picked, game.where[NEAR] = [99], NEAR, 5
    assert not game.tip()
    game.reg.update({0: 7, 1: -1})
    game.call("cad_keep_word", [ENEMY, HOST])
    assert game.reg[1] == PLACE, "a pista recusada mudaria o destino da que ele aceitou"

    game = FakeRoad(files)
    game.tip()
    game.where[HOST] = 20
    game.where[PREY] = 90
    game.pass_hours(2)
    game.lords[ENEMY] = REALM  # mudou de reino: não há mais relação hostil
    game.reg.update({0: 7, 1: -1})
    game.call("cad_keep_word", [ENEMY, HOST])
    assert game.reg[0] == 7, "seguiria a pista em tempo de paz"
    game.pass_hours(10)
    assert not game.changes and game.honor == 0, "cobraria a mentira em tempo de paz"


def check_map_battles(files: dict[str, bytes]) -> None:
    game = FakeRoad(files)
    simulate = parse(game.scripts[game.names.index("game_event_simulate_battle")], 0)[0]
    ours = next(op for op in simulate if op[0] == 1)
    game.args = [HOST, PREY]
    assert game.names[ours[1][0] & 0xFFFFFF] == "cad_tip_battle"
    assert game.run([ours, (2133, [(2 << 56) + 9999, 1])]) and game.globals.get(9999) == 1, "a batalha do mapa não chegaria a ser calculada"


def check_letter(files: dict[str, bytes]) -> None:
    def send(roll: int) -> FakeRoad:
        game = FakeRoad(files, roll=roll)
        game.globals[115], game.picked = FRIEND, ENEMY
        assert game.say("member_question_2:cad_tip_whom") and game.say("cad_tip_lords:cad_tip_which")
        game.picked = PLACE
        assert game.say("cad_tip_lands:cad_tip_ready") and game.say("cad_tip_ready:cad_confirm") and game.say("cad_farewell:close_window")
        assert game.slots["t", FRIEND][r.MISSION] == r.LETTER
        game.hour += 100
        game.call("cad_deliver_letters", [])
        return game

    for roll, answer, orders, text in ((0, 5, [[HOST, 4, PLACE]], "qstr_tip_yes_back"), (99, 6, [], "qstr_tip_no_back")):
        game = send(roll)
        assert game.slots["t", FRIEND][r.ANSWER] == answer and game.sides == orders, (roll, game.slots["t", FRIEND])
        game.globals[114] = FRIEND
        assert game.say("event_triggered:cad_letter_back") and game.said[-1] == text, game.said[-1]

    game = FakeRoad(files)
    game.slots["t", FRIEND].update({r.LORD: ENEMY, r.LAND: PLACE, r.KIND: 1})
    game.slots["t", ENEMY][8] = 5
    game.call("cad_deliver_letter", [FRIEND])
    assert game.slots["t", FRIEND][r.ANSWER] == 3 and not game.sides, "lorde preso não recebe carta"
    game = FakeRoad(files)
    game.globals[115], game.picked = FRIEND, ALLY
    assert not game.say("cad_tip_lords:cad_tip_which"), "carta falsa é só para o inimigo"


if __name__ == "__main__":
    edited = aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, [])
    for part in (check_talk, check_outcomes, check_second_tip, check_map_battles, check_letter):
        part(edited)
    print("ok: pista ao inimigo, mentira, traição e carta falsa")
