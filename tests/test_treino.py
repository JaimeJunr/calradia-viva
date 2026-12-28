"""Roda, numa cópia do mod, o que acontece com os aldeões treinados: ficam na vila e saem primeiro para ajudar.

Uso: python3 tests/test_treino.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_aldeoes import FARMER, HELP, VILLAGE, WOMAN, FakeVillage  # noqa: E402
from test_vilas import parse  # noqa: E402
import aldeoes as a_  # noqa: E402
import aplicar  # noqa: E402

RECRUIT, CULTURE, QUEST = 46, 7, 38


class FakeSchool(FakeVillage):
    def __init__(self, files: dict[str, bytes], relation: int = 25, people: int = 60):
        super().__init__(files, relation, people)
        self.slots["p", VILLAGE][19] = CULTURE
        self.slots["f", CULTURE] = {41: RECRUIT}
        self.slots["q", QUEST] = {10: 6}
        self.elder_goods = 0

    def step(self, code: int, a: list[int], get, put) -> bool:
        if code == 526:
            put(a[0], self.slots["q", get(a[1])].get(get(a[2]), 0))
        elif code == 1617:
            assert get(a[0]) != VILLAGE
        elif code == 2136:
            put(a[0], 99)
        elif code != 1543:
            return super().step(code, a, get, put)
        return True

    def call(self, name: str, args: list[int]) -> None:
        if name == "end_quest":
            self.slots["q", args[0]] = {}
        super().call(name, args)

    def wins(self) -> None:
        line = next(l for l in self.menus if l.startswith("menu_train_peasants_against_bandits_success ")).split()
        self.run(parse(line, 4)[0])

    def trained(self, party: int) -> int:
        return self.members.get(party, {}).get(RECRUIT, [0, 0])[0]


def check(files: dict[str, bytes]) -> None:
    game = FakeSchool(files)
    game.wins()
    assert game.members[VILLAGE] == {FARMER: [34, 0], WOMAN: [20, 0], RECRUIT: [6, 0]}, game.members[VILLAGE]
    assert game.got["relation"] == 4 and game.messages == 1 and game.reg[5] == 6, "o resto da vitória não muda"

    few = FakeSchool(files, people=3)
    few.wins()
    assert few.trained(VILLAGE) == 6 and FARMER not in few.members[VILLAGE], "vila quase vazia"
    lost = FakeSchool(files)
    lost.slots["f", CULTURE] = {}
    lost.wins()
    assert lost.size(VILLAGE) == 60 and lost.messages == 0, "sem recruta conhecido, ninguém some nem vira o jogador"

    for relation, limit in ((0, 8), (20, 14), (40, 20)):
        game = FakeSchool(files, relation)
        game.wins()
        assert game.attack() == limit, "vem gente melhor, não mais gente"
        assert game.trained(HELP) == 6 and game.trained(VILLAGE) == 0, "os treinados saem primeiro"
        assert game.members[HELP][FARMER][0] > 0, "o resto vem dos outros moradores"

    game = FakeSchool(files, 0)
    game.members[VILLAGE][RECRUIT] = [11, 2]
    assert game.attack() == 8 and game.trained(HELP) == 8 and game.trained(VILLAGE) == 3, "não passa do limite"

    game = FakeSchool(files)
    game.wins()
    game.attack()
    game.members[HELP] = {RECRUIT: [4, 0], FARMER: [5, 0]}
    game.attached.clear()
    game.call(a_.RETURN, [])
    assert game.trained(VILLAGE) == 4, "quem sobrou volta, quem morreu some"


if __name__ == "__main__":
    check(aplicar.edit({n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}, []))
    print("ok: treinados ficam na vila, saem primeiro e podem morrer")
