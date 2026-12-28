"""Aldeões treinados na missão "Treinar os Aldeões" ficam na vila como recrutas do reino.

No jogo, o treino não deixa nada além da relação. A ideia é a do mod Diplado (só a ideia: ele não tem licença).
Vale em qualquer vila. Nas do jogador, `aldeoes.py` chama os treinados primeiro, sem aumentar o limite de gente.
"""
from collections.abc import Callable

from vilas import CURRENT_TOWN, GREEN, L, PLAYER, REG, Ops

QUEST = 504403158265495552 + 38
AMOUNT = 10  # na missão: quantos aldeões treinar
CULTURE, FIRST_RECRUIT = 19, 41  # espaços do próprio jogo: cultura da vila e a tropa mais baixa da cultura
FARMERS = (PLAYER + 25, PLAYER + 30)  # um tipo de lavrador por região
S_VILLAGE, TRAINED = 37, REG + 5
TEXTS = [
    ("trained_stay", "The_{reg5}_villagers_you_trained_will_stand_guard_over_{s37}.", "Os {reg5} aldeões que você treinou ficarão de guarda em {s37}."),
]


def recruit_of(target: int, village: int) -> Ops:
    return [(521, target, village, CULTURE), (522, target, target, FIRST_RECRUIT)]


def stay_home(q: dict[str, int]) -> Ops:
    recruit, left, farmer, men = map(L, range(20, 24))
    return [
        (4,), *recruit_of(recruit, CURRENT_TOWN), (32, recruit, PLAYER),
        (526, TRAINED, QUEST, AMOUNT), (32, TRAINED, 0), (2133, left, TRAINED),
        (6, farmer, *FARMERS), (1631, men, CURRENT_TOWN, farmer), (2110, men, left), (32, men, 0),
        (1615, CURRENT_TOWN, farmer, men), (2106, left, men), (3,),
        (1610, CURRENT_TOWN, recruit, TRAINED), (2330, S_VILLAGE, CURRENT_TOWN), (1106, q["trained_stay"], GREEN), (3,),
    ]


def add_training(menus: bytes, q: dict[str, int], insert: Callable, encode: Callable, find: Callable) -> bytes:
    rows = menus.split(b"\n")
    at = find(rows, "menu_train_peasants_against_bandits_success")
    # Antes do fim da missão: depois dele o número de treinados pode não estar mais lá.
    rows[at] = insert(rows[at], 4, encode(*stay_home(q)), after=encode((1617, 648518346341351425))[1])
    return b"\n".join(rows)
