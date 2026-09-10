# PRD — Scalpx (v2)

> v2: incorpora o veredito do Conselho (CLAUDE-CONCIL, adaptado para cripto/finanças/bots de trade —
> veredito completo em
> `Scalpx-Vault/sessoes/2026-09-10 - PRD Scalpx - veredito do Conselho.md`) rodado sobre um briefing
> cru, sem a minha opinião de PRD v1. Divergências e o que ficou como pergunta em aberto (não
> decidido por mim sozinho) em `Scalpx-Vault/decisoes/ADR 001`. Substitui a v1.

## 0. O que já sei sobre a conta e a plataforma

- Conta `5055742904 - MetaQuotes-Demo`, modo **Hedge**, saldo 100 000.00 USD, margem livre
  100 000.00, sem posições abertas na observação. Símbolo ativo: AUDCAD, M1.
- `web.metatrader.app` **não tem API pública documentada pela MetaQuotes**.
- **O Conselho diverge do meu desenho original de arquitetura (ADR 001 §3) e a razão técnica é
  forte**: nome do servidor (`MetaQuotes-Demo`) sugere servidor MT5 padrão — as mesmas credenciais
  provavelmente conectam direto num terminal MT5 desktop, o que tornaria o pacote Python oficial
  `MetaTrader5` viável e eliminaria o problema de "não há API". **Parcialmente verificado**: o login
  interativo no terminal desktop funciona (com alguma confusão de nome de servidor pelo caminho —
  o autocomplete resolveu por um tempo pra um servidor `HonorProMU-Demo` que rejeitava o login como
  "Invalid account", mesmo o terminal web mostrando `MetaQuotes-Demo`; qual é o nome real do
  servidor por trás da conta não ficou 100% esclarecido). **O pacote Python oficial ainda não
  conecta** (`IPC timeout` persistente, causa não encontrada) — ver
  `Scalpx-Vault/armadilhas/IPC timeout no pacote MetaTrader5 mesmo com terminal logado.md`. A
  decisão de arquitetura do §4 segue em aberto.
- Dois furos estruturais achados pelo Conselho que o v1 não tinha pego, ver §2 e §3.

## 1. Problema e objetivo

Não existe hoje um motor de scalping instrumentado que teste, com número na mão, se uma estratégia
de grid/DCA de lote fixo tem edge real líquido de spread e swap, ou se só parece lucrativa por
acumular ganhos pequenos até uma perda rara e grande apagar tudo.

**A pergunta mais importante do projeto, convergente entre as cinco personas do Conselho, não
estava no v1**: money management (grid, preço médio, cesta) é gestão de risco, não previsão. Sem um
critério de entrada com edge direcional validado, "caçar alvos 24h" é entrada essencialmente
aleatória — ruído com custo de transação positivo tem valor esperado negativo conhecido antes do
primeiro teste. O usuário nomeou certo, nas próprias palavras: "gambling". A pergunta certa não é
"como tornar o gambling mais eficiente", é **"o que precisaria ser verdade sobre o sinal de entrada
para isso deixar de ser gambling"**. O filtro de regime (§3) é a primeira tentativa honesta de
resposta, e o modo paper de 500 cestas (§11) é o que mede se ele muda alguma coisa de verdade.

**Objetivo v2.** Motor de grid/DCA de lote fixo, com risk engine virtual próprio (§3), operando
sobre banca fictícia, instrumentado o suficiente para responder às duas perguntas acima com rigor
estatístico, não com impressão.

**Não-objetivo v2.** Lucro. Capital real. Múltiplos símbolos ou múltiplas contas simultâneos
(fica pra depois de validar a hipótese numa conta só — ver ADR 001, nota do Expansionista sobre
"Versão B"). Otimização automática de parâmetros.

## 2. Leitura de banca fictícia — pergunta em aberto, não decidida

Formulação original:

```
virtual = 10 + (real - 100000)
```

**O Conselho achou que o pedido literal de banca de 10 USD pode ser matematicamente inviável para
uma cesta multi-perna** — estimativa (não confirmada): 0.01 lote AUDCAD ≈ 650 USD de nocional,
margem por perna a 1:100 ≈ 6,50 USD, o que já consome ~65% de uma banca de 10 USD numa única
perna. "Entradas muito baixas e frequentes melhorando o preço médio" pode não caber em 10 USD com
lote padrão. Três saídas, nenhuma escolhida por mim — ver ADR 001 §2 para a tabela completa e a
recomendação do Conselho (banca de 300-500 USD virtuais, medindo retorno % e drawdown % em vez de
valor absoluto). **Decisão pendente do usuário**, depois de ler a especificação real de AUDCAD no
terminal (Fase 0, §11).

Independente do valor final, a conversão só existe nesta fase de teste — some por completo quando
o usuário autorizar fundos reais (outro PRD).

## 3. Estratégia — grid/DCA de lote fixo, com risk engine virtual (Gate 0)

Sizing confirmado com o usuário e reforçado pelo Conselho (cinco personas convergentes, rejeição
categórica de martingale — não é preferência, é estrutura: sobreviver a N perdas exige
`lote₀ × (2^N − 1)`, e N=7 é rotina, não cauda, em AUDCAD M1 num dia de tendência).

**Gate 0, bloqueante, antes de qualquer lógica de entrada — achado do Conselho que o v1 não tinha:**
`virtual = 10 + (real - 100000)` é só rótulo de exibição. A corretora calcula margem, margin call e
stop out sobre os 100 000 USD **reais** da conta demo, não sobre a banca virtual. Sem correção, o
motor roda em margem praticamente infinita e nunca leva um stop out forçado — o único cenário que
precisamos validar (sequência adversa que quebra a cesta) não consegue acontecer nesse teste. Por
isso, antes de qualquer motor de entrada: um **risk engine virtual** que replica a mecânica da
corretora sobre a banca virtual — calcula margem exigida por perna pela especificação real do
símbolo, mantém margem livre e nível de margem virtuais, bloqueia entrada nova se não couber, e
dispara stop out virtual (fecha a cesta à força) no threshold da corretora (tipicamente 50%,
confirmar na especificação da conta). Ver `Scalpx-Vault/armadilhas/`.

Mecânica de grid, com os números concretos que o Conselho colocou (ponto de partida, calibrar
depois que a Fase 0 resolver o tamanho real da banca — §2):

1. **Lote fixo**, sempre — sem escalonamento de nenhum tipo.
2. **Distância mínima entre pernas**: 10-12 pips contra a posição. Menos que isso, o spread come a
   vantagem antes de qualquer coisa.
3. **Teto duro de pernas por cesta** (ponto de partida: 6) — ao atingir, o motor **para de
   adicionar**. Não existe "só mais uma".
4. **Basket stop-loss**: cesta fecha à força ao atingir um drawdown percentual da banca virtual
   (ponto de partida: -8%) definido **antes de rodar e nunca ajustado depois de ver o resultado** —
   ajustar esse número após uma perda é o viés que destrói contas de grid.
5. **Stop por tempo**: cesta aberta além de um teto de horas (ponto de partida: 12h) fecha,
   resultado qual for — swap corrói posição parada.
6. **Take-profit da cesta**: calculado **líquido de `spread × número de pernas`** — se a cesta já
   pagou 10 pips de spread só para existir, o TP precisa superar isso com folga.
7. **Hedge mode nunca usado para neutralizar perda.** Abrir posição oposta em vez de fechar a
   perdedora não reduz risco — dobra margem e paga spread/swap nos dois lados. Parece controle de
   risco na tela, é alavancagem escondida no book. Ver `Scalpx-Vault/regras/`.
8. **Filtro de regime** — não abrir cesta nova quando um indicador de tendência (ADX > 25, ou ATR
   acima do percentil 80 das últimas N barras) sinalizar movimento direcional forte. Descrito pelo
   Conselho como "a única coisa que pode dar edge de verdade" nesse desenho — sem ele, o motor é só
   gestão de risco aplicada a ruído (§1). Validar se muda resultado é o objetivo do modo paper
   (§11).
9. **Hedge mode**: como a conta permite posições opostas simultâneas no mesmo símbolo, o preço
   médio e os limites de grid são calculados **por símbolo e direção**, não por conta inteira.

## 4. Arquitetura técnica

**Mudança de default em relação ao v1** (ADR 001 §3) — as cinco personas do Conselho convergem que
navegador headless contra `web.metatrader.app` é a pior rota para este caso específico: latência de
centenas de ms a segundos por ação de DOM é fisicamente incompatível com "alta frequência"; sem
changelog/SLA um deploy da corretora quebra o app no meio de uma cesta aberta; automação de UI não
documentada normalmente viola ToS — em demo, risco de banimento; em conta real, risco de perda de
fundos sem recurso.

**Novo default, pendente de verificação de 30 minutos (Fase 0, §11):** `MetaQuotes-Demo` tem nome
de servidor MT5 padrão — testar se as mesmas credenciais conectam direto num terminal MT5 desktop.
Se sim: VPS Windows (~15 USD/mês) + terminal MT5 + pacote Python oficial `MetaTrader5`. Latência
local, API documentada, zero risco de scraping. Se não conectar: bridge de terceiro (MetaApi,
mtapi.online) antes de scraper próprio — mais caro por mês, mais barato que manter um scraper contra
site que muda sem aviso. Navegador headless fica como última opção, não default.

**Regra de engenharia, independente da rota escolhida**: isolar a camada de execução atrás de uma
interface (`open_position`, `close_position`, `get_positions`, `get_tick`). O motor de sizing, o
risk engine e o logger não conhecem a implementação por baixo — trocar de rota depois é troca de
adaptador, não reescrita.

- **Scheduler 24/7**: processo isolado do motor de decisão/pesquisa — crash ou timeout de qualquer
  componente de análise não pode derrubar o motor de execução/fechamento de posições.
- **Sessão do terminal / conta**: login manual na primeira vez, credenciais/estado persistidos,
  alerta ativo quando a sessão expirar.
- **Reconciliação de estado obrigatória ao subir**: o motor lê as posições reais da corretora ao
  iniciar, nunca confia no que está em memória — achado do Conselho sobre teste de caos (§7).
- **Kill switch**: sempre acessível, fecha tudo e pausa novas entradas imediatamente.

## 5. Dados e logs

```sql
grid_sessions(id, symbol, direction, opened_at, closed_at, config_version_id, regime_at_open,
              status[open|closed_tp|closed_basket_sl|closed_time_stop|closed_virtual_stopout|
                     closed_manual|closed_kill_switch])

grid_levels(id, session_id, ts, leg_index, lot_size, requested_price, fill_price, slippage,
            bid_at_fill, ask_at_fill, spread_at_fill, signal_to_execution_latency_ms)

session_snapshots(id, session_id, ts, weighted_avg_price, levels_open, floating_pnl_virtual,
                   floating_pnl_real, virtual_margin_used, virtual_margin_level)
-- gravado continuamente (mark-to-market), não só no fechamento — grid só registra lucro quando a
-- cesta bate meta, então o log de fechados sempre parece bom mesmo indo pra ruína (achado central
-- do Conselho sobre a pergunta 4 original)

closures(id, session_id, ts, close_reason, realized_pnl_gross_virtual, realized_pnl_net_virtual,
         realized_pnl_gross_real, realized_pnl_net_real, mae_virtual, mfe_virtual,
         total_spread_paid, total_swap_paid, levels_used, duration_seconds)

config_versions(id, name, grid_spacing_pips, max_levels, lot_size, basket_sl_pct,
                time_stop_hours, take_profit_pct, regime_filter_adx_threshold, active_from,
                active_to, notes)

baselines(id, session_id, buyhold_same_symbol_pnl, no_trade_pnl, window)
```

Todo registro carrega `config_version_id`. Três testes que só esse schema permite, e são o coração
da validação (achado do Conselho):

1. `spread_total_pago / P&L_bruto` por cesta — se alto, o "aprimoramento de preço médio" é custo de
   transação disfarçado de estratégia. Calcular o piso antes de rodar:
   `spread_médio × pernas_por_cesta × cestas_por_dia` é o que a estratégia precisa superar só para
   empatar.
2. P&L líquido marcado a mercado em **instantes escolhidos aleatoriamente**, não só quando as
   cestas estão fechadas — "estou lucrando" medido só sem posição aberta é tautológico.
3. Distribuição de MAE por cesta — cestas que fecharam no lucro mas passaram por drawdown flutuante
   profundo (ex. -80%) antes de reverter são o sinal mais claro de fragilidade: reverteram desta
   vez.

## 6. Painel de honestidade estatística

Nunca alegar taxa de acerto sem N mínimo (mostrar `N=X cestas · SEM VALIDADE ESTATÍSTICA (mín.
300)` até bater o gate do §7, número revisado pra cima — ver §7); sempre P&L bruto **e** líquido
lado a lado, nunca só um; Kill Switch sempre visível; toggle de banca fictícia permanente e
impossível de ignorar; split contra as duas baselines (buy-and-hold do mesmo símbolo, não operar).

## 7. Gate de validação antes de capital real

Números revisados pelo Conselho a partir do v1 — mais rigorosos, não mais frouxos:

- **Gate 0, bloqueante**: risk engine virtual (§3) implementado, testado, disparando stop out
  virtual de verdade. Sem isso a contagem abaixo nem começa.
- **300-500 cestas fechadas** (não ordens individuais — a unidade estatística é o ciclo de médio).
- **Mínimo de 3 regimes distintos, avaliados separadamente, nunca em média agregada**: lateral de
  baixa volatilidade; tendência direcional sustentada de múltiplas horas; pelo menos um evento de
  notícia relevante para o par (ex. decisão RBA/BoC, CPI).
- **Mínimo de 2 pares**, não só AUDCAD — separa "a estratégia funciona" de "esse par ficou lateral
  nesse mês".
- **Drawdown máximo definido antes e nunca revisado**: se a equity virtual cair do teto definido em
  `config_version` (ponto de partida: 30% do pico), o motor para e reavalia — "deixa rodar mais um
  pouco" é o mecanismo pelo qual contas de grid morrem.
- **Critério de falsificação explícito, escrito antes de rodar**: uma única cesta que atinja o
  basket stop-loss em condições que o filtro de regime deveria ter evitado é refutação do desenho,
  não outlier a ignorar.
- **Baseline obrigatório**: buy-and-hold do par no mesmo período, mesmo nocional.
- **Revisão humana manual de 100% das cestas que fecharam no vermelho**, uma por uma.
- **Teste de caos**: queda de conexão com cesta aberta, restart do processo com posições no
  mercado, spread alargando 5×. O motor reconcilia estado com a corretora ao subir, nunca assume
  que a memória é verdade.
- **Armadilha de transferência de regime**: demo tem spread artificialmente estável, sem requote,
  liquidez simulada "infinita" — grid é extremamente sensível a exatamente essas três coisas. O
  primeiro passo com fundos reais não é escalar, é o menor lote possível **em paralelo com a
  demo**, comparando as duas curvas de equity lado a lado. Se divergirem, o edge medido em demo era
  artefato de execução, não edge real.
- Nenhuma credencial de execução real em processo com permissão ampla.
- Transição para real é **decisão humana explícita, nunca automática**, mesmo com todos os
  critérios batidos.
- Faltando qualquer um desses pontos, o motor continua restrito a banca fictícia — modo real é
  *outro PRD*.

## 8. Fora de escopo (v2)

- Execução com fundos reais ou conexão de conta com saldo real.
- Múltiplos símbolos ou múltiplas contas/corretoras em paralelo (fica pra depois de validar a
  hipótese numa conta só — não inflar o MVP com infraestrutura de N contas antes de saber se há
  edge).
- Otimização automática de espaçamento/tamanho de grid (ML/bayesiana) — sem dado suficiente,
  overfita ruído.
- Estratégias de sizing que escalam com perda (martingale, anti-martingale agressivo).

## 9. Riscos

- **Risco central, sem critério de entrada validado (§1)**: o desenho é gestão de risco aplicada a
  ruído — valor esperado negativo conhecido antes do primeiro teste, "alta frequência" só acelera a
  chegada lá. Mitigação parcial: filtro de regime (§3.8), medido no modo paper (§11) — se não gerar
  diferença mensurável após 500 cestas, não há edge, e o projeto vira exercício de engenharia, não
  caminho para capital real.
- **Risco central do grid em si**: parece lucrativo por muito tempo acumulando ganhos pequenos e
  frequentes, até uma tendência forte gerar uma perda rara e grande. Mitigação: stop de drawdown
  duro (§3.4), nunca "fé em reversão".
- **Margem fantasma** se o Gate 0 (§3) não for implementado antes de qualquer teste — invalida
  qualquer número coletado depois.
- **Transferência de regime demo→real** (§7) — o que "funciona" com spread/liquidez de demo pode
  ter dinâmica de custo totalmente diferente com capital real, mesmo pequeno.
- **Hedge mode como custo disfarçado de neutralidade** (§3.7) — paga spread e swap dos dois lados
  sem reduzir risco.
- **Incentivo desalinhado**: alta frequência com valores baixos lucra garantidamente para a
  corretora via spread, independente do resultado do usuário — calcular
  `spread_médio × entradas_por_cesta × cestas_por_dia` antes de escrever a primeira linha de lógica
  (ver §5).
- **Fonte única e frágil** se a rota de execução final for scraping — mudança de DOM pode derrubar
  a automação sem erro fatal, só devolvendo estado velho.
- **Overfitting de configuração** ao escolher `config_version` vencedora sobre janela curta de
  mercado — mitigado pela exigência de ≥3 regimes no gate do §7.

## 10. Perguntas em aberto

**Bloqueantes, resolvíveis por verificação (Fase 0, esta semana):**

1. `MetaQuotes-Demo` aceita conexão via MT5 desktop com as mesmas credenciais? **Parcialmente
   respondida, ainda bloqueada**: o login interativo funciona (terminal conecta, mostra
   cotações/conta normalmente), mas o pacote Python oficial `MetaTrader5` falha em anexar via IPC
   (`Authorization failed` e depois `IPC timeout`, root cause não encontrada — eliminado admin,
   antivírus/firewall, diálogo modal, toggle de algotrading via API Python externa). Ver
   `Scalpx-Vault/armadilhas/IPC timeout no pacote MetaTrader5 mesmo com terminal logado.md`.
   Candidatos pra próxima sessão: pin de versão do pacote, login explícito via `.env`, isolar o
   AI Assistant nativo do terminal como variável.
2. Especificação exata de AUDCAD (lote mínimo, tick value, margem por lote) e alavancagem da conta.
   Resolve se a banca de teste do §2 é 10, 300-500, ou conta cent — e portanto se o pedido original
   é executável como formulado. Custo: ~10 minutos.

**Não bloqueantes, mas decisão do usuário, não minha (ver ADR 001):**

3. Banca de teste final — 10 USD literal (1 posição só, sem cesta), 300-500 USD (recomendação do
   Conselho, mede % em vez de valor absoluto), ou conta cent, depois de ler a pergunta 2 acima.

**Não resolvível por verificação rápida — é o próprio objetivo do projeto:**

4. Existe edge no sinal de entrada, ou "caçar alvos" é ruído com custo de transação positivo? Só as
   500 cestas em modo paper, segmentadas por regime (§11), respondem isso.

**Secundárias, técnicas:**

5. Espaçamento de grid ideal por instrumento/volatilidade — fixo por instrumento ou dinâmico por
   ATR/volatilidade recente?
6. Frequência real de fill viável: quantas entradas por hora o terminal/corretora aguenta sem
   rate-limit ou sem o spread comer a vantagem de "alta frequência"?

## 11. Roadmap

| Fase | Entrega | Gate de saída |
|---|---|---|
| **0 — esta semana** | Login MT5 desktop com as credenciais atuais (pergunta 1, **parcialmente feito**: login interativo ok, bridge Python ainda bloqueado); ler especificação completa de AUDCAD e alavancagem da conta (pergunta 2, ainda não feito) | Arquitetura de execução e tamanho de banca travados |
| **1** | Logger completo (§5) — **feito** (`scalpx/storage.py`, schema SQLite). Risk engine virtual (Gate 0, §3) — **ainda não implementado**, motor de grid em papel roda sem stop-out virtual de verdade por enquanto | Stop out virtual disparando de verdade em teste controlado |
| **2 — modo paper, 2 semanas** | **Bootstrapado**: `scalpx/price_feed.py` (headless próprio, leitura de preço real, ver ADR 002) + `scalpx/grid_engine.py` (grid/DCA em papel, PRD §3) validados de ponta a ponta com tick real do AUDCAD. Falta rodar por tempo suficiente pra juntar amostra | Razão `custo/P&L bruto` (§5) medida sem arriscar nada; primeira leitura de se o filtro de regime muda alguma coisa |
| **3 — execução real na demo** | Teto apertado (máx. 5 pernas), filtro de regime ativo, basket SL duro, painel de honestidade (§6) | 100+ cestas fechadas, pipeline estável 7 dias |
| **4** | Acumular até bater o gate completo do §7 | 300-500 cestas, ≥3 regimes, ≥2 pares, baseline batido |
| **5** | PRD separado de capital real | Todos os critérios do §7, incluindo comparação de curva de equity real vs. demo em paralelo |
