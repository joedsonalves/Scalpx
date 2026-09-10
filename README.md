# Scalpx

Bot de scalping por grid/DCA de lote fixo no MetaTrader Web: caça entradas pequenas e frequentes,
melhora o preço médio de uma cesta de posições, e fecha por meta de saída sobre esse preço médio —
operando sobre banca fictícia (conta demo) enquanto o app está em desenvolvimento.

Veja `PRD.md` para o desenho completo, `CLAUDE.md` para convenções e notas técnicas, e
`Scalpx-Vault/` (Obsidian) para a memória do projeto — decisões, regras, armadilhas e perguntas em
aberto.

## Rodando o modo paper

Dois cliques em `start.bat`. Ele confere/cria o ambiente (`uv`), pede login manual único na conta
do MetaTrader na primeira vez (janela do Chrome abre, você loga, a sessão fica salva em
`data/mt_browser_profile`), e depois roda `scripts/run_paper_mode.py` continuamente, reiniciando
sozinho se cair — dá pra deixar rodando por dias coletando amostra pros gates do `PRD.md` §7.
Nenhuma ordem real é enviada em nenhum momento. Se a sessão expirar, o processo para com um erro
claro em vez de ficar rodando sem coletar nada — roda `scripts/mt_login_once.py` de novo nesse
caso.

Repositório privado.
