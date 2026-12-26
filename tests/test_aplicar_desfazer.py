"""Aplica, reaplica e desfaz numa cópia temporária do mod; nunca toca no mod instalado.

Uso: python3 tests/test_aplicar_desfazer.py PASTA_COM_O_MOD_ORIGINAL
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import aplicar  # noqa: E402


def run(*args: str) -> str:
    done = subprocess.run([sys.executable, str(ROOT / "aplicar.py"), *args], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def contents(folder: Path) -> dict[str, bytes]:
    return {name: (folder / name).read_bytes() for name in aplicar.FILES}


def main(original: Path) -> None:
    before = contents(original)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)
        for name in aplicar.FILES:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(original / name, copy / name)
        assert "aplicado em" in run("--mod", tmp)
        applied = contents(copy)
        assert all(applied[name] != before[name] for name in aplicar.FILES), "algum arquivo não mudou"
        assert "já aplicado" in run("--mod", tmp) and contents(copy) == applied, "a segunda vez mudou algo"
        assert "desfeito" in run("--desfazer", "--mod", tmp) and contents(copy) == before, "desfazer não voltou ao original"
    print(f"ok: {len(before)} arquivos aplicados, reaplicados e desfeitos")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
