"""Converte diagramas lidos com mcp__Mindomo__read_diagram (JSON salvo em arquivo) em mapas do livro.json.
Uso: python3 from_mindomo.py <pasta_de_trabalho> arq1.json [arq2.json ...]
- Aceita o JSON puro do read_diagram (com "topics") ou um arquivo com vários ({"diagrams":[...]}/lista).
- Separa o emoji inicial do título da raiz, deduz o grupo ("Cap. 12A" → "Cap. 12") e ordena
  os mapas por capítulo (visão geral primeiro). Mapas com o mesmo título são substituídos."""
import json, os, re, sys
from common import load

EMO = re.compile(r"^([^\w\s«\"'(\[]+(?:‍[^\w\s]+)*)\s+")


def split_emoji(t):
    m = EMO.match(t)
    return (m.group(1), t[m.end():]) if m else ("🧠", t)


def tree(tp):
    subs = tp.get("subtopics") or []
    return [tp["title"], [tree(s) for s in subs]] if subs else tp["title"]


def grupo(t):
    m = re.match(r"(Cap(?:ítulo|\.)?\s*\d+)", t, re.I)
    if m:
        return re.sub(r"\s+", " ", m.group(1))
    m = re.match(r"(Parte\s+\w+|\d+ª Parte|Introdução|Prefácio|Epílogo|Glossário|Apêndice|Anexo)", t, re.I)
    return m.group(1) if m else "Visão geral"


def key(m):
    n = re.match(r"Cap(?:ítulo|\.)?\s*(\d+)\s*([A-Z]?)", m["titulo"], re.I)
    if n:
        return (1, int(n.group(1)), n.group(2))
    order = {"Visão geral": 0, "Prefácio": 0, "Introdução": 0}
    return (order.get(m["grupo"], 2), 0, m["titulo"])


def diagrams(obj):
    if isinstance(obj, list):
        for x in obj: yield from diagrams(x)
    elif isinstance(obj, dict):
        if "topics" in obj: yield obj
        for k in ("diagrams", "results"):
            if k in obj: yield from diagrams(obj[k])


d = os.path.abspath(sys.argv[1])
lj = os.path.join(d, "livro.json")
data = load(d) if os.path.exists(lj) else {"livro": {"titulo": "Livro"}, "mapas": []}
by_title = {m["titulo"]: m for m in data["mapas"]}
for f in sys.argv[2:]:
    for dg in diagrams(json.load(open(f, encoding="utf-8"))):
        root = dg["topics"][0]
        emo, title = split_emoji(root["title"])
        m = {"titulo": title, "emoji": emo, "grupo": grupo(title),
             "ramos": [tree(s) for s in root.get("subtopics") or []]}
        if dg.get("id"):
            m["mindomo"] = f"https://www.mindomo.com/mindmap/{dg['id']}"
        by_title[title] = {**by_title.get(title, {}), **m}
        print(f"+ {emo} {title}  [{m['grupo']}]")
data["mapas"] = sorted(by_title.values(), key=key)
json.dump(data, open(lj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(data['mapas'])} mapas em {lj}")
