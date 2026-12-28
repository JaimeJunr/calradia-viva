"""Roda, numa cópia em memória do mod, a emboscada na escolta de caravana e nas missões de gado.

Uso: python3 tests/test_emboscada.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, parse  # noqa: E402
import aplicar  # noqa: E402
import emboscada as e  # noqa: E402

CARAVAN, HERD, GANG, HERO = 700, 701, 900, 0
CITY, ESCORT, ARMY, VILLAGE = 28, 29, 19, 37
FOREST, PIRATES, CASTLE, TOWN, PORT = 237, 243, 50, 30, 210
LAND, BRIDGE, WATER, RIVER = 4, 7, 0, 8


class FakeRoad(FakeGame):
    def __init__(self, files: dict[str, bytes], quest: int, men: int = 40, sea: bool = False):
        super().__init__(files, men=men)
        self.talk = files["conversation.txt"].decode("latin1").split("\n")
        self.active, self.now, self.dice, self.near = {quest}, 1000, [], {FOREST: 20, PIRATES: 30}
        self.parties = {HERO, CARAVAN, HERD}
        self.slots["q", quest] = {8: CARAVAN, 28: int(sea)}
        self.terrain, self.spot = WATER if sea else LAND, None
        self.slots["p", TOWN] = {459: PORT}
        self.slots["p", HERD] = {0: 17, 7: 1}
        self.gang, self.chase, self.flag, self.said, self.in_town = {}, {}, None, 0, False
        self.globals[401] = GANG

    def run(self, ops: list) -> bool:
        # O laço por todos os grupos vira um laço pelos números em que os grupos deste teste estão.
        return super().run([(6, [*a, 690, 710]) if code == 11 else (code, a) for code, a in ops])

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 200:
            return get(a[0]) in self.active
        if code == 132:
            return get(a[0]) in self.parties
        if code == 131:
            return self.in_town
        if code == 546:
            return self.slots.get(("q", get(a[0])), {}).get(get(a[1]), 0) == get(a[2])
        if code == 526:
            put(a[0], self.slots.get(("q", get(a[1])), {}).get(get(a[2]), 0))
        elif code == 2281:
            other = max(get(a[1]), get(a[2]))
            put(a[0], self.near.get(other, 1 if other in (CARAVAN, HERD) else 60))
        elif code == 2270:
            put(a[0], self.now)
        elif code == 2136:
            value = self.dice.pop(0)
            assert get(a[1]) <= value < get(a[2]), (value, get(a[1]), get(a[2]))
            put(a[0], value)
        elif code == 2157:
            put(a[0], self.men)
        elif code == 1100:
            assert get(a[0]) == HERO
            self.template = get(a[1])
            self.parties.add(GANG)
            self.slots["p", GANG] = {}
            self.reg[0] = GANG
        elif code == 1608:
            put(a[0], self.terrain)
        elif code == 1629:
            self.water = get(a[0])
        elif code == 1626:
            assert get(a[0]) == GANG
            self.spot = get(a[1])
        elif code == 1609:
            put(a[0], self.template)
        elif code == 1617:
            self.gang = {}
        elif code == 1610:
            assert get(a[0]) == GANG
            self.gang = {get(a[1]): get(a[2])}
        elif code == 1640:
            self.chase["behavior"] = get(a[1])
        elif code == 1641:
            self.chase["object"] = get(a[1])
        elif code == 1603:
            self.flag = get(a[2])
        elif code == 1106:
            self.said += 1
        elif code in (21, 22):
            put(a[0], self.args[code - 21])
        elif code not in (1103, 1606, 1607, 1639, 1642, 1643, 1625):
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name == "troop_add_gold":
            self.gold += args[1]
        elif name.startswith("cad_ambush"):
            self.args = args
            self.run(parse(self.scripts[self.names.index(name)], 0)[0])

    def tick(self, *dice: int) -> None:
        self.dice = list(dice)
        self.call(e.TICK, [])
        assert not self.dice, f"sorteios que sobraram: {self.dice}"

    def plan(self) -> int:
        return self.slots["t", HERO].get(e.PLAN, 0)

    def pays(self, key: str) -> int:
        """Só o ouro que entra pela fala de entrega."""
        line = next(l for l in self.talk if l.startswith(key + " ")).split()
        ops = parse(line, aplicar.consequence_at(" ".join(line).encode("latin1")))[0]
        mine = {(13 << 56) + self.names.index(n) for n in ("troop_add_gold", e.PAY)}
        keep = [op for op in ops if op[0] in (526, 2122, 2107) or op[0] == 1 and op[1][0] in mine]
        before = self.gold
        self.run(keep)
        return self.gold - before


def ambushed(files: dict[str, bytes], quest: int, men: int = 40, percent: int = 75, sea: bool = False) -> FakeRoad:
    game = FakeRoad(files, quest, men, sea)
    game.tick(39, 0, percent)
    return game


def check_road(files: dict[str, bytes]) -> None:
    for quest in (ESCORT, CITY, ARMY, VILLAGE):
        game = ambushed(files, quest)
        assert game.gang == {128: 30} and game.template == 15, "bando da floresta, 75% da tropa"
        assert game.chase == {"behavior": 4, "object": HERO} and game.flag == 0 and game.said == 1
        game.tick()
        assert game.gang == {128: 30}, "só uma emboscada por missão"
    for men, percent, size in ((40, 60, 24), (40, 90, 36), (200, 90, 60), (3, 60, 3)):
        assert ambushed(files, CITY, men, percent).gang == {128: size}, (men, percent)

    game = FakeRoad(files, CITY)
    game.tick(40)
    assert game.plan() == e.OVER
    game.tick()
    assert not game.gang, "o sorteio da missão é um só"
    game = FakeRoad(files, CITY)
    game.near[CASTLE] = 3
    game.tick(0)
    assert not game.gang, "perto de castelo, cidade ou vila não"
    del game.near[CASTLE]
    game.tick(1)
    assert not game.gang
    game.tick(0, 60)
    assert game.gang


def check_quiet(files: dict[str, bytes]) -> None:
    for change in ("sem missão", "gado parado", "gado longe", "preso", "na cidade", "embarcado", "caravana longe", "caravana morta"):
        game = FakeRoad(files, ESCORT if change in ("caravana longe", "caravana morta") else CITY)
        if change == "sem missão":
            game.active = set()
        elif change == "gado parado":
            game.slots["p", HERD][7] = 0
        elif change == "gado longe":
            game.near[HERD] = 11
        elif change == "preso":
            game.globals[411] = 1
        elif change == "na cidade":
            game.in_town = True
        elif change == "embarcado":
            game.terrain = WATER
        elif change == "caravana longe":
            game.near[CARAVAN] = 11
        else:
            game.parties.discard(CARAVAN)
        game.tick()
        assert not game.gang and game.plan() == 0, change


def check_sea(files: dict[str, bytes]) -> None:
    game = ambushed(files, ESCORT, sea=True)
    assert game.gang == {1078: 30} and game.template == 19, "piratas, que têm navio"
    assert game.spot is not None and game.spot == game.water, "o bando nasce na água"
    assert game.chase == {"behavior": 4, "object": HERO}
    game.chase["behavior"] = 3  # o jogo mexe nos navios a cada hora
    game.tick()
    assert game.chase["behavior"] == 4 and game.plan() == e.SENT, "o bando retoma a perseguição"
    game.call(e.WON, [])
    game.slots["q", ESCORT][22] = 615
    assert game.pays("dlga_start:close_window.45") == 815

    game = FakeRoad(files, ESCORT, sea=True)
    game.near[242] = 10
    game.terrain = RIVER
    game.tick(39, 0, 60)
    assert game.template == 18 and game.gang == {129: 24}, "saqueadores do mar, se estiverem mais perto"
    for terrain in (LAND, BRIDGE):
        game = FakeRoad(files, ESCORT, sea=True)
        game.terrain = terrain
        game.tick()
        assert not game.gang and game.plan() == 0, "escolta por navio só tem emboscada no mar"
    game = FakeRoad(files, ESCORT, sea=True)
    game.near[PORT] = 4
    game.tick(0)
    assert not game.gang, "perto do porto não"
    assert ambushed(files, ESCORT).spot is None, "em terra o bando nasce como antes"


def check_end(files: dict[str, bytes]) -> None:
    for why in ("pagou", "cansou", "preso"):
        game = ambushed(files, CITY)
        if why == "pagou":
            game.slots["p", GANG][3] = game.now + 72
        elif why == "cansou":
            game.now += 24
        else:
            game.globals[411] = 1
        game.tick()
        assert game.chase["behavior"] == 2 and game.flag == 1, f"o bando volta à vida dele: {why}"
        game.call(e.WON, [])
        assert game.plan() == e.OVER, "sem luta não há prêmio"
    game = ambushed(files, CITY)
    game.globals[401] = 5
    game.call(e.WON, [])
    assert game.plan() == e.SENT, "vencer outro bando não conta"
    game.active = set()
    game.tick()
    assert game.plan() == 0 and game.flag == 1, "missão perdida apaga a emboscada"
    game.active = {CITY}
    game.tick(39, 0, 60)
    assert game.plan() == e.SENT, "a missão seguinte tem o próprio sorteio"


def check_pay(files: dict[str, bytes]) -> None:
    keys = {ESCORT: ("dlga_start:close_window.43", "dlga_start:close_window.45"), CITY: ("dlga_mayor_begin:close_window", "dlga_mayor_begin1:close_window"),
            ARMY: ("dlga_lord_start:lord_deliver_cattle_to_army_thank",), VILLAGE: ("dlga_start:village_elder_deliver_cattle_thank",)}
    for quest, base, extra in ((ESCORT, 205, 102), (CITY, 380, 190), (CITY, 822, 200), (ARMY, 1200, 200), (VILLAGE, 500, 200)):
        for key in keys[quest]:
            for won in (True, False):
                game = ambushed(files, quest)
                game.slots["q", quest] |= {22: base, 10: 5}
                if won:
                    game.call(e.WON, [])
                assert game.pays(key) == base + extra * won, (key, won)
                assert game.pays(key) == base, "o prêmio sai uma vez"
    game = ambushed(files, CITY)
    game.call(e.WON, [])
    game.slots["q", ESCORT] = {22: 205}
    assert game.pays(keys[ESCORT][0]) == 205, "o prêmio é da missão emboscada"


if __name__ == "__main__":
    changed = aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, [])
    for test in (check_road, check_quiet, check_sea, check_end, check_pay):
        test(changed)
    print("ok: emboscada, desistência do bando e prêmio")
