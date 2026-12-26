"""Roda, numa cópia do mod, o script que dá experiência ao jogador e aos heróis numa batalha perdida.

Uso: python3 tests/test_derrota.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import HERO, FakeGame, Op, parse  # noqa: E402
import aplicar  # noqa: E402
import derrota as d  # noqa: E402

OURS, BEFORE, FALLEN, RECRUIT, KNIGHT, LORD, KLETHI = 0, 9, 18, 50, 51, 300, 301
HEROES, LEVELS = {HERO, LORD, KLETHI}, {RECRUIT: 5, KNIGHT: 25, LORD: 40}


class FakeBattle(FakeGame):
    def __init__(self, files: dict[str, bytes], fallen: list[tuple[int, int]], ours: list[tuple[int, int]], part: int = 100,
                 before: list[tuple[int, int]] | None = None):
        super().__init__(files)
        self.parties = {OURS: list(ours), BEFORE: list(before or ours), FALLEN: list(fallen)}
        self.globals[374] = part
        self.xp: dict[int, int] = {}
        self.messages, self.group_xp = 0, 0

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 1650:
            put(a[0], len(self.parties[get(a[1])]))
        elif code in (1652, 1653):
            put(a[0], self.parties[get(a[1])][get(a[2])][code - 1652])
        elif code == 1601:
            put(a[0], sum(size for _, size in self.parties[get(a[1])]))
        elif code == 21:
            put(a[0], FALLEN)
        elif code == 2136:
            put(a[0], get(a[1]))  # o pior sorteio da vitória
        elif code == 1674:
            self.group_xp += get(a[1])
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


def worst_victory(files: dict[str, bytes], fallen: list[tuple[int, int]], ours: list[tuple[int, int]], part: int = 100) -> dict[int, float]:
    """Parte do jogador e de cada herói no menor bônus que o script do próprio jogo dá numa vitória com o mesmo grupo.

    Divisão lida no mb_warband.exe 1.174 (0x5490f0): o jogador vale 10 partes, cada herói 3 e cada soldado 1.
    """
    game = FakeBattle(files, fallen, ours, part)
    members = game.reg[0] = sum(size for _, size in ours)
    script = parse(game.scripts[game.names.index("party_give_xp_and_gold")], 0)[0]
    paid = next(i for i, (code, _) in enumerate(script) if code == 1674)
    game.run([op for op in script[:paid + 1] if op[0] != 1])
    parts = {troop: (10 if i == 0 else 3) if troop in HEROES else size for i, (troop, size) in enumerate(ours)}
    return {troop: game.group_xp * p / sum(parts.values()) for troop, p in parts.items() if troop in HEROES}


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

    assert FakeBattle(files, enemies, group).lose() == {HERO: 30, KLETHI: 9}, "só heróis, com os pesos do jogo: 10 e 3 em 43"
    left = FakeBattle(files, enemies, alone, before=group)
    assert left.lose() == {HERO: 30}, "perder a tropa não pode aumentar a parte de quem sobra"
    for ours in (alone, group, [(HERO, 1), (KLETHI, 1)], [(HERO, 1), (RECRUIT, 150)]):
        for fallen in (enemies, [(RECRUIT, 1)], [(KNIGHT, 80)], [(KNIGHT, 5000)]):
            for part in (10, 50, 100):
                got = FakeBattle(files, fallen, ours, part).lose()
                for troop, best in worst_victory(files, fallen, ours, part).items():
                    assert got.get(troop, 0) <= best / 2, (ours, fallen, part, got, best)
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
