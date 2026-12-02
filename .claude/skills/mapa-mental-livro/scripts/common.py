"""Utilidades compartilhadas: leitura do livro.json e paleta."""
import json, os, sys

PALETTE = ["#2E86AB", "#E07A5F", "#3D9970", "#8E6CB8", "#D4A017", "#C0392B", "#16A085", "#D35400"]
LIGHT = {"#2E86AB": "#E3F1F8", "#E07A5F": "#FBEAE4", "#3D9970": "#E2F3EA", "#8E6CB8": "#EFE8F6",
         "#D4A017": "#FBF3DC", "#C0392B": "#F8E1DE", "#16A085": "#DDF3EF", "#D35400": "#FBE6D6"}
NAVY = "#1F2A44"


def workdir():
    d = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
    if not os.path.exists(os.path.join(d, "livro.json")):
        sys.exit(f"livro.json não encontrado em {d}")
    return d


def load(d):
    with open(os.path.join(d, "livro.json"), encoding="utf-8") as f:
        data = json.load(f)
    for m in data["mapas"]:
        m.setdefault("emoji", "🧠")
        m.setdefault("grupo", "")
        m.setdefault("img", {})
    return data


def is_leaf(n):
    return isinstance(n, str)


def title_of(n):
    return n if is_leaf(n) else n[0]


def children(n):
    return [] if is_leaf(n) else n[1]
