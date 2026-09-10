---
tags: [decisao]
---

# ADR 002 — Navegador headless próprio, mas só para ler preço, não para executar

**Status: implementado (modo paper).**

O ADR 001 §3 registrou a rejeição do Conselho ao navegador headless como rota de **execução** —
latência de DOM incompatível com "alta frequência", risco de ToS, fragilidade a mudança de layout.
Essa objeção continua de pé pra execução de ordens.

O que mudou: bloqueado no MT5 desktop (armadilha "IPC timeout") e sem decidir ainda sobre MetaApi
(custo/tempo de setup — guardado como plano B), a prioridade virou destravar o **Fase 2 do roadmap
(modo paper)**, que só precisa de **preço**, não de execução nenhuma. Pra isso, as objeções do
Conselho não se aplicam do mesmo jeito: ler o painel de cotações a cada poucos segundos não tem a
mesma exigência de latência nem o mesmo risco de detecção que automatizar clique de compra/venda
em alta frequência.

**Implementado**: `scalpx/price_feed.py` — navegador headless próprio (Playwright,
`launch_persistent_context`, login manual único, ver
[[../armadilhas/storage_state nao mantem sessao logada nesse terminal|armadilha relacionada]]),
lendo bid/ask do painel de cotações via DOM a cada poucos segundos. Alimenta
`scalpx/grid_engine.py` (motor de grid/DCA em papel, PRD §3) que grava tudo em SQLite
(`scalpx/storage.py`, schema do PRD §5). Nenhuma ordem é enviada — validado de ponta a ponta com
preço real do AUDCAD.

**O que isso não decide**: quando (e se) formos automatizar execução de verdade, a rota ainda é a
do ADR 001 §3 (MT5 desktop + pacote oficial, ou MetaApi como plano B) — headless continua
descartado pra isso, só serve pra leitura.
