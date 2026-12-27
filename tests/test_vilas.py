"""Roda, numa cópia temporária do mod, o script do jogo que reergue as vilas junto com a nossa ajuda.

Uso: python3 tests/test_vilas.py PASTA_COM_O_MOD_ORIGINAL
"""
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import aplicar  # noqa: E402
import vilas as v  # noqa: E402

VILLAGE, HERO, OPENS = 100, 0, (4, 6, 7, 11, 12)
IGNORED = {1106, 1676, 1678, 1679, 1681, 2320, 2330, 2319, 2342, 2040, 1105, 2061}
STUBS = {"change_player_relation_with_center": "relation", "change_center_prosperity": "prosperity"}
Op = tuple[int, list[int]]


def parse(tokens: list[str], at: int) -> tuple[list[Op], int]:
    ops, count = [], int(tokens[at])
    at += 1
    for _ in range(count):
        size = int(tokens[at + 1])
        ops.append((int(tokens[at]), [int(x) for x in tokens[at + 2:at + 2 + size]]))
        at += 2 + size
    return ops, at


class FakeGame:
    def __init__(self, files: dict[str, bytes], men: int = 29, distance: int = 0, progress: int = 0, owner: int = HERO):
        lines = files["scripts.txt"].decode("latin1").split("\n")
        self.names = [l.split()[0] for l in lines[2::2] if l.strip()]
        self.scripts = [l.split() for l in lines[3::2]]
        assert len(self.names) == int(lines[1]), "contagem de scripts"
        self.menus = files["menus.txt"].decode("latin1").split("\n")
        assert int(self.menus[1]) == len([l for l in self.menus[2:] if l.startswith("menu_")]), "contagem de menus"
        self.slots = {("p", i): {7: 300} for i in range(92, 202)}
        self.slots["p", VILLAGE] = {7: owner, 34: 301, 35: 2, 37: progress}
        self.slots["t", HERO] = {}
        self.globals = {341: VILLAGE, 415: 16, 411: 0}
        self.reg, self.men, self.distance, self.gold, self.faction = {}, men, distance, 5000, 16
        self.got = {"relation": 0, "prosperity": 0}
        self.menu, self.rest = None, None

    def run(self, ops: list[Op]) -> bool:
        local: dict[int, int] = {}

        def get(x: int) -> int:
            kind, n = (x >> 56, x & 0xFFFFFF) if x > 0 else (0, x)
            return {17: local, 1: self.reg, 2: self.globals}[kind].get(n, 0) if kind in (17, 1, 2) else n if kind else x

        def put(x: int, value: int) -> None:
            {17: local, 1: self.reg, 2: self.globals}[x >> 56][x & 0xFFFFFF] = value

        def end(i: int, stop_at_else: bool) -> int:
            depth = 0
            while True:
                code = ops[i][0] & 0x3FFFFFFF
                if depth == 0 and (code == 3 or stop_at_else and code == 5):
                    return i
                depth += (code in OPENS) - (code == 3)
                i += 1

        def block(i: int, stop: int) -> bool:
            passed, joined = True, False
            while i < stop:
                raw, a = ops[i]
                code = raw & 0x3FFFFFFF
                if code == 4:
                    last, start = end(i + 1, False), i + 1
                    while True:
                        middle = end(start, True)
                        if block(start, middle) or middle == last:
                            break
                        start = middle + 1
                    i = last + 1
                    continue
                if code == 6:
                    last = end(i + 1, False)
                    for n in range(get(a[1]), get(a[2])):
                        put(a[0], n)
                        block(i + 1, last)
                    i = last + 1
                    continue
                ok = self.step(code, a, get, put)
                ok = not ok if raw & 0x80000000 else ok
                passed = passed or ok if joined else ok
                joined = bool(raw & 0x40000000)
                if not joined and not passed:
                    return False
                i += 1
            return True

        return block(0, len(ops))

    def step(self, code: int, a: list[int], get, put) -> bool:
        math = {2105: lambda x, y: x + y, 2106: lambda x, y: x - y, 2107: lambda x, y: x * y, 2108: lambda x, y: int(x / y),
                2110: min, 2111: max}
        store = {2119: lambda x, y: x % y, 2120: lambda x, y: x + y, 2121: lambda x, y: x - y, 2122: lambda x, y: x * y, 2123: lambda x, y: int(x / y)}
        kind = "t" if code in (500, 520, 540, 560) else "p"
        if code in (30, 31, 32):
            x, y = get(a[0]), get(a[1])
            return {30: x >= y, 31: x == y, 32: x > y}[code]
        if code == 33:
            return get(a[1]) <= get(a[0]) < get(a[2])
        if code in (500, 501):
            self.slots.setdefault((kind, get(a[0])), {})[get(a[1])] = get(a[2])
        elif code in (520, 521):
            put(a[0], self.slots.get((kind, get(a[1])), {}).get(get(a[2]), 0))
        elif code in (540, 541, 560, 561):
            value = self.slots.get((kind, get(a[0])), {}).get(get(a[1]), 0)
            return value == get(a[2]) if code < 550 else value >= get(a[2])
        elif code in math:
            put(a[0], math[code](get(a[0]), get(a[1])))
        elif code in store:
            put(a[0], store[code](get(a[1]), get(a[2])))
        elif code == 2112:
            put(a[0], max(min(get(a[0]), get(a[2]) - 1), get(a[1])))
        elif code == 2133:
            put(a[0], get(a[1]))
        elif code == 2270:
            put(a[0], 1000)
        elif code == 2281:
            put(a[0], self.distance)
        elif code == 2204:
            put(a[0], self.faction)
        elif code == 2149:
            put(a[0], self.gold)
        elif code == 1529:
            self.gold -= get(a[1])
        elif code == 2060:
            self.menu = get(a[0])
        elif code in (1030, 1031):
            self.rest = [get(x) for x in a]
        elif code == 1:
            self.failed = False
            self.call(self.names[a[0] & 0xFFFFFF], [get(x) for x in a[1:]])
            return not self.failed
        else:
            assert code in IGNORED, f"operação {code} sem simulação: {a}"
        return True

    def script(self, name: str) -> None:
        """Como no jogo, a condição falsa solta no script chamado interrompe também quem o chamou."""
        self.failed = not self.run(parse(self.scripts[self.names.index(name)], 0)[0])

    def call(self, name: str, args: list[int]) -> None:
        if name in STUBS:
            assert args[0] == VILLAGE
            self.got[STUBS[name]] += args[1]
        elif name == "party_count_fit_for_battle":
            self.reg[0] = self.men
        elif name in ("process_village_raids", "village_set_state", v.TICK):
            if name == "village_set_state":
                self.slots["p", args[0]][35] = args[1]
            else:
                self.script(name)

    def option(self, name: str) -> tuple[list[Op], list[Op]]:
        for line in self.menus:
            if f" {name}  " in line:
                tokens = line[line.index(f" {name}  "):].split()
                conditions, at = parse(tokens, 1)
                return conditions, parse(tokens, at + 1)[0]
        raise AssertionError(name)

    def open(self) -> None:
        line = next(l for l in self.menus if l.startswith(v.HELP_MENU + " ")).split()
        ops, at = parse(line, 4)
        assert len(line) == at + 1 and int(line[at]) == 5
        self.run(ops)

    def shows(self, name: str) -> bool:
        return self.run(self.option(name)[0])

    def choose(self, name: str) -> None:
        assert self.shows(name), name
        self.run(self.option(name)[1])

    def ticks_to_rebuild(self) -> int:
        for n in range(1, 200):
            self.call("process_village_raids", [])
            if self.slots["p", VILLAGE][35] == 0:
                return n
        raise AssertionError("nunca reergueu")


def check(files: dict[str, bytes]) -> None:
    game = FakeGame(files)
    assert game.ticks_to_rebuild() == 101 and game.got["relation"] == 0, "sem ajuda, o ritmo do jogo não muda"

    game = FakeGame(files)
    assert game.shows("mno_cad_rebuild")
    game.open()
    assert [game.reg[n] for n in (5, 7, 8, 10, 11)] == [9, 841, 5, 29, 5], game.reg
    game.choose("mno_cad_rebuild_pay")
    assert game.gold == 5000 - 841 and game.got == {"relation": 3, "prosperity": 15}
    game.open()
    assert not game.shows("mno_cad_rebuild_pay") and not game.shows("mno_cad_rebuild_poor"), "pagaria duas vezes"
    assert game.menus[2 + 2 * game.menu].startswith(v.HELP_MENU + " "), "abre o menu errado"
    paid = game.ticks_to_rebuild()
    assert paid == 50 and game.slots["p", VILLAGE][v.PAID] == 0, "o próximo saque precisa aceitar pagamento"

    for men, expected in ((10, 51), (29, 51), (40, 35), (60, 26), (200, 26)):
        game = FakeGame(files, men=men)
        game.open()
        game.choose("mno_cad_rebuild_work")
        assert game.rest == [168, 5, 1]
        ticks = game.ticks_to_rebuild()
        assert ticks == expected, (men, ticks)
        assert game.rest == [0, 0, 0] and game.slots["t", HERO][v.WORKING] == 0, "continuaria parado"
        assert game.got["relation"] == ticks // 12 or game.got["relation"] == (ticks - 1) // 12

    game = FakeGame(files)
    game.open()
    game.choose("mno_cad_rebuild_pay")
    game.open()
    game.choose("mno_cad_rebuild_work")
    assert game.ticks_to_rebuild() == 26, "os dois juntos: uns 2 dias"

    for field, value in (("distance", 5), ("captive", 1)):
        game = FakeGame(files)
        game.open()
        game.choose("mno_cad_rebuild_work")
        game.distance, game.globals[411] = (5, 0) if field == "distance" else (0, 1)
        game.call("process_village_raids", [])
        game.distance, game.globals[411] = 0, 0
        assert game.ticks_to_rebuild() == 100, f"a obra andaria sem a tropa: {field}"

    game = FakeGame(files, men=9)
    game.gold = 10
    game.open()
    assert [game.shows(f"mno_cad_rebuild_{x}") for x in ("pay", "poor", "work", "few")] == [False, True, False, True]
    game = FakeGame(files, owner=300)
    assert game.shows("mno_cad_rebuild"), "vila do reino"
    game.faction = 18
    assert not game.shows("mno_cad_rebuild"), "vila de outro reino"
    game.slots["p", VILLAGE][7] = HERO
    assert game.shows("mno_cad_rebuild"), "vila própria sem reino"
    game.slots["p", VILLAGE][35] = 0
    assert not game.shows("mno_cad_rebuild"), "vila inteira"
    game.choose("mno_cad_rebuild_back")
    assert game.menus[2 + 2 * game.menu].startswith("menu_village ")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for name in aplicar.FILES:
            (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(Path(sys.argv[1]) / name, Path(tmp) / name)
        check(aplicar.edit({n: (Path(tmp) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: ritmo, pagamento, trabalho da tropa e limites da ajuda às vilas")
