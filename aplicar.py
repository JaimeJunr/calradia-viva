"""Calradia Viva: complemento em português para o Diplomacy 4.litdum (Mount & Blade: Warband).

Anotações de viagem, companheiros procurados, memória das relações, comparação de itens, avisos das suas terras,
socorro da guarnição, recados, pista dos bandidos, ajuda às vilas pilhadas, experiência na derrota,
aldeões em armas, guarda de mercenários, pista ao inimigo, missões de gado, treino dos aldeões e emboscadas.

Uso: aplicar.py [--desfazer] [--mod PASTA]
A Steam pode trocar os arquivos ao atualizar o mod; rode de novo para refazer.
O caderno usa a página "Diplomacy Mod" dos conceitos do jogo: criar página nova
poderia dar problema com as partidas já salvas.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import aldeoes
import avisos
import companheiros
import comparar_itens
import derrota
import emboscada
import gado
import guarda
import pista
import recados
import relacoes
import socorro
import treino
import vilas

# Fora do repositório: aqui ficam os arquivos originais do mod, que não são nossos para publicar.
STATE_DIR = Path.home() / ".local/share/warband-pt/calradia-viva"
STEAM_LIBRARIES = Path.home() / ".local/share/Steam/steamapps/libraryfolders.vdf"
MOD_IN_LIBRARY = "steamapps/workshop/content/48700/1518700104"  # Warband, Diplomacy 4.litdum
QUICK_PT = "languages/pt/quick_strings.csv"
INFO_PT = "languages/pt/info_pages.csv"
GAME_PT = "languages/pt/game_strings.csv"
QUESTS_PT = "languages/pt/quests.csv"
MENUS_PT = "languages/pt/game_menus.csv"
FILES = ["scripts.txt", "conversation.txt", "menus.txt", "quick_strings.txt", QUICK_PT, INFO_PT, GAME_PT, "quests.txt", QUESTS_PT, MENUS_PT]

QSTR, REG, PLAYER = 1585267068834414592, 72057594037927936, 360287970189639680
CURRENT_TOWN = 144115188075856213
# s36 não apareceu em nenhum arquivo do mod (25/12/2026).
S_JOBS = 36
PAGE = 0
# O jogo aceita 8 linhas por página; a 6 é a lista de pretendentes. As outras eram de versões antigas.
OLD_JOBS, BOOKS, RANSOM, OLD_MARKET = 0, 4, 5, 7
# Serviços e preços ficam na página de cada cidade (Notas). O jogo só usa a linha 1 dela.
TOWN_JOBS, TOWN_MARKET = 4, 5

TEXTS = [
    ("cad_jobs_head", "Work_I_heard_of_in_{s36}:", "Serviços de que ouvi falar em {s36}:"),
    ("cad_jobs_line", "{s36}^-_{s7}_{s9}{s10}", "{s36}^- {s7} {s9}{s10}"),
    ("cad_jobs_note", "{s36}", "{s36}"),
    ("cad_empty", "{s38}", "{s38}"),
    ("cad_where", "Work_and_prices_of_{s37}_are_kept_on_its_own_page_in_the_notes.", "Os serviços e preços de {s37} ficam anotados na página do lugar, em Notas, Locais."),
    ("cad_books", "Book_merchants:_{s11}.", "Mercadores de livros: {s11}."),
    ("cad_ransom", "Ransom_brokers:_{s11}.", "Agenciadores de resgates: {s11}."),
    ("cad_market", "Prices_in_{s36}:_{s2}", "Preços em {s36}: {s2}"),
    *comparar_itens.TEXTS,
    *avisos.TEXTS,
    *socorro.TEXTS,
    *recados.TEXTS,
    *relacoes.TEXTS,
    *companheiros.TEXTS,
    *vilas.TEXTS,
    *derrota.TEXTS,
    *recados.PLAN_TEXTS,
    *aldeoes.TEXTS,
    *guarda.TEXTS,
    *pista.TEXTS,
    *recados.HELP_TEXTS,
    *gado.TEXTS,
    *treino.TEXTS,
    *emboscada.TEXTS,
]
PT_FIX = {
    INFO_PT: {"ip_dplmc_info": "Anotações de viagem e Diplomacia"},
    GAME_PT: {
        "str_over": "lá",
        "str__but_he_is_holding_there_as_a_prisoner_at_dungeon_of_s13":
            " Mas {reg4?ela:ele} está {reg4?presa:preso} no calabouço.",
        "str_s8_in_s12": "{s8} em {s12}",
        "str__has_put_together_a_bounty_on_some_bandits_who_have_been_attacking_travellers_in_the_area":
            " oferece recompensa por bandidos que atacam viajantes na região.",
        "str__is_looking_for_a_way_to_avoid_an_impending_war":
            " procura um jeito de evitar uma guerra que está para começar.",
        "str__may_need_help_rescuing_an_imprisoned_family_member":
            " talvez precise de ajuda para libertar um parente preso.",
    },
}
BLOCK = {4: 1, 6: 1, 7: 1, 11: 1, 12: 1, 3: -1}


def walk(tokens: list[bytes], start: int, count: int) -> int:
    """Passa por `count` operações e devolve onde terminam; os blocos têm de fechar."""
    i, depth = start, 0
    for _ in range(count):
        depth += BLOCK.get(int(tokens[i]), 0)
        i += 2 + int(tokens[i + 1])
    if depth:
        raise SystemExit(f"blocos abertos: {depth}, em {tokens[0][:60]!r}")
    return i


def encode(*items: tuple[int, ...]) -> tuple[int, list[bytes]]:
    return len(items), [str(x).encode() for op, *args in items for x in (op, len(args), *args)]


def insert(line: bytes, count_at: int, new: tuple[int, list[bytes]], after: list[bytes] | None = None) -> bytes:
    """Põe operações no fim do bloco cuja contagem está em `count_at`, ou logo depois de `after`."""
    raw = line.split(b" ")
    idx = [i for i, x in enumerate(raw) if x.strip()]
    tokens = [raw[i].strip() for i in idx]
    count = int(tokens[count_at])
    end = walk(tokens, count_at + 1, count)
    at = end
    if after:
        hits = [i for i in range(count_at + 1, end) if tokens[i:i + len(after)] == after]
        if len(hits) != 1:
            raise SystemExit(f"o mod mudou: ponto não encontrado em {tokens[0]!r}")
        at = hits[0] + len(after)
    added, new_tokens = new
    pos = idx[at] if at < len(idx) else len(raw) - 1
    raw[pos:pos] = new_tokens
    raw[idx[count_at]] = str(count + added).encode()
    out = b" ".join(raw)
    if walk(out.split(), count_at + 1, count + added) != end + len(new_tokens):
        raise SystemExit(f"contagem errada depois da mudança em {tokens[0]!r}")
    return out


def find(lines: list[bytes], prefix: str) -> int:
    hits = [i for i, l in enumerate(lines) if l.startswith(prefix.encode() + b" ")]
    if len(hits) != 1:
        raise SystemExit(f"esperava 1 linha {prefix!r}, achei {len(hits)}")
    return hits[0]


def consequence_at(line: bytes) -> int:
    """Linha: id, flags, estado, nº de condições, condições, texto, próximo estado, nº de operações."""
    tokens = line.split()
    return walk(tokens, 4, int(tokens[3])) + 2


def note(slot: int, text: int) -> tuple[int, ...]:
    return (1092, PAGE, slot, text, 1)  # add_info_page_note_from_sreg, com a data


def town_note(slot: int, text: int) -> tuple[int, ...]:
    return (1119, CURRENT_TOWN, slot, text, 1)  # add_party_note_from_sreg, com a data


def wipe(slot: int, q: dict[str, int]) -> list[tuple[int, ...]]:
    """Limpa na página de viagem a linha que mudou de lugar."""
    return [(2319, 38), (1092, PAGE, slot, q["cad_empty"], 0)]


def tell_where(q: dict[str, int]) -> list[tuple[int, ...]]:
    return [(2330, 37, CURRENT_TOWN), (1106, q["cad_where"])]


def add_texts(raw: bytes) -> tuple[bytes, dict[str, int]]:
    lines = raw.split(b"\n")
    eol = b"\r" if lines[0].endswith(b"\r") else b""
    body = [l for l in lines[1:] if l.strip()]
    total = int(lines[0])
    if len(body) != total:
        raise SystemExit(f"textos: declarados {total}, lidos {len(body)}")
    ids = {name: QSTR + total + i for i, (name, _, _) in enumerate(TEXTS)}
    body += [f"qstr_{name} {en}".encode() + eol for name, en, _ in TEXTS]
    return b"\n".join([str(total + len(TEXTS)).encode() + eol, *body, b""]), ids


def add_bandit_clue(raw: bytes) -> bytes:
    lines = raw.split(b"\n")
    at = find(lines, "get_manhunt_information_to_s15") + 1
    # 1113 = add_quest_note_from_sreg: linha 3 da missão, livre e limpa quando ela acaba.
    lines[at] = insert(lines[at], 0, encode((1113, 1224979098644774912, 3, 15, 1)),
                       after=[b"2320", b"2", b"15", b"216172782113785939"])
    return b"\n".join(lines)


def add_talk_notes(raw: bytes, q: dict[str, int]) -> bytes:
    traveler = "dlga_tavern_traveler_{}_location_tell:tavern_traveler_pretalk"
    talk = {
        "dlga_tavernkeeper_job_ask:tavernkeeper_job_search":
            encode((2330, S_JOBS, CURRENT_TOWN), (2320, S_JOBS, q["cad_jobs_head"]), *tell_where(q)),
        "dlga_tavernkeeper_job_result:tavernkeeper_job_search":
            encode((2320, S_JOBS, q["cad_jobs_line"]), town_note(TOWN_JOBS, q["cad_jobs_note"]),
                   *wipe(OLD_JOBS, q)),
        traveler.format("bookseller"): encode(note(BOOKS, q["cad_books"])),
        traveler.format("ransom_broker"): encode(note(RANSOM, q["cad_ransom"])),
    }
    lines = raw.split(b"\n")
    for key, new in talk.items():
        at = find(lines, key)
        lines[at] = insert(lines[at], consequence_at(lines[at]), new)
    return b"\n".join(lines)


def add_inventory_owner(raw: bytes) -> bytes:
    """Marca de quem é o inventário aberto pela conversa e desmarca na fala seguinte."""
    lines = raw.split(b"\n")
    for opens, closes in comparar_itens.OTHER_INVENTORY:
        for key, item in ((opens, comparar_itens.OWNER_OPENS), (closes, comparar_itens.OWNER_CLOSES)):
            hits = [i for i, l in enumerate(lines) if l.startswith(key.encode() + b" ")]
            if not hits:
                raise SystemExit(f"o mod mudou: fala {key!r} não encontrada")
            for at in hits:  # o mod repete a fala de volta do companheiro
                lines[at] = insert(lines[at], consequence_at(lines[at]), encode(item))
    return b"\n".join(lines)


def add_market_note(raw: bytes, q: dict[str, int]) -> bytes:
    lines = raw.split(b"\n")
    at = find(lines, "menu_town_trade_assessment")
    lines[at] = insert(lines[at], 4, encode((2330, S_JOBS, CURRENT_TOWN), town_note(TOWN_MARKET, q["cad_market"]),
                                              *wipe(OLD_MARKET, q), *tell_where(q)))
    return b"\n".join(lines)


def fix_portuguese(raw: bytes, fixes: dict[str, str]) -> bytes:
    rows = raw.decode("utf-8").split("\n")
    for key, text in fixes.items():
        hits = [i for i, r in enumerate(rows) if r.lstrip("\ufeff").startswith(key + "|")]
        if len(hits) != 1:
            raise SystemExit(f"tradução {key}: achei {len(hits)}")
        row = rows[hits[0]]
        rows[hits[0]] = ("\ufeff" if row.startswith("\ufeff") else "") + f"{key}|{text}" + ("\r" if row.endswith("\r") else "")
    return "\n".join(rows).encode()


def old_companions(folder: Path) -> companheiros.Old:
    """Companheiros já anotados pela versão antiga: [[companheiro, lugar, preso], ...]. Opcional."""
    path = folder / "companheiros-antigos.json"
    return [tuple(row) for row in json.loads(path.read_text())] if path.exists() else []


def edit(files: dict[str, bytes], old: companheiros.Old) -> dict[str, bytes]:
    quick, q = add_texts(files["quick_strings.txt"])
    rows = "".join(f"qstr_{name}|{pt}\r\n" for name, _, pt in TEXTS).encode()
    ids = [l.split(b" ")[0] for l in files["quick_strings.txt"].split(b"\n")[1:]]
    q_game = {k: 1585267068834414592 + ids.index(v) for k, v in
              (("looted", b"qstr_The_village_of_{s1}_"), ("besieged", b"qstr_{s1}_has_been_besieg"))}
    scripts = comparar_itens.add_comparison(add_bandit_clue(files["scripts.txt"]), q)
    scripts = avisos.add_alerts(scripts, q, q_game, insert, encode, comparar_itens.body)
    scripts, menus = socorro.add_relief(scripts, add_market_note(files["menus.txt"], q), q, insert, encode, comparar_itens.body)
    talk = add_inventory_owner(add_talk_notes(files["conversation.txt"], q))
    scripts, talk = recados.add_messages(scripts, talk, q, insert, encode, comparar_itens.body, find)
    scripts, menus, talk = relacoes.add_memory(scripts, menus, talk, q, insert, encode, walk)
    scripts, talk = companheiros.add_list(scripts, talk, q, insert, encode, comparar_itens.body, find, consequence_at, old)
    scripts, menus = vilas.add_help(scripts, menus, q, insert, encode, comparar_itens.body)
    scripts, menus = derrota.add_lesson(scripts, menus, q, insert, encode, comparar_itens.body, find)
    scripts, menus = aldeoes.add_villagers(scripts, menus, q, insert, encode, comparar_itens.body, find)
    scripts, talk = guarda.add_guards(scripts, talk, q, insert, encode, comparar_itens.body, find)
    scripts, talk = pista.add_tips(scripts, talk, q, insert, encode, comparar_itens.body, find)
    menus, talk = gado.add_herding(scripts, menus, talk, q, insert, encode, find, consequence_at)
    menus = treino.add_training(menus, q, insert, encode, find)
    scripts, talk = emboscada.add_ambush(scripts, talk, q, insert, encode, comparar_itens.body, find, consequence_at)
    return {
        "scripts.txt": scripts,
        "conversation.txt": talk,
        "menus.txt": menus,
        "quick_strings.txt": quick,
        QUICK_PT: files[QUICK_PT].rstrip(b"\r\n") + b"\r\n" + rows,
        INFO_PT: fix_portuguese(files[INFO_PT], PT_FIX[INFO_PT]),
        GAME_PT: fix_portuguese(files[GAME_PT], PT_FIX[GAME_PT]),
        "quests.txt": companheiros.name_quest(files["quests.txt"]),
        QUESTS_PT: companheiros.name_quest_pt(files[QUESTS_PT]),
        MENUS_PT: vilas.add_portuguese(files[MENUS_PT], {**vilas.MENU_TEXTS, **gado.MENU_TEXTS}),
    }


def find_mod() -> Path:
    """Procura o mod em todas as bibliotecas da Steam."""
    listed = STEAM_LIBRARIES.read_text() if STEAM_LIBRARIES.exists() else ""
    found = [p for lib in re.findall(r'"path"\s+"([^"]+)"', listed) if (p := Path(lib) / MOD_IN_LIBRARY).is_dir()]
    if len(found) != 1:
        sys.exit(f"esperava achar o Diplomacy 4.litdum em 1 biblioteca da Steam, achei {len(found)}; use --mod PASTA")
    return found[0]


def sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def write(mod: Path, files: dict[str, bytes]) -> None:
    for name, content in files.items():
        (mod / (name + ".novo")).write_bytes(content)
    for name in files:
        os.replace(mod / (name + ".novo"), mod / name)


def undo(mod: Path, now: dict[str, bytes], state: Path) -> None:
    saved = json.loads(state.read_text())
    changed = [f for f in FILES if sha(now[f]) != saved["depois"][f]]
    if changed:
        sys.exit(f"não desfaço: mudaram depois da aplicação: {changed}")
    write(mod, {f: (Path(saved["originais"]) / f).read_bytes() for f in FILES})
    print("desfeito")


def update(mod: Path, now: dict[str, bytes], state: Path) -> None:
    """Refaz a mudança a partir dos originais guardados; desfazer continua voltando a eles."""
    saved = json.loads(state.read_text())
    keep = Path(saved["originais"])
    for name in set(FILES) - set(saved["depois"]):  # arquivo que esta versão passou a mudar: o de agora é o original
        (keep / name).parent.mkdir(parents=True, exist_ok=True)
        (keep / name).write_bytes(now[name])
        saved["depois"][name] = sha(now[name])
    new = edit({f: (keep / f).read_bytes() for f in FILES}, old_companions(state.parent))
    if new == now:
        print("já aplicado")
        return
    changed = [f for f in FILES if sha(now[f]) != saved["depois"][f]]
    if changed:
        sys.exit(f"não atualizo: mudaram depois da aplicação: {changed}")
    state.write_text(json.dumps({**saved, "depois": {f: sha(c) for f, c in new.items()}}, indent=1))
    write(mod, new)
    print("atualizado em", mod)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--desfazer", action="store_true")
    parser.add_argument("--mod", type=Path, help="padrão: o mod instalado pela Steam")
    args = parser.parse_args()
    args.mod = args.mod or find_mod()
    real = args.mod.resolve().as_posix().endswith(MOD_IN_LIBRARY)
    if real and subprocess.run(["pgrep", "-f", r"mb_warband\.exe"], stdout=subprocess.DEVNULL).returncode == 0:
        sys.exit("o jogo está aberto; feche antes")
    now = {f: (args.mod / f).read_bytes() for f in FILES}
    state = STATE_DIR / "estado.json" if real else args.mod / "estado-teste.json"
    if args.desfazer:
        undo(args.mod, now, state)
        return
    if b"qstr_cad_jobs_head" in now["quick_strings.txt"]:
        update(args.mod, now, state)
        return
    new = edit(now, old_companions(state.parent))
    state.parent.mkdir(parents=True, exist_ok=True)
    keep = state.parent / f"originais-{sha(b''.join(now.values()))[:8]}"
    for name, content in now.items():
        (keep / name).parent.mkdir(parents=True, exist_ok=True)
        (keep / name).write_bytes(content)
    state.write_text(json.dumps({"originais": str(keep), "depois": {f: sha(c) for f, c in new.items()}}, indent=1))
    write(args.mod, new)
    print("aplicado em", args.mod)


if __name__ == "__main__":
    main()
