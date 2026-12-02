"""Gera mm/NN.json: ramos coloridos para mcp__Mindomo__edit_topics {op:"create"}.
Uso: python3 mm.py <pasta_de_trabalho>"""
import json, os
from common import workdir, load, PALETTE, LIGHT, is_leaf, title_of, children


def node(n, c, d):
    if is_leaf(n):
        return {"title": n, "connector": {"stroke": {"color": c, "width": 2}}}
    if d == 1:
        s = {"fill": {"mode": "solid", "color": c, "pattern": "flat-border-dropshadow"},
             "font": {"color": "#FFFFFF", "bold": True, "size": 16}, "shape": "rounded-rectangle"}
        w = 5
    else:
        s = {"fill": {"mode": "solid", "color": LIGHT[c]}, "font": {"bold": True, "color": "#1F2A44"},
             "border": {"color": c, "width": 2}}
        w = 3
    return {"title": title_of(n), "style": s, "connector": {"stroke": {"color": c, "width": w}},
            "subtopics": [node(x, c, d + 1) for x in children(n)]}


d = workdir()
data = load(d)
os.makedirs(os.path.join(d, "mm"), exist_ok=True)
for i, m in enumerate(data["mapas"]):
    br = [node(x, PALETTE[j % len(PALETTE)], 1) for j, x in enumerate(m["ramos"])]
    with open(os.path.join(d, "mm", f"{i:02d}.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(br, ensure_ascii=False, separators=(",", ":")))
    print(f"mm/{i:02d}.json  {m['emoji']} {m['titulo']}")
