#!/usr/bin/env python3
"""Gera o site da JB Personalize a partir da planilha de produtos.

Uso:  python gerar.py            (lê config.json; saída na pasta site/)
A planilha pode ser um arquivo .csv local ou o link "Publicar na Web > CSV" do Google Sheets
(variável de ambiente PLANILHA_CSV tem prioridade sobre config.json).
"""
import csv, html, io, json, os, re, shutil, sys, unicodedata, urllib.request
from urllib.parse import quote
from PIL import Image, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "site")
TAM_FOTO = 900

def ler_config():
    cfg = json.load(open(os.path.join(AQUI, "config.json"), encoding="utf-8"))
    cfg["planilha_csv"] = os.environ.get("PLANILHA_CSV") or cfg["planilha_csv"]
    dominio = (os.environ.get("DOMINIO") or cfg.get("dominio") or "").strip().lower()
    if dominio: cfg["site_url"] = f"https://{dominio}"
    cfg["site_url"] = (os.environ.get("SITE_URL") or cfg["site_url"]).rstrip("/")
    cfg["dominio"] = dominio
    return cfg

def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def ler_planilha(origem):
    if re.match(r"https?://", origem):
        texto = baixar(origem).decode("utf-8-sig")
    else:
        texto = open(os.path.join(AQUI, origem), encoding="utf-8-sig").read()
    return list(csv.DictReader(io.StringIO(texto)))

def sem_acento(s):
    return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower().strip()

def numero(v):
    v = (v or "").replace("R$", "").replace(" ", "").strip()
    if not v: return None
    if "," in v: v = v.replace(".", "").replace(",", ".")
    try: return float(v)
    except ValueError: return None

def link_drive(u):
    m = re.search(r"/d/([\w-]+)", u) or re.search(r"[?&]id=([\w-]+)", u)
    return f"https://drive.google.com/uc?export=download&id={m.group(1)}" if m and "drive.google" in u else u

def salvar_foto(origem, destino):
    """Baixa (ou copia) a foto, corrige a rotação do celular, reduz e salva em JPG."""
    if re.match(r"https?://", origem):
        dados = baixar(link_drive(origem))
        img = Image.open(io.BytesIO(dados))
    else:
        img = Image.open(os.path.join(AQUI, origem))
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((TAM_FOTO, TAM_FOTO))
    img.save(destino, "JPEG", quality=82, optimize=True, progressive=True)

def preco_texto(p):
    brl = lambda v: ("R$ %.2f" % v).replace(".", ",")
    if p["preco_de"] is None: return "Preço sob consulta"
    if p["preco_ate"] and p["preco_ate"] != p["preco_de"]: return f"{brl(p['preco_de'])} a {brl(p['preco_ate'])}"
    return brl(p["preco_de"])

def mensagem_wa(cfg, p):
    return (f"Oi, Camila! Escolhi este modelo no catálogo:\n\n*{p['nome']}*\nCódigo: *{p['codigo']}*\n"
            f"{cfg['site_url']}/p/{quote(p['codigo'])}/\n\nPara personalizar:\n- Nome: \n- Tema/cores: \n- Quantidade: 1")

def og_tags(titulo, descricao, url, imagem):
    e = html.escape
    return (f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="JB Personalize">\n'
            f'<meta property="og:title" content="{e(titulo)}">\n<meta property="og:description" content="{e(descricao)}">\n'
            f'<meta property="og:url" content="{e(url)}">\n<meta property="og:image" content="{e(imagem)}">\n'
            f'<meta name="twitter:card" content="summary_large_image">')

def main():
    cfg = ler_config()
    linhas = ler_planilha(cfg["planilha_csv"])
    if os.path.isdir(SAIDA): shutil.rmtree(SAIDA)
    os.makedirs(os.path.join(SAIDA, "fotos"))
    shutil.copy(os.path.join(AQUI, "modelos", "estilo.css"), SAIDA)
    if os.path.exists(os.path.join(AQUI, "camila.jpg")):
        shutil.copy(os.path.join(AQUI, "camila.jpg"), os.path.join(SAIDA, "fotos", "camila.jpg"))

    produtos, avisos, vistos = [], [], set()
    for n, r in enumerate(linhas, start=2):
        r = {sem_acento(k).replace(" ", "_"): (v or "").strip() for k, v in r.items() if k}
        if not r.get("nome") or sem_acento(r.get("ativo")) in ("nao", "n", "0", "inativo"): continue
        codigo = re.sub(r"[^A-Za-z0-9-]", "", r.get("codigo", "")).upper() or f"P{n:03d}"
        if codigo in vistos: avisos.append(f"Linha {n}: código {codigo} repetido, pulei."); continue
        vistos.add(codigo)
        fotos = []
        for k, src in enumerate(re.split(r"[\s,;]+", r.get("fotos", ""))[:6], start=1):
            if not src: continue
            nome_arq = f"{codigo}-{k}.jpg"
            try:
                salvar_foto(src, os.path.join(SAIDA, "fotos", nome_arq)); fotos.append(f"fotos/{nome_arq}")
            except Exception as ex:
                avisos.append(f"Linha {n} ({codigo}): não consegui abrir a foto {src[:60]}… ({ex.__class__.__name__}). Confira se ela está compartilhada como 'Qualquer pessoa com o link'.")
        if not fotos: avisos.append(f"Linha {n} ({codigo}): sem foto, pulei."); continue
        produtos.append({"codigo": codigo, "nome": r["nome"], "categoria": r.get("categoria") or "Outros",
                         "preco_de": numero(r.get("preco_de")), "preco_ate": numero(r.get("preco_ate")),
                         "descricao": r.get("descricao", ""), "opcoes": r.get("opcoes", ""), "fotos": fotos,
                         "link_shopee": r.get("link_shopee", ""), "destaque": r.get("destaque", "")})

    # Página inicial
    capa = f"{cfg['site_url']}/{produtos[0]['fotos'][0]}" if produtos else ""
    idx = open(os.path.join(AQUI, "modelos", "index.html"), encoding="utf-8").read()
    js_cfg = {k: cfg[k] for k in ("site_url", "whatsapp", "shopee", "instagram", "mostrar_shopee")}
    idx = (idx.replace("__OG__", og_tags("JB Personalize · Catálogo", "Agendas, planners, cadernos e bottons personalizados, feitos à mão.", cfg["site_url"] + "/", capa))
              .replace("__CONFIG__", json.dumps(js_cfg, ensure_ascii=False))
              .replace("__PRODUTOS__", json.dumps(produtos, ensure_ascii=False).replace("</", "<\\/")))
    open(os.path.join(SAIDA, "index.html"), "w", encoding="utf-8").write(idx)

    # Uma página por produto (é ela que gera a prévia com foto no WhatsApp)
    modelo = open(os.path.join(AQUI, "modelos", "produto.html"), encoding="utf-8").read()
    e = html.escape
    for p in produtos:
        url = f"{cfg['site_url']}/p/{quote(p['codigo'])}/"
        desc_curta = f"{preco_texto(p)} · " + " ".join((p["descricao"] or p["opcoes"] or "Feito à mão e personalizado com carinho.").split())[:140]
        miniaturas = "".join(f'<button data-src="../../{f}" aria-current="{str(i==0).lower()}"><img src="../../{f}" alt=""></button>'
                             for i, f in enumerate(p["fotos"])) if len(p["fotos"]) > 1 else ""
        shopee = (f'<a class="btn-link" target="_blank" rel="noopener" href="{e(p["link_shopee"] or cfg["shopee"])}">Prefere comprar pela Shopee?</a>'
                  if cfg.get("mostrar_shopee") else "")
        pag = modelo
        for k, v in {"__OG__": og_tags(p["nome"], desc_curta, url, f"{cfg['site_url']}/{p['fotos'][0]}"),
                     "__TITULO__": e(p["nome"]), "__CATEGORIA__": e(p["categoria"]), "__CODIGO__": e(p["codigo"]),
                     "__PRECO__": e(preco_texto(p)), "__OPCOES__": (f'<p class="desc"><b>{e(p["opcoes"].split(":",1)[0])}:</b> {e(p["opcoes"].split(":",1)[1])}</p>' if ":" in p["opcoes"] else ""), "__DESCRICAO__": e(p["descricao"]),
                     "__FOTO__": f"../../{p['fotos'][0]}", "__MINIATURAS__": miniaturas,
                     "__WA__": e(f"https://wa.me/{cfg['whatsapp']}?text={quote(mensagem_wa(cfg, p))}"),
                     "__WA_GERAL__": e(f"https://wa.me/{cfg['whatsapp']}?text={quote('Oi, Camila! Vim pelo catálogo da JB Personalize.')}"),
                     "__SHOPEE__": shopee, "__DESC_META__": e(desc_curta)}.items():
            pag = pag.replace(k, v)
        os.makedirs(os.path.join(SAIDA, "p", p["codigo"]), exist_ok=True)
        open(os.path.join(SAIDA, "p", p["codigo"], "index.html"), "w", encoding="utf-8").write(pag)

    open(os.path.join(SAIDA, ".nojekyll"), "w").close()
    if cfg["dominio"]: open(os.path.join(SAIDA, "CNAME"), "w").write(cfg["dominio"] + "\n")
    print(f"OK: {len(produtos)} produtos gerados em {SAIDA}")
    for a in avisos: print("AVISO:", a)
    if not produtos: sys.exit("Nenhum produto válido na planilha.")

if __name__ == "__main__":
    main()
