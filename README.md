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
