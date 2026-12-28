"""Roda, numa cópia do mod, a ajuda dos aldeões: quem vem, quando não vêm, a volta para casa e o custo.

Uso: python3 tests/test_aldeoes.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import HERO, FakeGame, parse  # noqa: E402
import aldeoes as a_  # noqa: E402
import aplicar  # noqa: E402

VILLAGE, FAR, ENEMY, HELP = 100, 150, 700, 800
FARMER, WOMAN, LORD = 25, 144, 300
PLAYERS, REALM, FOES = 14, 16, 18
Members = dict[int, list[int]]  # tropa: [homens, feridos]


class FakeVillage(FakeGame):
    def __init__(self, files: dict[str, bytes], relation: int = 25, people: int = 60, wounded: int = 0):
        super().__init__(files)
        for i in range(92, 202):
            self.slots["p", i] = {7: 300, 35: 0, 39: 0}
        self.slots["p", VILLAGE] = {7: HERO, 26: relation, 35: 0, 39: 0}
        self.members: dict[int, Members] = {VILLAGE: {FARMER: [people - people // 3, wounded], WOMAN: [people // 3, 0]}, ENEMY: {}}
        self.captives: dict[int, dict[int, int]] = {}
        self.distance_to = {VILLAGE: 1}
        self.near_enemy, self.attacked, self.hour, self.fighting = -5, True, 1000, False
        self.attached: dict[int, int] = {}
        self.freed: list[int] = []
        self.messages = 0
        self.globals.update({316: ENEMY, 415: REALM, 320: 0})
        self.factions: dict[int, int] = {}

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 39:
            return self.attacked
        if code == 132:
            return get(a[0]) in self.members
        if code == 1507:
            return get(a[0]) == LORD
        reads = {2270: lambda: self.hour, 2281: lambda: self.distance_to.get(get(a[1]), 90), 2204: lambda: FOES,
                 2190: lambda: self.near_enemy, 1650: lambda: len(self.members[get(a[1])]),
                 1652: lambda: list(self.members[get(a[1])])[get(a[2])],
                 1653: lambda: list(self.members[get(a[1])].values())[get(a[2])][0],
                 1654: lambda: list(self.members[get(a[1])].values())[get(a[2])][1],
                 522: lambda: self.slots.get(("f", get(a[1])), {}).get(get(a[2]), 0),
                 1631: lambda: sum(self.members[get(a[1])].get(get(a[2]), [0, 0])),
                 1601: lambda: sum(n for n, _ in self.members[get(a[1])].values()),
                 1651: lambda: len(self.captives.get(get(a[1]), {})), 1656: lambda: list(self.captives[get(a[1])])[get(a[2])],
                 1680: lambda: ENEMY if self.fighting else -1, 1694: lambda: self.attached.get(get(a[1]), -1)}
        if code in reads:
            put(a[0], reads[code]())
        elif code == 1100:
            self.members[HELP], self.reg[0] = {}, HELP
        elif code == 1615:
            stack = self.members[get(a[0])][get(a[1])]
            assert 0 < get(a[2]) <= stack[0], "tiraria gente que não existe"
            stack[0] -= get(a[2])
            if not any(stack):  # como no jogo, a pilha vazia some e as seguintes mudam de número
                del self.members[get(a[0])][get(a[1])]
        elif code == 1610:
            self.members[get(a[0])].setdefault(get(a[1]), [0, 0])[0] += get(a[2])
        elif code == 1620:
            self.factions[get(a[0])] = get(a[1])
        elif code == 1663:
            self.attached[get(a[0])] = get(a[1])
        elif code == 1232:
            del self.members[get(a[0])]
        elif code == 1106:
            self.messages += 1
        elif code not in (1103, 1669, 1640):
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name == "party_add_party_companions":
            for troop, (men, _) in self.members[args[1]].items():
                self.members[args[0]].setdefault(troop, [0, 0])[0] += men
        elif name == "change_player_relation_with_center":
            self.got["relation"] += args[1]
        elif name == "remove_troop_from_prison":
            self.freed.append(args[0])
        elif name in (a_.SEND, a_.RETURN):
            self.script(name)

    def size(self, party: int) -> int:
        return sum(n for n, _ in self.members.get(party, {}).values())

    def attack(self) -> int:
        self.call(a_.SEND, [])
        return self.size(HELP)

    def after(self, survivors: int) -> None:
        """Fim da batalha: sobra essa quantidade e o grupo se solta do jogador."""
        if survivors:
            self.members[HELP] = {FARMER: [survivors, 0]}
        else:
            del self.members[HELP]
        self.attached.clear()
        self.call(a_.RETURN, [])


def check(files: dict[str, bytes]) -> None:
    for relation, people, expected in ((-1, 60, 0), (0, 60, 8), (19, 60, 8), (20, 60, 14), (39, 60, 14), (40, 60, 20),
                                       (100, 90, 20), (100, 50, 16), (100, 12, 4), (100, 2, 0)):
        game = FakeVillage(files, relation, people)
        came = game.attack()
        assert came == expected and game.messages == (expected > 0), (relation, people, came)
        assert came == 0 or (game.size(VILLAGE) + came == people and game.attached[HELP] == HERO), "gente que não saiu da vila"
    assert FakeVillage(files, 100, 60, wounded=40).attack() == 6, "ferido não luta"

    def refuses(why: str, **state: object) -> None:
        game = FakeVillage(files)
        for key, value in state.items():
            if key.startswith("slot"):
                game.slots["p", VILLAGE][int(key[4:])] = value
            else:
                setattr(game, key, value)
        assert game.attack() == 0 and game.messages == 0, why

    refuses("vila de outro senhor", slot7=300)
    refuses("sendo saqueada", slot35=1)
    refuses("pilhada", slot35=2)
    refuses("tomada por bandidos", slot39=125)
    refuses("quem atacou foi o jogador", attacked=False)
    refuses("não é inimigo", near_enemy=0)
    refuses("longe da vila", distance_to={VILLAGE: 3})
    game = FakeVillage(files)
    game.globals[320] = 1
    assert game.attack() == 0, "o jogo já pôs a vila inteira na batalha"
    game = FakeVillage(files)
    game.globals[415] = -1
    assert game.attack() == 14 and game.factions[HELP] == PLAYERS, "senhor sem reino também tem aldeões"

    for survivors, relation in ((14, 0), (7, 0), (6, -1), (0, -1)):
        game = FakeVillage(files)
        assert game.attack() == 14
        game.call(a_.RETURN, [])
        assert game.size(HELP) == 14, "voltariam no meio da batalha"
        game.after(survivors)
        assert game.size(VILLAGE) == 46 + survivors and HELP not in game.members, survivors
        assert game.got["relation"] == relation, (survivors, game.got)
        game.call(a_.RETURN, [])
        assert game.got["relation"] == relation, "cobraria duas vezes"
        game.hour += 71
        assert game.attack() == 0, "ajudariam de novo antes de 3 dias"
        game.hour += 1
        assert game.attack() > 0

    game = FakeVillage(files)
    game.attack()
    game.captives[HELP] = {LORD: 1, 60: 3}
    game.after(10)
    assert game.freed == [LORD], "um lorde preso pelos aldeões sumiria do jogo"

    ops = parse(next(l for l in game.menus if l.startswith("menu_simple_encounter ")).split(), 4)[0]
    at = {n: [i for i, (c, x) in enumerate(ops) if c == 1 and x[0] & 0xFFFFFF == game.names.index(n)]
          for n in ("let_nearby_parties_join_current_battle", a_.SEND, "encounter_init_variables")}
    assert [len(v) for v in at.values()] == [1, 1, 1] and sorted(at.values()) == list(at.values()), at


if __name__ == "__main__":
    check(aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: aldeões na batalha, volta para casa e custo")
