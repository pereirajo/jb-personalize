#!/usr/bin/env python3
"""Converte as planilhas de "Atualização em massa" da Shopee (media_info + sales_info)
na planilha do catálogo (CSV + XLSX).

Uso: python ferramentas/importar_shopee.py media_info.xlsx sales_info.xlsx saida_sem_extensao
"""
import csv, io, re, sys, zipfile, collections
import openpyxl

LOJA = "932328654"

def abrir(caminho):
    # As planilhas da Shopee têm um <sheetViews> inválido que o openpyxl recusa: removemos antes de ler.
    zi, buf = zipfile.ZipFile(caminho), io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zo:
        for n in zi.namelist():
            d = zi.read(n)
            if n.startswith("xl/worksheets/"):
                d = re.sub(rb"<sheetViews>.*?</sheetViews>", b"", d, flags=re.S)
            zo.writestr(n, d)
    return openpyxl.load_workbook(buf).active

def categoria(nome):
    n = nome.lower()
    if re.search(r"caix|pegue e monte|lembrancinha", n) and "chaveiro" not in n: return "CX", "Caixinhas e lembrancinhas"
    if re.search(r"botton|ímã|ima |chaveiro", n): return "BT", "Bottons, ímãs e chaveiros"
    if re.search(r"agenda|planner", n): return "AG", "Agendas e planners"
    return "CD", "Cadernos e cadernetas"

def limpar_nome(nome):
    nome = re.sub(r"\s+", " ", nome).strip(" -|–")
    return nome[:1].upper() + nome[1:] if nome.isupper() is False else nome.title()

def main(media, vendas, saida):
    wm, wv = abrir(media), abrir(vendas)
    precos = collections.defaultdict(list)
    for r in wv.iter_rows(min_row=4, values_only=True):
        if r[0] and str(r[0]).isdigit() and r[6]:
            try: precos[str(r[0])].append(float(r[6]))
            except ValueError: pass
    itens = []
    for r in wm.iter_rows(min_row=7, values_only=True):
        if not r[0] or not str(r[0]).isdigit(): continue
        pid, nome = str(r[0]), str(r[2] or "").strip()
        fotos = [u for u in r[4:13] if u]
        opcoes = [r[i] for i in range(16, 58, 2) if r[i]]
        var = (r[15] or "").strip().rstrip(":").capitalize()
        prefixo, cat = categoria(nome)
        p = precos.get(pid, [])
        itens.append(dict(prefixo=prefixo, categoria=cat, nome=limpar_nome(nome),
            preco_de=min(p) if p else "", preco_ate=max(p) if p and max(p) != min(p) else "",
            fotos="\n".join(fotos), opcoes=(f"{var}: " + ", ".join(o.strip().title() for o in opcoes)) if opcoes else "",
            link_shopee=f"https://shopee.com.br/product/{LOJA}/{pid}"))
    ordem = ["AG", "CD", "BT", "CX"]
    itens.sort(key=lambda x: (ordem.index(x["prefixo"]), x["nome"]))
    cont = collections.Counter()
    cols = ["codigo","nome","categoria","preco_de","preco_ate","descricao","opcoes","fotos","link_shopee","destaque","ativo"]
    linhas = []
    for it in itens:
        cont[it["prefixo"]] += 1
        linhas.append({"codigo": f"{it['prefixo']}{cont[it['prefixo']]:02d}", "descricao": "", "destaque": "", "ativo": "sim",
                       **{k: it[k] for k in ("nome","categoria","preco_de","preco_ate","opcoes","fotos","link_shopee")}})
    with open(saida + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(linhas)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Produtos"; ws.append(cols)
    for l in linhas: ws.append([l[c] for c in cols])
    wb.save(saida + ".xlsx")
    print(len(linhas), "produtos;", dict(cont))

if __name__ == "__main__":
    main(*sys.argv[1:4])
