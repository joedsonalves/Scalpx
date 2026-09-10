---
tags: [arquitetura]
---

# Arquitetura

## Peças

- **Terminal/conta** — sem API pública documentada para `web.metatrader.app`. Default atual,
  pendente de verificação de 30 min (Fase 0): `MetaQuotes-Demo` é provavelmente um servidor MT5
  padrão, conectável via terminal MT5 desktop + pacote Python oficial `MetaTrader5` (VPS Windows).
  Se não conectar: bridge de terceiro (MetaApi). Navegador headless contra o terminal web é última
  opção, não default — o Conselho divergiu do meu desenho v1 nisso, ver
  [[decisoes/ADR 001 - Divergencias entre meu PRD e o veredito do Conselho|ADR 001]].
- **Camada de execução isolada** — interface (`open_position`, `close_position`, `get_positions`,
  `get_tick`) entre o motor de grid e a rota de execução escolhida, pra trocar de rota ser troca de
  adaptador, não reescrita.
- **Risk engine virtual (Gate 0)** — replica a mecânica de margem/stop-out da corretora sobre a
  banca virtual, já que `virtual = 10 + (real - 100000)` é só etiqueta de exibição e a corretora
  calcula tudo sobre o saldo real. Construído antes de qualquer lógica de entrada.
- **Motor de grid** — decide entradas/saídas por símbolo+direção, aplica o stop de drawdown duro,
  o filtro de regime e o basket stop-loss, calcula preço médio ponderado da cesta.
- **Scheduler 24/7** — mantém o motor de grid rodando como processo isolado; um crash ou timeout de
  qualquer componente de análise/pesquisa não pode derrubar o fechamento de posições abertas.
- **Storage** — grava `grid_sessions`, `grid_levels`, `session_snapshots`, `closures`,
  `config_versions`, `baselines` (schema completo em `PRD.md` §5).
- **Kill switch** — sempre acessível, fecha tudo e pausa novas entradas.

## Fluxo

```
Camada de execução (MT5 desktop, bridge, ou headless — atrás da interface comum)
    ↓
Risk engine virtual — recalcula margem/nível de margem sobre a banca virtual a cada tick
    ↓
Motor de grid — decide: abrir nível novo (se margem virtual permitir e filtro de regime deixar)?
                fechar cesta (TP)? basket stop-loss? stop por tempo? stop out virtual?
    ↓
Execução — abre/fecha ordem via camada de execução
    ↓
Log — grid_levels / session_snapshots (contínuo) / closures, com config_version_id
    ↓
Painel de honestidade estatística — agrega contra baseline, só marca válido com N mínimo
```

## Isolamento de processos

Mesmo princípio do MemeAlpha: o motor de execução/fechamento de posições roda separado de qualquer
componente de pesquisa/LLM. Timeout ou crash de pesquisa não pode impedir o fechamento de uma
posição aberta.

## Leitura de banca

`virtual = 10 + (real - 100000)` — ver `PRD.md` §2. **Valor final (10 vs. 300-500 vs. conta cent)
ainda não decidido**, pendente de leitura da especificação real do símbolo — ver
[[decisoes/ADR 001 - Divergencias entre meu PRD e o veredito do Conselho|ADR 001]] §2. Conversão
existe só nesta fase de teste; some por completo quando o usuário autorizar fundos reais (outro
PRD).
