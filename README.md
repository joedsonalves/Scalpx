<div align="center">

# Scalpx

**Grid/DCA de lote fixo tem edge de verdade, ou só parece lucrativo até a perda grande chegar?**

<br>

[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Playwright](https://img.shields.io/badge/feed-Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white)](scalpx/price_feed.py)
[![uv](https://img.shields.io/badge/env-uv-DE5FE9?style=flat-square)](start.bat)
[![SQLite](https://img.shields.io/badge/storage-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)](scalpx/storage.py)
[![Platform](https://img.shields.io/badge/platform-MetaTrader%20Web-1a73e8?style=flat-square)](#rodando-o-modo-paper)

[![Mode](https://img.shields.io/badge/modo-paper%20%C2%B7%20conta%20demo-f59e0b?style=flat-square)](#rodando-o-modo-paper)
[![Sizing](https://img.shields.io/badge/lote-fixo%20%C2%B7%20sem%20martingale-ef4444?style=flat-square)](PRD.md)
[![Regime](https://img.shields.io/badge/filtro-de%20regime-ec4899?style=flat-square)](scalpx/regime.py)
[![Vault](https://img.shields.io/badge/vault-16%20notas-7c3aed?style=flat-square&logo=obsidian&logoColor=white)](Scalpx-Vault/)
[![Status](https://img.shields.io/badge/status-fase%200%20%C2%B7%20coletando%20amostra-6b7280?style=flat-square)](PRD.md)

</div>

---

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


## Estrutura

```
scalpx/grid_engine.py    o motor de grid/DCA do modo paper (PRD §3)
scalpx/regime.py         o filtro de regime: bloqueia cesta nova quando a volatilidade avisa
scalpx/price_feed.py     meu próprio navegador headless lendo o web.metatrader.app (PRD §4)
scalpx/storage.py        SQLite, no esquema do PRD §5
scripts/run_paper_mode.py        liga o feed ao motor e ao banco, e roda
scripts/mt_login_once.py         o login manual único, sessão salva em data/
scripts/check_mt5_connection.py  Fase 0: o pacote oficial MetaTrader5 conecta?
scripts/test_grid_engine_synthetic.py  o motor contra ticks sintéticos, sem rede
scripts/test_price_feed.py       uns ticks ao vivo antes de confiar no feed
```

O porquê de cada escolha está no [`Scalpx-Vault/`](Scalpx-Vault/): decisões, regras, armadilhas,
medições e sessões.
