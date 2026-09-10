---
tags: [arquitetura]
---

# Arquitetura

## Peças

- **Terminal web (`web.metatrader.app`)** — sem API pública documentada. Sessão autenticada por
  login manual na primeira vez, `storage_state` persistido.
- **Bot headless (Playwright)** — processo próprio, separado de qualquer sessão interativa de chat,
  automatizando o terminal diretamente (clique/leitura de DOM, ou WebSocket se a Fase 0 confirmar
  que é legível — ver `PRD.md` §10, pergunta 1).
- **Motor de grid** — decide entradas/saídas por símbolo+direção, aplica o stop de drawdown duro,
  calcula preço médio ponderado da cesta.
- **Scheduler 24/7** — mantém o motor de grid rodando como processo isolado; um crash ou timeout de
  qualquer componente de análise/pesquisa não pode derrubar o fechamento de posições abertas.
- **Storage** — grava `grid_sessions`, `grid_levels`, `session_snapshots`, `closures`,
  `config_versions`, `baselines` (schema completo em `PRD.md` §5).
- **Kill switch** — sempre acessível, fecha tudo e pausa novas entradas.

## Fluxo

```
Terminal web (sessão autenticada)
    ↓
Bot headless — lê cotação, spread, posições abertas
    ↓
Motor de grid — decide: abrir nível novo? fechar cesta (TP)? stop de drawdown?
    ↓
Execução (headless) — abre/fecha ordem no terminal
    ↓
Log — grid_levels / session_snapshots / closures, com config_version_id
    ↓
Painel de honestidade estatística — agrega contra baseline, só marca válido com N mínimo
```

## Isolamento de processos

Mesmo princípio do MemeAlpha: o motor de execução/fechamento de posições roda separado de qualquer
componente de pesquisa/LLM. Timeout ou crash de pesquisa não pode impedir o fechamento de uma
posição aberta.

## Leitura de banca

`virtual = 10 + (real - 100000)` — ver `PRD.md` §2. Conversão existe só nesta fase de teste; some
por completo quando o usuário autorizar fundos reais (outro PRD).
