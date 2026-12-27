"""O motivo anotado na página do nobre é o da mudança que aconteceu, e não um motivo velho nem um palpite.

Uso: python3 tests/test_relacoes.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import FakeGame, parse  # noqa: E402
import aplicar  # noqa: E402
import relacoes as r  # noqa: E402

NOBLE, OTHER, PLAYER = 300, 301, 0
CHANGE, BETWEEN = r.CHANGERS


class FakeCourt(FakeGame):
    """Guarda os motivos escritos; o resto do que o jogo faz com a relação não importa aqui."""

    def __init__(self, files: dict[str, bytes]):
        super().__init__(files)
        self.texts = files["quick_strings.txt"].decode("latin1").split("\n")[1:]
        self.said, self.notes, self.reads = {}, [], 0
        self.globals[115] = NOBLE

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code in (21, 22):
            put(a[0], self.args[code - 21])
        elif code == 23:
            put(a[0], self.args[get(a[1]) - 1])
        elif code == 2320:
            self.said[get(a[0])] = self.texts[get(a[1])].split()[0]
        elif code == 1117:
            self.notes.append(self.said[36])
        elif code in (2322, 2173, 2190, 2204, 1106, 2325, 2341, 2343):
            put(a[0], 0) if code in (2173, 2190, 2204) else None
        else:
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name in r.CHANGERS:
            before = getattr(self, "args", None)
            self.args = args
            self.script(name)
            self.args = before
        else:
            self.reads += 1
            self.reg[0] = self.reads  # a relação lida depois difere da de antes, senão o jogo não avisa a mudança


def check_reasons(files: dict[str, bytes]) -> None:
    game = FakeCourt(files)
    game.slots["t", PLAYER][r.WHY] = r.NUMBER["marshal"]
    game.call(BETWEEN, [NOBLE, OTHER, 5])
    assert not game.notes, "anotou uma mudança entre dois nobres"
    game.call(CHANGE, [NOBLE, 3])
    assert game.notes == ["qstr_rel_unknown"], f"motivo que não é desta mudança: {game.notes}"

    game = FakeCourt(files)
    game.slots["t", PLAYER][r.WHY] = r.NUMBER["marshal"]
    game.call(BETWEEN, [PLAYER, NOBLE, 5])
    assert game.notes == ["qstr_rel_marshal"], f"perdeu o motivo verdadeiro: {game.notes}"


def check_talk(files: dict[str, bytes]) -> None:
    """Toda fala que muda a relação diz o motivo; sem regra própria, foi a conversa."""
    game = FakeCourt(files)
    tags = {r.SCRIPT + game.names.index(n) for n in r.CHANGERS}
    kinds = set()
    for line in files["conversation.txt"].decode("latin1").split("\n"):
        t = line.split()
        if not t or not t[0].startswith("dlga_"):
            continue
        conditions, at = parse(t, 3)
        for ops in (conditions, parse(t, at + 2)[0]):
            for i, (code, a) in enumerate(ops):
                if code == 1 and a[0] in tags:
                    before, b = ops[i - 1]
                    assert before == 500 and b[:2] == [r.PLAYER, r.WHY], f"fala sem motivo: {t[0]}"
                    kinds.add(b[2])
    assert r.NUMBER.get("talk") in kinds and len(kinds) > 10


if __name__ == "__main__":
    originals = {n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}
    changed = aplicar.edit(originals, [])
    for check in (check_talk, check_reasons):
        check(changed)
    print("ok: motivo das relações é o da mudança que aconteceu")
