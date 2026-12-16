"""Gera o PDF do Termo de Conferência de Materiais (modelo executivo)."""
import io, os
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor as H, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
pm.registerFont(TTFont("R", os.path.join(FD, "Carlito-Regular.ttf")))
pm.registerFont(TTFont("B", os.path.join(FD, "Carlito-Bold.ttf")))
NAVY, GRAY, LINE, BG = H("#0B1F3A"), H("#5B6573"), H("#D5DBE3"), H("#F3F5F8")
GREEN, OR, ORBG, GOLD, RED = H("#1E7B45"), H("#B35C00"), H("#FFF3E0"), H("#B8954A"), H("#B3261E")
W, HT = 595.28, 841.89
M = 36
CW = W - 2 * M


def n(x):
    return str(int(x)) if float(x) == int(x) else str(x).replace(".", ",")


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def juntar(lst):
    return lst[0] if len(lst) == 1 else ", ".join(lst[:-1]) + " e " + lst[-1]


def estado(it):
    d = it["recebido"] - it["pedido"]
    if d == 0:
        return "ok", GREEN, "OK"
    return ("mais", OR, f"+{n(d)}") if d > 0 else ("menos", RED, f"-{n(-d)}")


class Doc:
    def __init__(s, data, out, total):
        s.d, s.total, s.p = data, total, 0
        s.c = canvas.Canvas(out, pagesize=(W, HT))
        s.c.setTitle("Termo de Conferência de Materiais")
        s.reqs = data["reqs"]
        s.itens = [(r, i) for r in s.reqs for i in r["itens"]]

    def t(s, x, y, txt, size=10, f="R", col=NAVY, al="l"):
        s.c.setFont(f, size)
        s.c.setFillColor(col)
        {"l": s.c.drawString, "r": s.c.drawRightString, "c": s.c.drawCentredString}[al](x, y, txt)

    def fit(s, txt, w, size, f="R"):
        while pm.stringWidth(txt, f, size) > w and len(txt) > 4:
            txt = txt[:-2].rstrip() + "…" if not txt.endswith("…") else txt[:-2] + "…"
        return txt

    def page(s, title, sub):
        if s.p:
            s.c.showPage()
        s.p += 1
        c = s.c
        c.setFillColor(NAVY); c.rect(0, HT - 76, W, 76, stroke=0, fill=1)
        c.setFillColor(GOLD); c.rect(0, HT - 79, W, 3, stroke=0, fill=1)
        s.t(M, HT - 27, f"{s.d['sigla']}  ·  {s.d['setor'].upper()}", 9, "B", GOLD)
        s.t(M, HT - 49, title, 19, "B", white)
        s.t(M, HT - 65, sub, 10, "R", H("#DCE5F2"))
        c.setStrokeColor(LINE); c.line(M, 36, W - M, 36)
        s.t(M, 23, "Termo de Conferência de Materiais · " + juntar([r["num"] for r in s.reqs]), 8, col=GRAY)
        s.t(W - M, 23, f"Página {s.p} de {s.total}", 8, col=GRAY, al="r")

    def check(s, x, y, col, kind="ok"):
        c = s.c
        c.setFillColor(col); c.roundRect(x, y, 22, 22, 4, stroke=0, fill=1)
        c.setStrokeColor(white); c.setLineWidth(2.8); c.setLineCap(1)
        if kind == "menos":
            c.line(x + 6, y + 6, x + 16, y + 16); c.line(x + 6, y + 16, x + 16, y + 6)
        else:
            c.line(x + 5, y + 11, x + 9.5, y + 6.5); c.line(x + 9.5, y + 6.5, x + 17, y + 15.5)
        c.setLineWidth(1)

    def capa(s):
        c, d = s.c, s.d
        s.p = 1
        c.setFillColor(NAVY); c.rect(0, 0, W, HT, stroke=0, fill=1)
        c.setStrokeColor(GOLD); c.rect(24, 24, W - 48, HT - 48, stroke=1, fill=0)
        s.t(W / 2, HT - 110, d["instituicao"].upper(), 11, "B", white, "c")
        s.t(W / 2, HT - 128, d["setor"].upper(), 10, "B", GOLD, "c")
        for k, tx in enumerate(["TERMO DE CONFERÊNCIA", "DE MATERIAIS"]):
            s.t(W / 2, 520 - 40 * k, tx, 32, "B", white, "c")
        c.setLineWidth(2); c.line(W / 2 - 60, 405, W / 2 + 60, 405); c.setLineWidth(1)
        nums = [r["num"] for r in s.reqs]
        s.t(W / 2, 378, ("Requisição " if len(nums) == 1 else "Requisições ") + juntar(nums), 15, "R", H("#DCE5F2"), "c")
        s.t(W / 2, 358, "Conferência realizada em " + d["data_conf"], 11, "R", GOLD, "c")
        s.t(W / 2, 110, d["responsavel"], 13, "B", white, "c")
        s.t(W / 2, 93, d["cargo"], 10, "R", GOLD, "c")

    def resumo(s):
        c = s.c
        its = [i for _, i in s.itens]
        div = [(r, i) for r, i in s.itens if i["recebido"] != i["pedido"]]
        s.page("Resumo", "O que foi pedido e o que chegou")
        top = HT - 148
        c.setFillColor(BG); c.roundRect(M, top, CW, 52, 6, stroke=0, fill=1)
        if not div:
            s.check(M + 16, top + 15, GREEN)
            msg = f"Todos os {len(its)} itens chegaram na quantidade pedida" if len(its) > 1 else "O item chegou na quantidade pedida"
            s.t(M + 52, top + 29, msg, 15, "B")
            s.t(M + 52, top + 11, "Nenhuma divergência encontrada na conferência.", 11, col=GREEN)
        else:
            s.check(M + 16, top + 15, OR)
            s.t(M + 52, top + 29, f"{len(its) - len(div)} de {len(its)} itens na quantidade pedida", 15, "B")
            tx = "; ".join(f"{i['nome']}: pedido {n(i['pedido'])}, recebido {n(i['recebido'])}" for _, i in div[:2])
            s.t(M + 52, top + 11, s.fit("Atenção: " + tx + ("…" if len(div) > 2 else ""), CW - 64, 10.5), 10.5, col=OR)
        y = HT - 178

        def grupo(y, r, cont=False):
            val = sum(i["preco"] * i["pedido"] for i in r["itens"])
            s.t(M, y, f"Requisição {r['num']}" + (f" · {r['unidade']}" if r["unidade"] else "") + (" (cont.)" if cont else ""), 12.5, "B")
            s.t(W - M, y, brl(val), 11, "B", al="r")
            c.setStrokeColor(GOLD); c.setLineWidth(1.5); c.line(M, y - 7, W - M, y - 7); c.setLineWidth(1)
            s.t(M + 368, y - 22, "PEDIDO", 8, "B", GRAY, "c"); s.t(M + 430, y - 22, "RECEBIDO", 8, "B", GRAY, "c")
            return y - 77

        for r in s.reqs:
            if y < 210:
                s.page("Resumo", "O que foi pedido e o que chegou (continuação)"); y = HT - 112
            ry = grupo(y, r)
            for i in r["itens"]:
                if ry < 130:
                    s.page("Resumo", "O que foi pedido e o que chegou (continuação)")
                    ry = grupo(HT - 112, r, True)
                k, col, lab = estado(i)
                if k != "ok":
                    c.setFillColor(ORBG if k == "mais" else H("#FDECEA")); c.roundRect(M, ry, CW, 46, 5, stroke=0, fill=1)
                s.check(M + 10, ry + 12, col, k)
                s.t(M + 46, ry + 27, s.fit(i["nome"], 300, 13, "B"), 13, "B")
                if i.get("obs"):
                    s.t(M + 46, ry + 11, s.fit(i["obs"], 300, 10), 10, col=GRAY)
                s.t(M + 368, ry + 16, n(i["pedido"]), 18, "R", al="c")
                s.t(M + 430, ry + 16, n(i["recebido"]), 18, "B", col, "c")
                s.t(W - M - 8, ry + 19, lab, 11, "B", col, "r")
                c.setStrokeColor(LINE); c.line(M, ry - 3, W - M, ry - 3)
                ry -= 52
            y = ry - 4
        c.setStrokeColor(GOLD); c.line(W / 2 - 120, 95, W / 2 + 120, 95)
        s.t(W / 2, 80, s.d["responsavel"], 11, "B", al="c")
        s.t(W / 2, 66, s.d["cargo"], 10, col=GRAY, al="c")

    def img(s, path, x, y, w, h):
        s.c.drawImage(ImageReader(path), x, y, w, h, preserveAspectRatio=True, anchor="c")

    def fotos(s):
        cards = [(r, i, f, k) for r, i in s.itens for k, f in enumerate(i.get("fotos", []))]
        w, h = (CW - 12) / 2, 230
        for q in range(0, len(cards), 6):
            s.page("Registro fotográfico", "O que chegou ao Almoxarifado")
            for j, (r, i, f, k) in enumerate(cards[q:q + 6]):
                x = M + (j % 2) * (w + 12); y = HT - 88 - (j // 2) * (h + 10) - h
                kind, col, _ = estado(i)
                s.c.setStrokeColor(LINE if kind == "ok" else col); s.c.setFillColor(white)
                s.c.roundRect(x, y, w, h, 5, stroke=1, fill=1)
                s.t(x + 8, y + h - 16, s.fit(i["nome"] + (f" · foto {k + 1}" if k else ""), w - 16, 11, "B"), 11, "B")
                rec = f"Pedido: {n(i['pedido'])} · Recebido: {n(i['recebido'])}" + ("" if kind == "ok" else f" ({estado(i)[2]})")
                s.t(x + 8, y + h - 29, rec + f" · Req. {r['num']}", 9, "R" if kind == "ok" else "B", col)
                s.img(f, x + 5, y + 22, w - 10, h - 58)
                s.t(x + 8, y + 9, s.fit(i.get("obs", ""), w - 16, 9), 9, col=GRAY)

    def anexos(s):
        for r in s.reqs:
            if not r.get("scan"):
                continue
            s.page("Comprovante de atendimento", f"Requisição {r['num']}" + (f" · {r['unidade']}" if r["unidade"] else ""))
            iw, ih = Image.open(r["scan"]).size
            hh = HT - 138; k = min(CW / iw, hh / ih); w, h = iw * k, ih * k
            x, y = (W - w) / 2, 48 + hh - h
            s.c.drawImage(r["scan"], x, y, w, h); s.c.setStrokeColor(GOLD); s.c.rect(x, y, w, h, stroke=1, fill=0)

    def run(s):
        s.capa(); s.resumo(); s.fotos(); s.anexos(); s.c.save()
        return s.p


def gerar(data, out):
    n_pag = Doc(data, io.BytesIO(), 0).run()
    Doc(data, out, n_pag).run()
    return out
