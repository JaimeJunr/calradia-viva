"""Nenhum script nosso pode falhar: no Warband, a condição falsa fora de um bloco também interrompe o script que o chamou.

Foi assim que `cad_tip_battle` impediu todas as batalhas do mapa de acabarem, em 26/12/2026.

Uso: python3 tests/test_scripts_nao_falham.py PASTA_COM_O_MOD_ORIGINAL
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vilas import OPENS, parse  # noqa: E402
import aplicar  # noqa: E402

NEG_OR = 0xC0000000
# Só o que comprovadamente nunca é condição pode ficar solto; operação nova precisa entrar aqui de propósito.
SAFE = {3, 5, 21, 22, 23, 1570, 1617, 2703, 2704, 2705, 2708, 2718, 2720, 500, 501, 520, 521, 522, 1106, 1529, 1601, 1609, 1620, 1639, 1640, 1642, 1643, 1650, 1651, 1669, 1100, 1103, 1105, 1610, 1625,
        1652, 1653, 1656, 2075, 2133, 2149, 2170, 2173, 2190, 2204, 2270, 2281, 2320, 2322, 2330, 2319, 2136, *range(2105, 2113), *range(2119, 2124)}


def check(files: dict[str, bytes], original: bytes) -> None:
    lines = files["scripts.txt"].decode("latin1").split("\n")
    names = [l.split()[0] for l in lines[2::2] if l.strip()]
    ours = set(names) - {l.split()[0] for l in original.decode("latin1").split("\n")[2::2] if l.strip()}
    assert ours, "nenhum script nosso encontrado"
    wrong = []
    for name in sorted(ours):
        depth = 0
        for raw, args in parse(lines[3 + 2 * names.index(name)].split(), 0)[0]:
            code = raw & ~NEG_OR
            depth -= code == 3
            if depth == 0 and code not in OPENS:
                called = names[args[0] & 0xFFFFFF] if code == 1 else ""
                if raw & NEG_OR or called.startswith("cf_") or code != 1 and code not in SAFE:
                    wrong.append((name, raw, called))
            depth += code in OPENS
    assert not wrong, f"podem interromper quem os chama: {wrong}"


if __name__ == "__main__":
    originals = {n: (Path(sys.argv[1]) / n).read_bytes() for n in aplicar.FILES}
    check(aplicar.edit(originals, []), originals["scripts.txt"])
    print("ok: nenhum script nosso interrompe os do jogo")
