# Catálogo JB Personalize

Site vitrine gerado a partir de uma Planilha Google. Cada modelo tem uma página própria
(`/p/CODIGO/`) com prévia de foto no WhatsApp, e o botão "Pedir pelo WhatsApp" manda
nome + código + link para o WhatsApp Business da Camila.

## Como funciona
- `gerar.py` lê a planilha (CSV), baixa e reduz as fotos do Google Drive e gera a pasta `site/`.
- `.github/workflows/atualizar-site.yml` confere a planilha a cada 30 min e publica no GitHub Pages quando algo muda.
  Para atualizar na hora: aba **Actions > Atualizar site > Run workflow**.
- `config.json`: WhatsApp, Instagram, Shopee.

## Configuração (uma vez)
1. Settings > Pages > Source: **GitHub Actions**.
2. Settings > Secrets and variables > Actions > aba **Variables**:
   - `PLANILHA_CSV`: link da planilha em Arquivo > Compartilhar > Publicar na Web > aba Produtos > CSV.
   - `SITE_URL` (opcional): só se usar domínio próprio.

## Rodar localmente
    pip install pillow && python gerar.py && python -m http.server -d site

## Domínio próprio
1. Registre o domínio (ex.: no Registro.br) e crie no DNS:
   - `@` → registros A: 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153
   - `www` → CNAME: pereirajo.github.io
2. Coloque o domínio em `config.json` → `"dominio"` (sem https://).
3. Settings > Pages > Custom domain: o mesmo domínio, e marque **Enforce HTTPS** quando liberar.
