"""As anotações antigas entram na lista uma vez só, e sem elas nada muda."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import companheiros as c  # noqa: E402

TEXTS = {key: i for i, (key, *_) in enumerate(c.TEXTS)}


def write_ops(old: c.Old) -> c.Ops:
    return dict(c.script_ops(TEXTS, 1, 2, old))[c.WRITE]


assert write_ops([]) == write_ops([(248, 28, 0)])[len(c.bring_old([(248, 28, 0)])):]
ops = c.bring_old([(248, 28, 0), (245, 55, 1)])
assert ops[1] == (540, c.PLAYER, c.BROUGHT, 0) and (500, c.PLAYER, c.BROUGHT, 1) in ops, "traria de novo a cada 2 horas"
assert (540, c.TROOP + 245, c.SEEN, 0) in ops, "passaria por cima de uma notícia mais nova"
assert sum(op[0] == 4 for op in ops) == sum(op[0] == 3 for op in ops)
print("ok: anotações antigas entram uma vez, sem apagar notícia nova")
