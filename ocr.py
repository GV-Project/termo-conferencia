"""Lê o comprovante (OCR com tesseract) e extrai requisição, unidade e itens."""
import re, subprocess

UNITS = {"BOMB", "UNIDADE", "UNID", "UN", "PACOTE", "PCT", "RESMA", "CX", "CAIXA", "KG", "LT", "PAR", "FRASCO", "L"}
SMALL = {"de", "da", "do", "das", "dos", "e", "a", "o", "com", "para", "em"}
FIX = {"LQUIDO": "Líquido", "LIQUIDO": "Líquido", "CAFE": "Café", "MOIDO": "Moído", "DIVISAO": "Divisão",
       "GOVERNANCA": "Governança", "GOVERNANGA": "Governança", "ALIMENTACAO": "Alimentação", "LOUCA": "Louça", "PACOTE": "Pacote",
       "ALCALINA": "Alcalina", "VACUO": "Vácuo", "AGUA": "Água", "PAPEL": "Papel", "AA": "AA", "AAA": "AAA"}


def _lang():
    try:
        out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout
        return "por" if "por" in out.split() else "eng"
    except FileNotFoundError:
        return None


def ler_texto(img):
    lang = _lang()
    if not lang:
        return []
    # duas leituras (modos 6 e 4); a interpretação usa a que achar mais itens
    return [subprocess.run(["tesseract", img, "-", "-l", lang, "--psm", p], capture_output=True, text=True).stdout
            for p in ("6", "4")]


def bonito(s):
    s = re.sub(r"[_—\\|{}\[\]]+", " ", s)
    s = re.sub(r"(\d+)\s*G/M2", r"\1 g/m²", s, flags=re.I)
    out = []
    for i, w in enumerate(s.split()):
        w = w.strip("-,.")
        if not w:
            continue
        if w.upper() in FIX:
            out.append(FIX[w.upper()])
        elif any(ch.isdigit() for ch in w):
            out.append(w if re.fullmatch(r"[A-Z]\d+", w) else w.lower())
        elif w.lower() in SMALL and i:
            out.append(w.lower())
        else:
            out.append(w.capitalize())
    return " ".join(out).strip(" -")


def _money(x):
    return float(x.replace(".", "").replace(",", "."))


def interpretar(textos):
    if isinstance(textos, str):
        textos = [textos]
    if not textos:
        return _vazio()
    res = [_interpretar(t) for t in textos]
    melhor = max(res, key=lambda d: len(d["itens"]))
    for d in res:  # completa campos que a melhor leitura não achou
        for k in ("num", "data", "sigla", "unidade", "total_ocr"):
            if not melhor[k] and d[k]:
                melhor[k] = d[k]
    return melhor


def _vazio():
    return {"num": "", "data": "", "sigla": "", "unidade": "", "obs": "", "itens": [], "total_ocr": None}


def _interpretar(texto):
    d = {"num": "", "data": "", "sigla": "", "unidade": "", "obs": "", "itens": [], "total_ocr": None}
    m = re.search(r"\b(\d{3,5})\s*/\s*(20\d\d)\b", texto)
    if m:
        d["num"] = f"{m.group(1)}/{m.group(2)}"
    m = re.search(r"Atendid\S*\s+em:?\s*(\d{2}/\d{2}/\d{4})", texto) or re.search(r"(\d{2}/\d{2}/\d{4})", texto)
    if m:
        d["data"] = m.group(1)
    m = re.search(r"Requisit\w*:?\s*(.+)", texto)
    if m:
        partes = [p.strip() for p in m.group(1).split(" - ")]
        if len(partes) >= 3:
            d["sigla"] = partes[-1].strip()
            d["unidade"] = bonito(re.sub(r"\s*\(.*?\)", "", partes[2]))
        else:
            d["unidade"] = bonito(m.group(1))
    m = re.search(r"[TY]otal\s+At\w+:?\W*R\S?\s*([\d.]+,\d{2})", texto)
    if m:
        d["total_ocr"] = _money(m.group(1))
    for ln in texto.splitlines():
        m = re.match(r"^\W*(\d{10,13})\s+(.+?)\s+(\d{1,5})[.,]?\s*\W{0,2}R[$S]\s?([\d.]+,\d{2})", ln.strip())
        if not m:
            continue
        cod, nome, q, preco = m.groups()
        nome = re.sub(r"[_—\\|]+", " ", nome).split()
        while nome and nome[-1].strip(".,").upper() in UNITS:
            nome.pop()
        d["itens"].append({"cod": cod, "nome": bonito(" ".join(nome)), "pedido": int(q), "preco": _money(preco)})
    return d
