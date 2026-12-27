"""Roda, numa cópia do mod, a decisão do lorde ao receber um aviso ou uma carta: o plano dele contra a relação.

Uso: python3 tests/test_recados.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, parse  # noqa: E402
import aplicar  # noqa: E402
import recados as r  # noqa: E402

HOST, THREAT, OTHER, LAND, LORD, FRIEND, REALM = 600, 601, 602, 100, 300, 240, 16
REST, RECRUIT, PATROL, RAID, SIEGE, FOLLOW, SCREEN, RETREAT, FIGHT, NONE = 7, 16, 4, 5, 1, 11, 12, 14, 10, -1
NEEDED = {REST: 0, RECRUIT: 0, PATROL: 0, NONE: 0, RAID: 10, FOLLOW: 20, SCREEN: 20, SIEGE: 40, RETREAT: None, FIGHT: None}


class FakeRealm(FakeGame):
    def __init__(self, files: dict[str, bytes], plan: int, relation: int, goal: int = OTHER, enemy: int = 10, gone: bool = False):
        super().__init__(files)
        self.talk = files["conversation.txt"].decode("latin1").split("\n")
        assert int(self.talk[1]) == len([l for l in self.talk[2:] if l.strip()]), "contagem de falas"
        self.relation, self.enemy, self.gone, self.text, self.orders = relation, enemy, gone, "", []
        self.slots["p", HOST] = {4: plan, 5: goal}
        self.slots["p", 0] = {r.OBJECT: THREAT}
        self.slots["t", LORD] = {10: HOST, 8: -1}
        self.slots["t", FRIEND] = {r.LORD: LORD, r.LAND: LAND}
        self.slots["f", REALM] = {8: 999}
        self.globals.update({115: LORD, 121: HOST, 415: REALM})
        self.texts = [l.split(" ")[0] for l in files["quick_strings.txt"].decode("latin1").split("\n")[1:]]

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 132:
            return get(a[0]) >= 0 and not (self.gone and get(a[0]) == OTHER)
        if code == 542:
            return self.slots["f", get(a[0])].get(get(a[1]), 0) == get(a[2])
        if code == 1652:
            put(a[0], LORD + 1)
        elif code in (2322, 2330):
            assert get(a[1]) >= 0, "nome de lugar que não existe"
        elif code == 2320:
            if a[0] == 38:
                self.text = self.texts[a[1] & 0xFFFFFF]
        elif code == 23:
            put(a[0], self.args[get(a[1]) - 1])
        else:
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name == "troop_get_player_relation":
            self.reg[0] = self.relation
        elif name == "party_calculate_strength":
            self.reg[0] = self.enemy if args[0] == THREAT else 100
        elif name == "party_set_ai_state":
            self.orders.append(args)
        elif name in r.NAMES:
            before = getattr(self, "args", None)
            self.args = args
            self.run(parse(self.scripts[self.names.index(name)], 0)[0])
            self.args = before

    def warn(self) -> str:
        """Primeira resposta do lorde cujas condições passam, como o jogo faz."""
        for line in self.talk:
            tokens = line.split()
            if len(tokens) > 3 and tokens[0].startswith("dlga_cad_warned:"):
                conditions, at = parse(tokens, 3)
                if self.run(conditions):
                    self.run(parse(tokens, at + 2)[0])
                    return self.text
        raise AssertionError("o lorde ficou sem resposta")

    def letter(self) -> int:
        self.call("cad_deliver_letter", [FRIEND])
        return self.slots["t", FRIEND][r.ANSWER]


def check(files: dict[str, bytes]) -> None:
    for plan, needed in NEEDED.items():
        for relation in (-1, 0, 9, 10, 19, 20, 39, 40, 100):
            comes = relation >= 0 and needed is not None and relation >= needed
            game = FakeRealm(files, plan, relation)
            answer = game.warn()
            assert (answer == "qstr_warn_yes") == comes and bool(game.orders) == comes, (plan, relation, answer)
            assert (answer == "qstr_warn_hate") == (relation < 0), (plan, relation, answer)
            assert comes or relation < 0 or answer.startswith("qstr_busy_"), (plan, relation, answer)
            game = FakeRealm(files, plan, relation)
            expected = 1 if comes else 2 if relation < 0 else 4
            assert game.letter() == expected, (plan, relation, game.letter())
            assert (game.slots["p", HOST].get(r.STATE) == r.PATROL) == comes, "guardaria a terra sem ter aceitado"

    assert FakeRealm(files, REST, 100, enemy=500).warn() == "qstr_warn_weak", "inimigo forte demais"
    assert FakeRealm(files, FIGHT, 0, goal=THREAT).warn() == "qstr_warn_yes", "já ia atrás desse mesmo inimigo"
    assert FakeRealm(files, FOLLOW, 0, goal=0).warn() == "qstr_warn_yes", "já estava seguindo o jogador"
    assert FakeRealm(files, SIEGE, 0, gone=True).warn() == "qstr_warn_yes", "plano que acabou não prende ninguém"
    assert FakeRealm(files, SIEGE, 0, goal=-1).warn() == "qstr_warn_yes"


if __name__ == "__main__":
    check(aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: planos dos lordes, no aviso e na carta")
