"""Desenha cada mapa (Graphviz, bilateral, mesmo estilo do Mindomo) em out/NN.pdf.
Uso: python3 render.py <pasta_de_trabalho> [indices...]   (sem índices = todos)"""
import subprocess, textwrap, sys, os, html
from common import workdir, load, PALETTE, LIGHT, NAVY, is_leaf, title_of, children

FONT = "DejaVu Sans"  # não listar a fonte de emoji: os dígitos somem; o fontconfig já faz o fallback


def wrap(s, w):
    return "\\n".join(textwrap.wrap(s.replace("\\", "\\\\").replace('"', '\\"'), w)) or s


def hwrap(s, w):
    return "<br/>".join(html.escape(x) for x in textwrap.wrap(s, w)) or html.escape(s)


def leaves(n):
    return 1 if is_leaf(n) else (sum(leaves(c) for c in children(n)) or 1)


def build(d, m):
    L = ['digraph G {', 'rankdir=LR; nodesep=0.14; ranksep=0.5; splines=true; bgcolor="white"; pad=0.3;',
         f'node [fontname="{FONT}", fontsize=11, shape=box, style="rounded,filled", margin="0.12,0.06", penwidth=1.3];',
         'edge [dir=none, penwidth=1.6];',
         f'root [shape=plain, label=<<table border="0" cellborder="0" bgcolor="{NAVY}" style="rounded" cellpadding="14">'
         f'<tr><td><font color="white" point-size="20"><b>{hwrap(m["emoji"] + " " + m["titulo"], 26)}</b></font></td></tr></table>>];']
    br = m["ramos"]
    total = sum(leaves(b) for b in br)
    right, acc = [], 0
    for i, b in enumerate(br):
        if acc < total / 2 or not right:
            right.append(i); acc += leaves(b)
    cnt = [0]

    def add(n, parent, color, depth, side):
        cnt[0] += 1; me = f"n{cnt[0]}"
        label = title_of(n)
        if depth == 1:
            img = m["img"].get(label)
            path = os.path.join(d, img) if img else None
            row = (f'<tr><td bgcolor="white" style="rounded"><img src="{path}"/></td></tr>'
                   if path and os.path.exists(path) else "")
            L.append(f'{me} [shape=plain, label=<<table border="0" cellborder="0" bgcolor="{color}" style="rounded" '
                     f'cellpadding="6" cellspacing="4">{row}<tr><td><font color="white" point-size="14"><b>'
                     f'{hwrap(label, 22)}</b></font></td></tr></table>>];')
        elif not is_leaf(n):
            L.append(f'{me} [label="{wrap(label, 30)}", fillcolor="{LIGHT[color]}", color="{color}", fontsize=11.5, penwidth=2];')
        else:
            L.append(f'{me} [label="{wrap(label, 40)}", fillcolor="white", color="{color}", fontsize=10.5];')
        w = 3.2 if depth == 1 else (2.0 if depth == 2 else 1.4)
        L.append(f'{parent} -> {me} [color="{color}", penwidth={w}];' if side == "R"
                 else f'{me} -> {parent} [color="{color}", penwidth={w}];')
        for c in children(n):
            add(c, me, color, depth + 1, side)

    for i, b in enumerate(br):
        add(b, "root", PALETTE[i % len(PALETTE)], 1, "R" if i in right else "L")
    L.append('}')
    return "\n".join(L)


d = workdir()
data = load(d)
out = os.path.join(d, "out"); os.makedirs(out, exist_ok=True)
sel = [int(x) for x in sys.argv[2:]] or range(len(data["mapas"]))
for i in sel:
    m = data["mapas"][i]
    dot = os.path.join(out, f"{i:02d}.dot")
    with open(dot, "w", encoding="utf-8") as f:
        f.write(build(d, m))
    subprocess.run(["dot", "-Tpdf", dot, "-o", os.path.join(out, f"{i:02d}.pdf")], check=True)
    print(f"out/{i:02d}.pdf  {m['titulo']}")
