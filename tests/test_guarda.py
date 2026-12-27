"""Roda, numa cópia do mod, a guarda de mercenários: oferta, contrato, fim e limites diante do comissário.

Uso: python3 tests/test_guarda.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, parse  # noqa: E402
import aplicar  # noqa: E402
import guarda as g  # noqa: E402

TOWN, CASTLE, VILLAGE, MINE, KIND, LORD, COST = 25, 50, 100, 800, 35, 300, 133


class FakeTavern(FakeGame):
    def __init__(self, files: dict[str, bytes], men: int = 8, gold: int = 5000, owned: tuple[int, ...] = (VILLAGE,)):
        super().__init__(files)
        self.talk = [l.split() for l in files["conversation.txt"].decode("latin1").split("\n")]
        assert int(self.talk[1][0]) == len([t for t in self.talk[2:] if t]), "contagem de falas"
        self.texts = [l.split(" ")[0] for l in files["quick_strings.txt"].decode("latin1").split("\n")[1:]]
        for i in range(22, 202):
            self.slots["p", i] = {7: 0 if i in owned else 300}
        self.slots["p", TOWN].update({446: KIND, 447: men})
        self.slots["p", 0] = {}
        self.globals.update({401: TOWN, 415: 16})
        self.gold, self.hour, self.templates, self.fighting = gold, 1000, {}, False
        self.members, self.captives, self.freed, self.said, self.orders, self.picked = {}, [], [], [], {}, VILLAGE

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 132:
            return get(a[0]) in self.templates
        if code == 1507:
            return get(a[0]) == LORD
        reads = {2270: lambda: self.hour, 2281: lambda: 30, 50: lambda: self.picked, 1609: lambda: self.templates[get(a[1])],
                 1680: lambda: LORD if self.fighting else -1, 1651: lambda: len(self.captives), 1656: lambda: self.captives[get(a[2])]}
        if code in reads:
            put(a[0], reads[code]())
        elif code == 1100:
            self.templates[MINE], self.reg[0] = get(a[1]), MINE
        elif code == 1610:
            self.members[get(a[0])] = (get(a[1]), get(a[2]))
        elif code == 1232:
            del self.templates[get(a[0])]
        elif code in (1106, 2320):
            self.said.append(self.texts[a[-1 if code == 2320 else 0] & 0xFFFFFF])
        elif code in (1620, 1640, 1642, 1643, 1639):
            self.orders[code] = get(a[1])
        elif code not in (1103, 1625, 1669, 2330):
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name == "game_get_join_cost":
            self.reg[0] = COST
        elif name == "remove_troop_from_prison":
            self.freed.append(args[0])
        elif name in g.NAMES:
            self.run(parse(self.scripts[self.names.index(name)], 0)[0])

    def say(self, name: str) -> bool:
        tokens = next(t for t in self.talk if t and t[0] == "dlga_" + name)
        conditions, at = parse(tokens, 3)
        if not self.run(conditions):
            return False
        self.run(parse(tokens, at + 2)[0])
        return True

    def offered(self) -> int:
        return self.reg[10] if self.say("mercenary_tavern_talk:cad_guard_where") else 0

    def hire(self) -> None:
        for name in ("mercenary_tavern_talk:cad_guard_where", "cad_guard_where:cad_guard_places", "cad_guard_places:cad_guard_terms",
                     "cad_guard_terms:cad_guard_agree", "cad_guard_agree:cad_guard_deal", "cad_guard_deal:close_window"):
            assert self.say(name), name

    def pass_hours(self, hours: int) -> None:
        self.hour += hours
        self.call("cad_guard_round", [])


def check(files: dict[str, bytes]) -> None:
    for men, gold, expected in ((8, 5000, 8), (25, 9000, 10), (8, 400, 3), (8, 100, 0), (0, 5000, 0)):
        assert FakeTavern(files, men, gold).offered() == expected, (men, gold)
    assert FakeTavern(files, owned=()).offered() == 0, "sem vila não há o que guardar"
    assert FakeTavern(files, owned=(VILLAGE, CASTLE)).offered() == 0, "com castelo, é o comissário"
    assert FakeTavern(files, owned=(VILLAGE, TOWN)).offered() == 0, "com cidade, é o comissário"

    game = FakeTavern(files, men=12)
    game.hire()
    assert game.members[MINE] == (KIND, 10) and game.slots["p", TOWN][447] == 2 and game.gold == 5000 - 10 * COST
    assert game.orders == {1620: 16, 1640: 2, 1643: 1, 1642: 1, 1639: 100}, game.orders
    assert game.slots["p", MINE][0] != 7, "viraria patrulha do comissário"
    assert game.offered() == 0, "um grupo por vez"
    game.globals[401] = MINE
    assert game.say("start:cad_guard_met") and game.reg[12] == 8, "o caminho soma 10 horas à semana"
    game.globals[401] = TOWN
    assert not game.say("start:cad_guard_met")
    game.pass_hours(177)
    assert MINE in game.templates, "foi embora antes do fim"
    game.fighting, game.captives = True, [LORD, 60]
    game.pass_hours(1)
    assert MINE in game.templates, "sumiria no meio da luta"
    game.fighting = False
    game.pass_hours(1)
    assert MINE not in game.templates and game.freed == [LORD] and game.said[-1] == "qstr_guard_over"
    assert game.offered() == 2, "terminado o contrato, dá para contratar de novo"

    game = FakeTavern(files)
    game.hire()
    game.globals[415] = 17
    game.pass_hours(2)
    assert game.orders[1620] == 17, "a guarda ficaria no reino que o jogador deixou"

    for lost in ("morto", "número de outro grupo", "outro modelo"):
        game = FakeTavern(files)
        game.hire()
        if lost == "morto":
            del game.templates[MINE]
        elif lost == "outro modelo":
            game.templates[MINE] = 3
        else:
            game.slots["p", MINE] = {}
        game.pass_hours(500)
        assert game.said[-1] == "qstr_guard_lost" and (lost == "morto") == (MINE not in game.templates), lost
        said = len(game.said)
        game.pass_hours(2)
        assert len(game.said) == said, "avisaria duas vezes"

    game = FakeTavern(files)
    game.globals[415] = -1
    game.hire()
    assert game.orders[1620] == 14
    game.slots["p", CASTLE][7] = 0
    game.pass_hours(100)
    assert MINE in game.templates, "ganhar um castelo não cancela o contrato pago"


if __name__ == "__main__":
    check(aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: guarda de mercenários e seus limites")
