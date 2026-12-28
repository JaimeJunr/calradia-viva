"""Roda, numa cópia em memória do mod, o menu do rebanho e o pagamento das três missões de gado.

Uso: python3 tests/test_gado.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, Op, parse  # noqa: E402
import aplicar  # noqa: E402

HERD, ARMY, MOVE, DELIVER = 700, 19, 28, 37
QUIET = {1290, 2320, 2330, 2341, 2342, 1106, 2040, 600, 2031}


class FakeHerd(FakeGame):
    def __init__(self, files: dict[str, bytes], men: int = 29, cattle: int = 100):
        super().__init__(files, men=men)
        self.talk = files["conversation.txt"].decode("latin1").split("\n")
        self.cattle, self.xp, self.follows = cattle, 0, {}
        self.globals[401] = HERD
        self.globals[115] = 300
        self.calls: list[tuple[str, list[int]]] = []

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 1631:
            assert (get(a[1]), get(a[2])) == (HERD, 24)
            put(a[0], self.cattle)
        elif code == 1640:
            self.follows["behavior"] = get(a[1])
        elif code == 1641:
            self.follows["object"] = get(a[1])
        elif code in (506, 526):
            quest = self.slots.setdefault(("q", get(a[0] if code == 506 else a[1])), {})
            if code == 506:
                quest[get(a[1])] = get(a[2])
            else:
                put(a[0], quest.get(get(a[2]), 0))
        elif code == 1064:
            self.xp += get(a[0])
        elif code not in QUIET:
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        self.calls.append((name, args))
        if name == "party_count_fit_for_battle":
            self.reg[0] = self.men
        elif name == "troop_add_gold":
            self.gold += args[1]

    def meet(self) -> None:
        line = next(l for l in self.menus if l.startswith("menu_cattle_herd ")).split()
        ops, at = parse(line, 4)
        options = next(self.menus[i + 1] for i, l in enumerate(self.menus) if l.startswith("menu_cattle_herd "))
        assert len(line) == at + 1 and int(line[at]) == options.count(" mno_"), "contagem de opções do rebanho"
        self.run(ops)

    def says(self, key: str) -> None:
        line = next(l for l in self.talk if l.startswith(key + " ")).split()
        self.run(parse(line, aplicar.consequence_at(" ".join(line).encode("latin1")))[0])

    def relation(self) -> int:
        return sum(args[1] for name, args in self.calls if name == "change_player_relation_with_center")


def check_herd(files: dict[str, bytes]) -> None:
    for cattle, men, enough in ((100, 20, True), (100, 19, False), (101, 20, False), (120, 24, True), (5, 1, True), (9, 1, False), (9, 2, True)):
        game = FakeHerd(files, men=men, cattle=cattle)
        game.meet()
        assert game.shows("mno_cad_herd_follow") == enough, (cattle, men)
        assert game.shows("mno_cad_herd_few") != enough, "ou conduz, ou explica quantos homens faltam"
    game = FakeHerd(files)
    game.meet()
    game.choose("mno_cad_herd_follow")
    assert game.follows == {"behavior": 10, "object": 0}, game.follows
    assert game.slots["p", HERD][7] == 1, "o jogo precisa saber que o rebanho está sendo levado"
    game.choose("mno_cattle_drive_away")
    assert game.follows["behavior"] == 11, "empurrar o gado como antes continua valendo"
    game.choose("mno_cattle_stop")
    assert game.follows["behavior"] == 0 and game.slots["p", HERD][7] == 0


def reward_of_the_road(game: FakeHerd, distance: int) -> int:
    """Roda só a conta do pagamento da missão da cidade, dentro do script do jogo."""
    ops: list[Op] = parse(game.scripts[game.names.index("get_quest")], 0)[0]
    quest = next(i for i, (code, a) in enumerate(ops) if code == 31 and a[1] == (7 << 56) + MOVE)
    at = next(i for i in range(quest, len(ops)) if ops[i][0] == 2281)
    pay = ops[at + 1][1][0]
    assert ops[at + 5][0] == 2133, "a conta mudou de tamanho"
    game.distance = distance
    game.run([*ops[at:at + 5], (2133, [(1 << 56) + 40, pay])])
    return game.reg[40]


def check_pay(files: dict[str, bytes]) -> None:
    assert [reward_of_the_road(FakeHerd(files), d) for d in (28, 139, 304)] == [265, 820, 1645]
    for key in ("dlga_mayor_begin:close_window", "dlga_mayor_begin1:close_window"):
        game = FakeHerd(files)
        game.slots["q", MOVE] = {22: 820}
        game.says(key)
        assert (game.gold, game.xp) == (5820, 136), "o dinheiro dobra, a experiência não"

    for heads in (5, 9):
        game = FakeHerd(files)
        game.slots["q", ARMY] = {10: heads}
        game.says("dlga_lord_start:lord_deliver_cattle_to_army_thank")
        assert (game.gold, game.xp) == (5000 + 300 * heads, 20 * heads), (game.gold, game.xp)

        game = FakeHerd(files)
        game.slots["q", DELIVER] = {10: heads}
        game.says("dlga_start:village_elder_deliver_cattle_thank")
        assert (game.gold, game.xp, game.relation()) == (5000 + 100 * heads, 400, 8), (game.gold, game.xp, game.relation())
        assert ("end_quest", [DELIVER]) in game.calls


if __name__ == "__main__":
    changed = aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, [])
    check_herd(changed)
    check_pay(changed)
    print("ok: homens conduzem o rebanho e as três missões pagam o combinado")
