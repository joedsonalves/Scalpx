# PRD — Scalpx (v1, rascunho antes do Conselho)

> v1: primeiro desenho, baseado em observação direta da conta demo (`web.metatrader.app`) e em
> pesquisa sobre estratégias de averaging (grid/DCA vs. martingale). Ainda não passou pelo Conselho
> (CLAUDE-CONCIL) nem foi cruzado com o veredito dele — isso gera a v2, ver
> `Scalpx-Vault/decisoes/`.

## 0. O que já sei sobre a conta e a plataforma

- Conta `5055742904 - MetaQuotes-Demo`, modo **Hedge** (permite posições opostas simultâneas no
  mesmo símbolo), saldo 100 000.00 USD, margem livre 100 000.00, sem posições abertas no momento da
  observação.
- `web.metatrader.app` **não tem API pública documentada pela MetaQuotes** — é um terminal web sem
  endpoint oficial. Duas rotas de execução programática:
  1. Pacote Python oficial `MetaTrader5` — conecta no **terminal desktop instalado**, não nesse
     terminal web. Exigiria instalar o MT5 desktop e logar a mesma conta lá, adicionando uma peça
     de infraestrutura extra.
  2. Navegador headless próprio (Playwright) automatizando `web.metatrader.app` diretamente — sem
     depender de terminal desktop nem de bridge paga de terceiro (MetaApi, mtapi.online etc.
     existem, mas são serviço externo com custo e superfície de confiança extra).
- Recomendo a rota 2, com ressalva: antes de fechar o desenho, checar a aba Network do terminal
  por alguns minutos — se ele fala com o servidor via WebSocket JSON legível, dá pra falar direto
  com esse socket em vez de automação de DOM, mais rápido e resiliente. Ver §10, pergunta 1.

## 1. Problema e objetivo

Não existe hoje um motor de scalping instrumentado que teste, com número na mão, se uma estratégia
de grid/DCA de lote fixo — entradas pequenas e frequentes que melhoram o preço médio de uma cesta —
bate a baseline de não operar (ou de buy-and-hold), líquido de spread e swap, num instrumento e
janela de tempo dados.

**Objetivo v1.** Motor de grid/DCA operando 24/7 sobre banca fictícia, instrumentado o suficiente
para responder: a estratégia tem edge real líquido de custo, ou só parece lucrativa por acumular
ganhos pequenos até uma perda rara e grande apagar tudo (risco central de qualquer grid — ver §9)?

**Não-objetivo v1.** Lucro. Capital real. Múltiplos símbolos simultâneos. Otimização automática de
parâmetros.

## 2. Leitura de banca fictícia

A conta demo tem 100 000 USD reais (fictícios da corretora). Para esta fase, mapeamos isso para uma
banca de teste de 10 USD:

```
virtual = 10 + (real - 100000)
```

Baseline: **100 000 real = 10 USD virtuais** (delta zero). Exemplo: **100 130 real = 140 USD
virtuais** (delta +130 sobre a base de 10).

Todo log grava saldo real da conta E saldo virtual equivalente. Regra dura: essa conversão só
existe nesta fase de teste — quando (e só quando) o usuário autorizar fundos reais, a leitura de
banca muda por completo (outro PRD, ver §8).

## 3. Estratégia — grid/DCA de lote fixo

Decisão de sizing (pesquisada e validada com o usuário): **lote fixo, nunca multiplicador/dobra por
perda.** Martingale clássico (dobrar o tamanho a cada entrada) tem risco de ruína exponencial — uma
sequência de mercado desfavorável zera a banca mesmo sendo só demo, e o comportamento aprendido não
transfere pra fundos reais sem redesenho completo. Grid/DCA com lote fixo dá o mesmo efeito prático
que o usuário quer (entradas pequenas e frequentes melhorando o preço médio) com drawdown **linear
e calculável antes de rodar**, não exponencial.

Mecânica:

1. **Grid de entrada**: ao abrir uma sessão num símbolo, o bot define um espaçamento entre níveis
   (em pips ou % do preço, calibrado por volatilidade do instrumento — ver §10, pergunta 2) e um
   **número máximo de níveis simultâneos** (trava dura, configurável, não escala com perdas).
2. **Preço médio da cesta**: cada novo nível entra no mesmo lote fixo; o preço médio ponderado da
   cesta é recalculado a cada entrada. A meta de saída (take-profit) é sobre esse preço médio, não
   sobre cada posição isolada — fecha a cesta inteira quando o preço médio + margem de lucro
   configurável é atingido.
3. **Stop de grid**: drawdown máximo em USD virtual que, se atingido, força o fechamento de toda a
   cesta aberta naquele símbolo/direção — hard stop, nunca desligado, não é uma sugestão de
   configuração opcional.
4. **Hedge mode**: como a conta permite posições opostas simultâneas no mesmo símbolo, o "preço
   médio" e os limites de grid são calculados **por símbolo e direção**, não por conta inteira — ver
   §10, pergunta 3.
5. Sem martingale, sem multiplicador de lote, sem aumento de posição por convicção — cada entrada
   tem o mesmo tamanho, sempre.

## 4. Arquitetura técnica

- **Execução**: processo Playwright headless próprio (não a sessão interativa do Claude Code),
  automatizando `web.metatrader.app` — mesmo padrão que o projeto-irmão MemeAlpha adotou para os
  sites que rastreia (navegador headless dedicado em vez de sessão de chat).
- **Scheduler 24/7**: processo isolado do motor de decisão/pesquisa — um crash ou timeout de
  qualquer componente de análise não pode derrubar o motor de execução/fechamento de posições
  (mesmo princípio de isolamento de processos do MemeAlpha).
- **Sessão do terminal**: login manual na primeira vez, `storage_state` persistido, alerta ativo
  quando a sessão expirar (mesmo princípio usado no MemeAlpha para o fomo.family).
- **Kill switch**: sempre acessível, fecha tudo e pausa novas entradas imediatamente.

## 5. Dados e logs

```sql
grid_sessions(id, symbol, direction, opened_at, closed_at, config_version_id,
              status[open|closed_tp|closed_stop|closed_manual])

grid_levels(id, session_id, ts, lot_size, fill_price, spread_at_fill)

session_snapshots(id, session_id, ts, weighted_avg_price, levels_open,
                   floating_pnl_virtual, floating_pnl_real)

closures(id, session_id, ts, close_reason[take_profit|stop_drawdown|manual|kill_switch],
         realized_pnl_virtual, realized_pnl_real, levels_used)

config_versions(id, name, grid_spacing, max_levels, lot_size, take_profit_pct,
                stop_drawdown_usd, active_from, active_to, notes)

baselines(id, session_id, buyhold_same_symbol_pnl, no_trade_pnl, window)
```

Todo registro carrega `config_version_id`, para reaplicar parâmetros retroativamente sobre o dado
bruto — sem isso não dá pra responder com rigor "qual configuração funcionou melhor".

## 6. Painel de honestidade estatística

Mesmo padrão do MemeAlpha: nunca alegar taxa de acerto sem N mínimo (mostrar
`N=X sessões · SEM VALIDADE ESTATÍSTICA (mín. 100)` até bater o gate do §7); Kill Switch sempre
visível; toggle de banca fictícia permanente e impossível de ignorar; split contra as duas
baselines (buy-and-hold do mesmo símbolo, não operar).

## 7. Gate de validação antes de capital real

Definido agora, antes de rodar, para não virar racionalização depois de ver o resultado:

- Mínimo de 100 sessões de grid fechadas, cobrindo ≥2 regimes de mercado/volatilidade distintos.
- Bate as duas baselines (buy-and-hold, não operar) líquido de spread e swap.
- Drawdown máximo simulado dentro do limite definido em `config_version` vencedora, sem nenhuma
  violação do stop de grid não tratada.
- Confirmação humana obrigatória por sessão nas primeiras semanas de capital real.
- Nenhuma credencial de execução real em processo com permissão ampla (mesmo princípio do
  MemeAlpha: nenhuma chave privada/credencial de fundos reais em host que rode automação com
  skip-permissions).
- Faltando qualquer um desses pontos, o motor continua restrito a banca fictícia — modo real é
  *outro PRD*.

## 8. Fora de escopo (v1)

- Execução com fundos reais ou conexão de conta com saldo real.
- Múltiplos símbolos operando em paralelo.
- Otimização automática de espaçamento/tamanho de grid (ML/bayesiana) — sem dado suficiente,
  overfita ruído.
- Estratégias de sizing que escalam com perda (martingale, anti-martingale agressivo).

## 9. Riscos

- **Risco central do grid**: parece lucrativo por muito tempo acumulando ganhos pequenos e
  frequentes, até uma tendência forte gerar uma perda rara e grande que apaga meses de ganho
  simulado. Mitigação: stop de drawdown duro (§3.3), nunca "fé em reversão".
- **Simulação otimista** se spread/latência de fill não forem modelados com rigor no log (§5).
- **Fonte única e frágil**: mudança de DOM no terminal web pode derrubar a automação sem erro
  fatal, só devolvendo estado velho — precisa de alerta ativo, não só log passivo.
- **Overfitting de configuração** ao escolher `config_version` vencedora sobre janela curta de
  mercado — mitigado pela exigência de ≥2 regimes no gate do §7.

## 10. Perguntas em aberto

1. `web.metatrader.app` fala com o servidor via WebSocket JSON legível, ou só DOM? Muda o desenho
   de execução pela metade ou pelo dobro de complexidade — checar DevTools/Network antes de
   escrever o motor de verdade.
2. Espaçamento de grid ideal por instrumento/volatilidade — fixo por instrumento ou dinâmico por
   ATR/volatilidade recente?
3. Em modo hedge, o preço médio e os limites de grid são por símbolo+direção — isso já está
   assumido em §3.4, mas precisa validação empírica de que faz sentido operacionalmente na conta
   real.
4. Frequência real de fill viável: quantas entradas por hora o terminal aguenta sem rate-limit ou
   sem o spread comer a vantagem de "alta frequência"?

## 11. Roadmap

| Fase | Entrega | Gate de saída |
|---|---|---|
| **0** | Checar WebSocket vs. DOM (pergunta 1), medir spread/frequência viável (pergunta 4) | Decisão de arquitetura de execução travada |
| **1** | Motor de grid single-symbol, sem UI, log completo (§5), banca fictícia | 40+ sessões fechadas, pipeline estável 7 dias |
| **2** | Painel de honestidade (§6), split A/B de config, kill switch, stop de drawdown validado | 100 sessões, cobrindo ≥2 regimes de mercado |
| **3** | PRD separado de capital real | Todos os critérios do §7 |
