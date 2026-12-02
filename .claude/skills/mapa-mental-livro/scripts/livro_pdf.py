"""Monta o PDF único do livro: capa + índice (com nº de página e links) + todos os mapas,
em A4, paginado, com rodapé e marcadores (bookmarks) por capítulo.
Uso: python3 livro_pdf.py <pasta_de_trabalho>      (antes: render.py)
Saída: <pasta>/<arquivo do livro.json, padrão Mapas_Mentais_<Livro>.pdf>"""
import io, os, re, subprocess, unicodedata, datetime
from pypdf import PdfReader, PdfWriter, PageObject, Transformation
from pypdf.annotations import Link
from pypdf.generic import Fit
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import simpleSplit, ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image, ImageDraw, ImageFont
from common import workdir, load, NAVY, PALETTE

A4P = (595.28, 841.89)
A4L = (841.89, 595.28)
MS, MT, MB = 24, 24, 34          # margens laterais, topo, base (rodapé)
GREY = HexColor("#6B7280")


def fc(name, fallback):
    try:
        p = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True).stdout.strip()
        return p if p and os.path.exists(p) else fallback
    except Exception:
        return fallback


pdfmetrics.registerFont(TTFont("F", fc("DejaVu Sans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("FB", fc("DejaVu Sans:bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")))
EMOJI_FONT = fc("Noto Color Emoji", "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")
_ecache = {}


def emoji_img(e):
    """Emoji colorido como imagem (reportlab não desenha emoji colorido)."""
    if e in _ecache:
        return _ecache[e]
    img = None
    try:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((8, 8), e, font=f, embedded_color=True)
        bb = im.getbbox()
        if bb:
            img = ImageReader(im.crop(bb))
    except Exception:
        img = None
    _ecache[e] = img
    return img


def draw_emoji(c, e, x, y, size):
    img = emoji_img(e) if e else None
    if img:
        w, h = img.getSize()
        s = size / max(w, h)
        c.drawImage(img, x, y, w * s, h * s, mask="auto")
        return True
    return False


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:60] or "Livro"


# ---------------------------------------------------------------- capa
def draw_cover(c, L, n_maps, n_groups, d):
    W, H = A4P
    c.setFillColor(HexColor(NAVY)); c.rect(0, H * 0.42, W, H * 0.58, fill=1, stroke=0)
    # faixa colorida com a paleta
    bw = W / len(PALETTE)
    for i, col in enumerate(PALETTE):
        c.setFillColor(HexColor(col)); c.rect(i * bw, H * 0.42 - 8, bw + 0.5, 8, fill=1, stroke=0)
    y = H - 120
    if draw_emoji(c, L.get("emoji", "📘"), W / 2 - 34, y - 34, 68):
        y -= 70
    c.setFillColor(white)
    for size, font, text, gap in ((30, "FB", L["titulo"], 38), (15, "F", L.get("subtitulo", ""), 21)):
        if not text:
            continue
        for line in simpleSplit(text, font, size, W - 110):
            y -= gap; c.setFont(font, size); c.drawCentredString(W / 2, y, line)
        y -= 8
    if L.get("autor"):
        y -= 26; c.setFont("F", 13); c.setFillColor(HexColor("#C9D3E6"))
        c.drawCentredString(W / 2, y, L["autor"])
    c.setFillColor(HexColor("#C9D3E6")); c.setFont("FB", 11)
    c.drawCentredString(W / 2, H * 0.42 + 26, "MAPAS MENTAIS")
    # parte branca: imagem da capa original (opcional) + resumo
    area_top, area_bot = H * 0.42 - 30, 110
    capa = L.get("capa")
    if capa and os.path.exists(os.path.join(d, capa)):
        img = ImageReader(os.path.join(d, capa)); iw, ih = img.getSize()
        s = min((area_top - area_bot) / ih, (W * 0.5) / iw)
        x, yb = (W - iw * s) / 2, area_bot + ((area_top - area_bot) - ih * s) / 2
        c.setFillColor(HexColor("#D1D5DB")); c.rect(x + 4, yb - 4, iw * s, ih * s, fill=1, stroke=0)
        c.drawImage(img, x, yb, iw * s, ih * s)
    else:
        c.setFillColor(HexColor(NAVY)); c.setFont("FB", 44)
        c.drawCentredString(W / 2, (area_top + area_bot) / 2, str(n_maps))
        c.setFont("F", 13); c.setFillColor(GREY)
        c.drawCentredString(W / 2, (area_top + area_bot) / 2 - 24, "mapas mentais")
    c.setFillColor(GREY); c.setFont("F", 10)
    info = f"{n_maps} mapas · {n_groups} capítulos/seções"
    c.drawCentredString(W / 2, 70, info)
    c.drawCentredString(W / 2, 54, L.get("data") or datetime.date.today().strftime("%d/%m/%Y"))
    c.showPage()


# ---------------------------------------------------------------- índice
ROW, GROUP_GAP = 19, 10


def toc_rows(maps):
    rows, last = [], None
    for i, m in enumerate(maps):
        g = m["grupo"]
        if g and g != last:
            rows.append(("g", g, None))
        last = g
        rows.append(("m", m, i))
    return rows


def paginate_toc(rows):
    W, H = A4P
    first_top, top, bottom = H - 150, H - 70, 60
    pages, cur, y = [], [], first_top
    for r in rows:
        need = ROW + (GROUP_GAP if r[0] == "g" else 0)
        if y - need < bottom:
            pages.append(cur); cur, y = [], top
        cur.append(r); y -= need
    pages.append(cur)
    return pages


def draw_toc(c, L, pages, map_page, toc_first_page):
    """Retorna lista de (página_toc_idx_absoluta, rect, página_alvo)."""
    W, H = A4P
    links = []
    for p, rows in enumerate(pages):
        if p == 0:
            c.setFillColor(HexColor(NAVY)); c.setFont("FB", 26); c.drawString(50, H - 90, "Índice")
            c.setFillColor(GREY); c.setFont("F", 11)
            c.drawString(50, H - 110, simpleSplit(L["titulo"], "F", 11, W - 100)[0])
            c.setStrokeColor(HexColor(PALETTE[0])); c.setLineWidth(2); c.line(50, H - 122, 130, H - 122)
            y = H - 150
        else:
            y = H - 70
        for kind, obj, idx in rows:
            if kind == "g":
                y -= GROUP_GAP + ROW
                c.setFillColor(HexColor(NAVY)); c.setFont("FB", 12)
                c.drawString(50, y, simpleSplit(obj, "FB", 12, W - 100)[0])
                continue
            y -= ROW
            pg = map_page[idx] + 1
            x = 62
            if draw_emoji(c, obj["emoji"], x, y - 2, 12):
                x += 18
            pn = str(pg)
            c.setFont("F", 10.5); c.setFillColor(HexColor("#1F2937"))
            pnw = c.stringWidth(pn, "F", 10.5)
            maxw = W - 50 - pnw - 14 - x
            t = obj["titulo"]
            while c.stringWidth(t, "F", 10.5) > maxw and len(t) > 4:
                t = t[:-2].rstrip() + "…" if not t.endswith("…") else t[:-3].rstrip() + "…"
            c.drawString(x, y, t)
            tw = c.stringWidth(t, "F", 10.5)
            c.setFillColor(HexColor("#9CA3AF"))
            dots_x, end_x = x + tw + 4, W - 50 - pnw - 4
            dw = c.stringWidth(".", "F", 10.5) + 1.2
            xx = dots_x
            while xx < end_x:
                c.drawString(xx, y, "."); xx += dw
            c.setFillColor(HexColor(NAVY)); c.setFont("FB", 10.5); c.drawRightString(W - 50, y, pn)
            links.append((toc_first_page + p, (58, y - 4, W - 46, y + 13), map_page[idx]))
        c.showPage()
    return links


# ---------------------------------------------------------------- rodapé
def footer_pdf(sizes, label, total, start):
    buf = io.BytesIO(); c = canvas.Canvas(buf)
    for k, (w, h, sec) in enumerate(sizes):
        c.setPageSize((w, h))
        n = start + k + 1
        c.setStrokeColor(HexColor("#E5E7EB")); c.setLineWidth(0.6); c.line(MS, MB - 10, w - MS, MB - 10)
        c.setFont("F", 8); c.setFillColor(GREY)
        left = label + (f"  ·  {sec}" if sec else "")
        c.drawString(MS, MB - 22, simpleSplit(left, "F", 8, w - 2 * MS - 70)[0])
        c.drawRightString(w - MS, MB - 22, f"{n} / {total}")
        c.showPage()
    c.save(); buf.seek(0)
    return PdfReader(buf)


def main():
    d = workdir()
    data = load(d)
    L, maps = data["livro"], data["mapas"]
    out = os.path.join(d, "out")
    missing = [i for i in range(len(maps)) if not os.path.exists(os.path.join(out, f"{i:02d}.pdf"))]
    if missing:
        raise SystemExit(f"Falta renderizar os mapas {missing}: rode render.py antes.")

    pages = paginate_toc(toc_rows(maps))
    n_toc = len(pages)
    first_map = 1 + n_toc                       # índice 0-based da 1ª página de mapa
    map_page = {i: first_map + i for i in range(len(maps))}
    total = first_map + len(maps)
    groups = [g for g in dict.fromkeys(m["grupo"] for m in maps) if g]

    # capa + índice
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=A4P)
    draw_cover(c, L, len(maps), len(groups) or len(maps), d)
    links = draw_toc(c, L, pages, map_page, 1)
    c.save(); buf.seek(0)
    front = PdfReader(buf)

    w = PdfWriter()
    for p in front.pages:
        w.add_page(p)

    sizes, placed = [], []
    for i, m in enumerate(maps):
        src = PdfReader(os.path.join(out, f"{i:02d}.pdf")).pages[0]
        sw, sh = float(src.mediabox.width), float(src.mediabox.height)
        W, H = max((A4P, A4L), key=lambda o: min((o[0] - 2 * MS) / sw, (o[1] - MT - MB) / sh))
        s = min((W - 2 * MS) / sw, (H - MT - MB) / sh)
        p = PageObject.create_blank_page(width=W, height=H)
        p.merge_transformed_page(src, Transformation().scale(s).translate(
            (W - sw * s) / 2, MB + ((H - MT - MB) - sh * s) / 2))
        placed.append(p); sizes.append((W, H, m["grupo"]))

    # rodapé também no índice
    toc_footer = footer_pdf([(A4P[0], A4P[1], "Índice")] * n_toc, L.get("titulo_curto", L["titulo"]), total, 1)
    for k in range(n_toc):
        w.pages[1 + k].merge_page(toc_footer.pages[k])
    foot = footer_pdf(sizes, L.get("titulo_curto", L["titulo"]), total, first_map)
    for k, p in enumerate(placed):
        p.merge_page(foot.pages[k]); w.add_page(p)

    for src_pg, rect, tgt in links:
        w.add_annotation(src_pg, Link(rect=rect, target_page_index=tgt, fit=Fit.fit()))

    # marcadores: Capa, Índice, grupos (capítulos) → mapas
    w.add_outline_item("Capa", 0)
    w.add_outline_item("Índice", 1)
    parents = {}
    for i, m in enumerate(maps):
        g = m["grupo"]
        par = None
        if g:
            if g not in parents:
                parents[g] = w.add_outline_item(g, map_page[i])
            par = parents[g]
        w.add_outline_item(f'{m["titulo"]}', map_page[i], parent=par)
    w.page_mode = "/UseOutlines"
    w.add_metadata({"/Title": f'Mapas Mentais — {L["titulo"]}', "/Author": L.get("autor", "")})
    name = data.get("arquivo") or f'Mapas_Mentais_{slug(L.get("titulo_curto", L["titulo"]))}.pdf'
    path = os.path.join(d, name)
    with open(path, "wb") as f:
        w.write(f)
    print(f"{path}  ({total} páginas: 1 capa, {n_toc} índice, {len(maps)} mapas)")


if __name__ == "__main__":
    main()
