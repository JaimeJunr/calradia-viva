"""Roda, numa cópia do mod, a carta que pede socorro a um castelo cercado: quem pode pedir e o que o lorde responde.

Uso: python3 tests/test_socorro_por_carta.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, parse  # noqa: E402
import aplicar  # noqa: E402
import recados as r  # noqa: E402

HOST, FOE, FOE2, CASTLE, OWN_CASTLE, TOWN, VILLAGE, LORD, FRIEND, REALM, ENEMY = 600, 601, 602, 50, 51, 25, 100, 300, 240, 16, 17
TALK = ("member_question_2:cad_whom", "cad_lords:cad_which", "cad_lands:cad_ready.1", "cad_ready:cad_confirm.1", "cad_farewell:close_window")


class FakeSiege(FakeGame):
    def __init__(self, files: dict[str, bytes], relation: int = 0, plan: int = 7, owned: tuple[int, ...] = (), spouse: int = -1, foe: int = 150):
        super().__init__(files)
        self.talk = [l.split() for l in files["conversation.txt"].decode("latin1").split("\n")]
        assert int(self.talk[1][0]) == len([t for t in self.talk[2:] if t]), "contagem de falas"
        self.texts = [l.split(" ")[0] for l in files["quick_strings.txt"].decode("latin1").split("\n")[1:]]
        self.relation, self.owned, self.hour, self.text, self.args = relation, owned, 1000, "", []
        self.slots = {("p", i): {7: 0 if i in owned else 301, 54: -1} for i in range(22, 202)}
        self.slots["p", CASTLE][54] = FOE
        self.slots.update({("p", HOST): {0: 13, 4: plan, 5: VILLAGE}, ("p", FOE): {0: 13, 4: 1}, ("p", FOE2): {0: 13}, ("p", 0): {},
                           ("t", LORD): {2: 2, 10: HOST, 8: -1}, ("t", FRIEND): {}, ("t", 0): {30: spouse}, ("f", REALM): {8: 999}})
        self.power = {HOST: 100, CASTLE: 50, FOE: foe, FOE2: 60}
        self.far = {HOST: 40, FOE: 1, FOE2: 30}
        self.alive, self.inside, self.taken, self.sides = {HOST, FOE, FOE2, *range(22, 202)}, {}, False, {}
        self.globals = {115: FRIEND, 415: REALM, 114: FRIEND}

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 132:
            return get(a[0]) in self.alive
        if code == 542:
            return self.slots["f", get(a[0])].get(get(a[1]), 0) == get(a[2])
        side = lambda p: self.sides[p] if p in self.sides else ENEMY if p in (FOE, FOE2) or p == CASTLE and self.taken else REALM
        reads = {23: lambda: self.args[get(a[1]) - 1], 2173: lambda: REALM, 2204: lambda: side(get(a[1])), 2270: lambda: self.hour,
                 2190: lambda: 10 if get(a[1]) == get(a[2]) else -10, 2281: lambda: self.far.get(get(a[1]), 0), 50: lambda: self.picked,
                 1694: lambda: self.inside.get(get(a[1]), -1), 2200: lambda: FRIEND, 1652: lambda: LORD + 1}
        if code in reads:
            put(a[0], reads[code]())
        elif code == 2320:
            self.text = self.texts[a[1] & 0xFFFFFF] if a[0] == 38 else self.text
        elif code not in (2322, 2330, 1210):
            return super().step(code, a, get, put)
        return True

    def run(self, ops) -> bool:
        flat = []
        for raw, a in ops:
            flat += [(6, [a[0], 0, 700]), (132, [a[0]])] if raw == 11 else [(raw, a)]
        return super().run(flat)

    def call(self, name: str, args: list[int]) -> None:
        if name in ("troop_get_player_relation", "get_number_of_hero_centers", "party_calculate_strength", "party_count_fit_for_battle"):
            self.reg[0] = {"troop_get_player_relation": self.relation, "get_number_of_hero_centers": len(self.owned),
                           "party_calculate_strength": self.power.get(args[0], 0), "party_count_fit_for_battle": 80}[name]
        elif name in r.NAMES or name == "cad_tip_letter":
            before, self.args = self.args, args
            self.run(parse(self.scripts[self.names.index(name)], 0)[0])
            self.args = before

    def say(self, name: str, picked: int = CASTLE) -> bool:
        self.picked = picked
        tokens = next(t for t in self.talk if t and t[0] == "dlga_" + name)
        conditions, at = parse(tokens, 3)
        if not self.run(conditions):
            return False
        self.run(parse(tokens, at + 2)[0])
        return True

    def accept_warning(self) -> None:
        tokens = next(t for t in self.talk if t and t[0] == "dlga_cad_warned:close_window")
        self.run(parse(tokens, parse(tokens, 3)[1] + 2)[0])

    def send(self) -> None:
        for name in TALK:
            assert self.say(name, LORD if "cad_lords" in name else CASTLE), name

    def arrive(self) -> tuple[int, str]:
        self.hour += 100
        self.call("cad_deliver_letters", [])
        assert self.say("event_triggered:cad_letter_back")
        return self.slots["t", FRIEND][r.ANSWER], self.text

    def decide(self) -> tuple[int, int]:
        self.reg.update({0: 7, 1: VILLAGE})
        self.call("cad_keep_word", [LORD, HOST])
        return self.reg[0], self.reg[1]


def check(files: dict[str, bytes]) -> None:
    for owned, spouse, offered in (((), -1, True), ((VILLAGE,), 400, True), ((OWN_CASTLE,), -1, True), ((OWN_CASTLE,), 400, False), ((TOWN,), -1, False)):
        game = FakeSiege(files, owned=owned, spouse=spouse)
        game.slots["t", FRIEND][r.LORD] = LORD
        assert game.say(TALK[2]) == offered, ("com chanceler ao alcance, a mensagem é dele", owned, spouse)
        assert game.say(TALK[0]) == (offered or bool(owned)), owned
    game = FakeSiege(files)
    game.slots["t", FRIEND][r.LORD] = LORD
    assert not game.say(TALK[2], OWN_CASTLE), "castelo sem cerco"
    game.inside[HOST] = CASTLE
    assert not game.say(TALK[2]), "o lorde já está lá dentro"
    game.inside.clear()
    game.taken = True
    assert not game.say(TALK[2]) and not game.say(TALK[0]), "castelo inimigo"

    for relation, plan, foe, expected in ((0, 7, 150, (r.HELPS, "qstr_help_yes_back")), (0, 7, 151, (r.WEAK, "qstr_help_weak_back")),
                                          (-1, 7, 10, (2, "qstr_let_no_back")), (9, 5, 10, (4, "qstr_let_busy_back")),
                                          (10, 5, 10, (r.HELPS, "qstr_help_yes_back"))):
        game = FakeSiege(files, relation, plan, foe=foe)
        game.send()
        assert game.arrive() == expected, (relation, plan, foe, game.text)
        assert (game.decide() == (r.ATTACK, FOE)) == (expected[0] == r.HELPS), "só marcha quem deu a palavra"

    game = FakeSiege(files)
    game.far[FOE2] = 2
    game.send()
    assert game.arrive()[0] == r.WEAK, "conta todos os inimigos em volta, não só quem comanda o cerco"

    for ended in ("levantado", "tomado"):
        game = FakeSiege(files)
        game.send()
        if ended == "tomado":
            game.taken = True
        game.slots["p", CASTLE][54] = -1
        assert game.arrive() == (r.LATE, "qstr_help_late_back") and game.decide() == (7, VILLAGE), ended

    game = FakeSiege(files)
    game.send()
    game.arrive()
    game.slots["p", CASTLE][54] = FOE2
    assert game.decide() == (r.ATTACK, FOE2), "outro inimigo assumiu o cerco"
    game.slots["p", CASTLE][54] = -1
    assert game.decide() == (7, VILLAGE), "cerco acabado: volta à vida dele"

    for who, side in ((FOE, REALM), (HOST, ENEMY)):
        game = FakeSiege(files)
        game.send()
        game.arrive()
        game.sides[who] = side
        assert game.decide() == (7, VILLAGE), "a paz ou a troca de reino desfaz a palavra"

    game = FakeSiege(files)
    game.send()
    game.arrive()
    game.globals.update({121: HOST, 115: LORD})
    game.slots["p", 0][r.OBJECT] = FOE2
    game.far[FOE2] = 5
    for _ in range(2):  # o segundo aviso não pode apagar a promessa guardada
        game.accept_warning()
    assert game.decide() == (r.ATTACK, FOE2)
    game.hour += r.ATTACK_HOURS + 1
    assert game.decide() == (r.ATTACK, FOE), "depois do aviso, volta ao socorro prometido"
    game.hour += r.GUARD_HOURS
    assert game.decide() == (7, VILLAGE), "a promessa retomada não ganha prazo novo"

    game = FakeSiege(files, owned=(VILLAGE,))
    assert game.say(TALK[0]) and game.say(TALK[1], LORD) and game.say("cad_lands:cad_ready", VILLAGE)
    assert not game.say(TALK[3]) and game.say("cad_ready:cad_confirm") and game.say(TALK[4])
    assert game.arrive() == (1, "qstr_let_yes_back") and game.decide() == (r.PATROL, VILLAGE), "a carta de guarda continua igual"


if __name__ == "__main__":
    check(aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: socorro por carta, só sem chanceler")
