"""Roda, numa cópia do mod, o script que dá experiência ao jogador e aos heróis numa batalha perdida.

Uso: python3 tests/test_derrota.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import HERO, FakeGame, Op, parse  # noqa: E402
import aplicar  # noqa: E402
import derrota as d  # noqa: E402

OURS, FALLEN, RECRUIT, KNIGHT, LORD, KLETHI = 0, 18, 50, 51, 300, 301
HEROES, LEVELS = {HERO, LORD, KLETHI}, {RECRUIT: 5, KNIGHT: 25, LORD: 40}


class FakeBattle(FakeGame):
    def __init__(self, files: dict[str, bytes], fallen: list[tuple[int, int]], ours: list[tuple[int, int]], part: int = 100):
        super().__init__(files)
        self.parties = {OURS: list(ours), FALLEN: list(fallen)}
        self.globals[374] = part
        self.xp: dict[int, int] = {}
        self.messages = 0

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 1650:
            put(a[0], len(self.parties[get(a[1])]))
        elif code in (1652, 1653):
            put(a[0], self.parties[get(a[1])][get(a[2])][code - 1652])
        elif code == 1507:
            return get(a[0]) in HEROES
        elif code == 2171:
            put(a[0], LEVELS[get(a[1])])
        elif code == 1062:
            self.xp[get(a[1])] = self.xp.get(get(a[1]), 0) + get(a[0])
        elif code == 1617:
            self.parties[get(a[0])] = []
        elif code == 1106:
            self.messages += 1
        else:
            return super().step(code, a, get, put)
        return True

    def lose(self) -> dict[int, int]:
        self.run(parse(self.scripts[self.names.index(d.LESSON)], 0)[0])
        return self.xp


def menu_ops(game: FakeGame, name: str) -> list[Op]:
    return parse(next(l for l in game.menus if l.startswith(name + " ")).split(), 4)[0]


def calls(game: FakeGame, ops: list[Op], name: str) -> list[int]:
    return [i for i, (code, a) in enumerate(ops) if code == 1 and a[0] & 0xFFFFFF == game.names.index(name)]


def check(files: dict[str, bytes]) -> None:
    alone, group = [(HERO, 1)], [(HERO, 1), (KLETHI, 1), (RECRUIT, 30)]
    enemies = [(RECRUIT, 10), (KNIGHT, 4)]  # 10 x 22 + 4 x 122 = 708; 75% na vitória = 531; um quarto = 132
    game = FakeBattle(files, enemies, alone)
    assert game.lose() == {HERO: 132} and game.messages == 1, game.xp
    game.lose()
    assert game.xp == {HERO: 132} and game.messages == 1, "pagaria duas vezes a mesma batalha"

    assert FakeBattle(files, enemies, group).lose() == {HERO: 66, KLETHI: 66}, "só heróis, em partes iguais"
    assert FakeBattle(files, enemies, alone, part=50).lose() == {HERO: 66}, "a parte do jogador na luta conta"
    assert FakeBattle(files, [(KNIGHT, 5000)], alone).lose() == {HERO: 7500}, "o teto do jogo vale aqui"

    for nothing in ([], [(LORD, 1)]):  # o jogo também não conta senhores na vitória
        game = FakeBattle(files, nothing, group)
        assert game.lose() == {} and game.messages == 0, "sem inimigo caído, sem ganho e sem aviso"

    ops = menu_ops(game, "menu_total_defeat")
    (at,), (removed,) = calls(game, ops, d.LESSON), calls(game, ops, "party_remove_all_companions")
    assert at < removed, "os heróis já teriam saído do grupo"
    ops = menu_ops(game, "menu_join_battle")
    (at,) = calls(game, ops, d.LESSON)
    assert ops[at - 1][0] == 5 and ops[at + 1][0] == 1301, "só ao perder ajudando um aliado, fora do serviço militar"
    everywhere = sum(l.count(f" 1 1 {d.SCRIPT + game.names.index(d.LESSON)} ") for l in game.menus)
    assert everywhere == 2, everywhere


if __name__ == "__main__":
    check(aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: experiência na derrota")
