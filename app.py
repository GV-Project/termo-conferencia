"""Termo de Conferência de Materiais: anexe as fotos, confira e gere o PDF.
Uso:  python app.py   e abra  http://127.0.0.1:5000  no navegador do celular."""
import json, os, re, shutil, uuid
from datetime import date
from flask import Flask, request, redirect, render_template_string, send_file, abort
import ocr, pdf, prep

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "work")
CFG = os.path.join(BASE, "config.json")
DEFAULT = {"instituicao": "Universidade do Estado do Rio Grande do Norte", "sigla": "UERN", "setor": "Almoxarifado",
           "responsavel": "Vitor", "cargo": "Responsável pelo Almoxarifado"}
app = Flask(__name__)
os.makedirs(WORK, exist_ok=True)


def cfg():
    try:
        return {**DEFAULT, **json.load(open(CFG, encoding="utf-8"))}
    except Exception:
        return dict(DEFAULT)


def num(v, default=0.0):
    try:
        return float(str(v).strip().replace(".", "").replace(",", ".")) if "," in str(v) else float(str(v).strip())
    except ValueError:
        return default


def pasta_saida():
    for p in ("/storage/emulated/0/Download", os.path.expanduser("~/storage/downloads")):
        if os.path.isdir(p) and os.access(p, os.W_OK):
            return p
    p = os.path.join(BASE, "saida"); os.makedirs(p, exist_ok=True); return p


def nome_arquivo(reqs):
    por_ano = {}
    for r in reqs:
        a, b = (r["num"].split("/") + [""])[:2]
        por_ano.setdefault(b, []).append(a)
    partes = ["_e_".join(v) if len(v) == 2 else "_".join(v) for v in por_ano.values()]
    return "Termo_Conferencia_Materiais_Req_" + "_".join(f"{p}-{y}" if y else p for p, y in zip(partes, por_ano))


CSS = """<meta name=viewport content="width=device-width,initial-scale=1"><style>
body{font-family:system-ui,sans-serif;margin:0;background:#f3f5f8;color:#0b1f3a}
header{background:#0b1f3a;color:#fff;padding:18px 16px;border-bottom:4px solid #b8954a}header h1{margin:0;font-size:19px}
header small{color:#b8954a;font-weight:700;letter-spacing:.5px}main{padding:14px;max-width:760px;margin:auto}
.card{background:#fff;border-radius:10px;padding:14px;margin-bottom:14px;box-shadow:0 1px 3px #0002}
label{display:block;font-size:13px;color:#5b6573;margin:10px 0 3px}input,textarea{width:100%;box-sizing:border-box;padding:10px;border:1px solid #cbd3dd;border-radius:7px;font-size:16px}
button,.btn{background:#0b1f3a;color:#fff;border:0;border-radius:8px;padding:14px;font-size:16px;font-weight:700;width:100%;margin-top:12px;display:block;text-align:center;text-decoration:none;box-sizing:border-box}
.item{border-top:1px solid #d5dbe3;padding-top:8px;margin-top:10px}.row{display:flex;gap:8px}.row>div{flex:1}
.ok{color:#1e7b45;font-weight:700}.warn{color:#b35c00;font-weight:700}h2{font-size:16px;margin:0 0 4px}details{margin-top:12px}</style>"""

HOME = CSS + """<header><small>{{c.sigla}} · {{c.setor|upper}}</small><h1>Termo de Conferência de Materiais</h1></header><main>
<form class=card method=post action=/ler enctype=multipart/form-data>
<h2>1. Anexe o comprovante de cada requisição</h2>
<label>Fotos dos comprovantes (uma por requisição)</label><input type=file name=comps accept="image/*" multiple required>
<label>Data da conferência</label><input name=data_conf value="{{hoje}}">
<details><summary>Dados do responsável</summary>
<label>Instituição</label><input name=instituicao value="{{c.instituicao}}"><label>Sigla</label><input name=sigla value="{{c.sigla}}">
<label>Setor</label><input name=setor value="{{c.setor}}"><label>Responsável</label><input name=responsavel value="{{c.responsavel}}">
<label>Cargo</label><input name=cargo value="{{c.cargo}}"></details>
<button>Ler comprovantes</button></form></main>"""

REV = CSS + """<header><small>{{c.sigla}} · {{c.setor|upper}}</small><h1>2. Confira e anexe as fotos dos itens</h1></header><main>
<form method=post action=/gerar/{{sid}} enctype=multipart/form-data>
{% for r in reqs %}{% set i=loop.index0 %}<div class=card>
<h2>Requisição {{r.num or '?'}}</h2>
{% if r.total_ocr is not none %}<div class="{{'ok' if r.confere else 'warn'}}">{{'✔ Soma dos itens bate com o comprovante' if r.confere else '⚠ Soma dos itens ≠ total do comprovante: revise'}} (R$ {{'%.2f'|format(r.total_ocr)}})</div>{% endif %}
{% if not r.itens %}<div class=warn>Não consegui ler os itens: digite abaixo.</div>{% endif %}
<div class=row><div><label>Nº</label><input name=r{{i}}_num value="{{r.num}}"></div><div><label>Atendida em</label><input name=r{{i}}_data value="{{r.data}}"></div></div>
<label>Unidade requisitante</label><input name=r{{i}}_unidade value="{{r.unidade}}">
<input type=hidden name=r{{i}}_count value="{{r.itens|length + 2}}">
{% for it in r.itens + [{},{}] %}{% set j=loop.index0 %}<div class=item>
<label>Item {{j+1}}</label><input name=r{{i}}_n{{j}} value="{{it.nome or ''}}">
<div class=row><div><label>Pedido</label><input name=r{{i}}_p{{j}} inputmode=decimal value="{{it.pedido or ''}}"></div>
<div><label>Recebido</label><input name=r{{i}}_r{{j}} inputmode=decimal value="{{it.pedido or ''}}"></div>
<div><label>Preço (R$)</label><input name=r{{i}}_c{{j}} inputmode=decimal value="{{it.preco or ''}}"></div></div>
<label>Observação (opcional)</label><input name=r{{i}}_o{{j}} placeholder="ex.: 20 bombonas, em 4 fileiras de 5">
<label>Fotos do item</label><input type=file name=r{{i}}_f{{j}} accept="image/*" multiple></div>{% endfor %}</div>{% endfor %}
<div class=card><label>Nome do arquivo</label><input name=arquivo value="{{arquivo}}"></div>
<button>Gerar PDF</button></form></main>"""

DONE = CSS + """<header><small>{{c.sigla}} · {{c.setor|upper}}</small><h1>PDF gerado</h1></header><main><div class=card>
<p class=ok>✔ {{arquivo}}.pdf</p><p>Salvo em:<br><small>{{caminho}}</small></p>
<a class=btn href=/pdf/{{sid}}>Baixar / abrir PDF</a><a class=btn style="background:#b8954a" href=/>Nova conferência</a></div></main>"""


@app.get("/")
def home():
    return render_template_string(HOME, c=cfg(), hoje=date.today().strftime("%d/%m/%Y"))


@app.post("/ler")
def ler():
    c = {k: request.form.get(k, v).strip() or v for k, v in DEFAULT.items()}
    json.dump(c, open(CFG, "w", encoding="utf-8"), ensure_ascii=False)
    sid = uuid.uuid4().hex[:8]; d = os.path.join(WORK, sid); os.makedirs(d)
    reqs = []
    for k, f in enumerate(request.files.getlist("comps")):
        if not f.filename:
            continue
        raw = os.path.join(d, f"raw{k}"); f.save(raw)
        sc = prep.prep_scan(raw, os.path.join(d, f"scan{k}.png"))
        r = ocr.interpretar(ocr.ler_texto(sc)); r["scan"] = sc
        if r["total_ocr"] is not None:
            r["confere"] = abs(sum(i["pedido"] * i["preco"] for i in r["itens"]) - r["total_ocr"]) < 0.01
        reqs.append(r)
    if not reqs:
        return redirect("/")
    json.dump({"reqs": reqs, "cfg": c, "data_conf": request.form.get("data_conf", "")}, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False)
    return render_template_string(REV, c=c, reqs=reqs, sid=sid, arquivo=nome_arquivo([r for r in reqs if r["num"]]))


@app.post("/gerar/<sid>")
def gerar(sid):
    d = os.path.join(WORK, os.path.basename(sid)); mp = os.path.join(d, "meta.json")
    if not os.path.exists(mp):
        abort(404)
    meta = json.load(open(mp, encoding="utf-8")); F = request.form; reqs = []
    for i, base in enumerate(meta["reqs"]):
        itens = []
        for j in range(int(F.get(f"r{i}_count", 0))):
            nome = F.get(f"r{i}_n{j}", "").strip()
            if not nome:
                continue
            fotos = []
            for k, f in enumerate(request.files.getlist(f"r{i}_f{j}")):
                if f.filename:
                    raw = os.path.join(d, f"f{i}_{j}_{k}.raw"); f.save(raw)
                    fotos.append(prep.prep_photo(raw, os.path.join(d, f"f{i}_{j}_{k}.jpg")))
            ped = num(F.get(f"r{i}_p{j}"))
            itens.append({"nome": nome, "pedido": ped, "recebido": num(F.get(f"r{i}_r{j}"), ped),
                          "preco": num(F.get(f"r{i}_c{j}")), "obs": F.get(f"r{i}_o{j}", "").strip(), "fotos": fotos})
        reqs.append({"num": F.get(f"r{i}_num", "").strip(), "data": F.get(f"r{i}_data", "").strip(),
                     "unidade": F.get(f"r{i}_unidade", "").strip(), "itens": itens, "scan": base["scan"]})
    data = {**meta["cfg"], "data_conf": meta["data_conf"], "reqs": reqs}
    nome = re.sub(r"[^\w.-]", "_", F.get("arquivo", "").strip() or "Termo_Conferencia") 
    out = os.path.join(d, nome + ".pdf"); pdf.gerar(data, out)
    dest = os.path.join(pasta_saida(), nome + ".pdf"); shutil.copy(out, dest)
    json.dump({"pdf": out}, open(os.path.join(d, "out.json"), "w"))
    return render_template_string(DONE, c=meta["cfg"], sid=sid, arquivo=nome, caminho=dest)


@app.get("/pdf/<sid>")
def baixar(sid):
    p = os.path.join(WORK, os.path.basename(sid), "out.json")
    if not os.path.exists(p):
        abort(404)
    return send_file(json.load(open(p))["pdf"], mimetype="application/pdf")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
