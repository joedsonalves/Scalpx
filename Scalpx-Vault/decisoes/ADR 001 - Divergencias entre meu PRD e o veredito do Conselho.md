---
tags: [decisao]
---

# ADR 001 — Onde o veredito do Conselho diverge do meu PRD (dois itens ainda sem decisão)

**Status: parcialmente incorporado ao `PRD.md` (v2).** O rigor técnico (risk engine, logging,
regra de hedge, filtro de regime, gates) entrou direto na v2. **Dois itens ficaram como pergunta em
aberto, não decididos por mim sozinho** — mudam a premissa que o usuário definiu (banca de 10 USD)
ou a arquitetura que eu tinha recomendado, e merecem uma conversa, não uma sobrescrita silenciosa.
Veredito completo em
[[../sessoes/2026-09-10 - PRD Scalpx - veredito do Conselho]].

O Conselho (5 personas + Presidente, briefing cru sem minha opinião de PRD) convergiu em cinco
personas independentes nos pontos abaixo — não é opinião isolada de uma persona.

## 1. Furo estrutural que meu PRD v1 não tinha pego: o remapeamento de banca é só rótulo de tela

`virtual = 10 + (real - 100000)` (PRD v1 §2) muda o que aparece no log, mas **não muda como a
corretora calcula margem, margin call e stop out** — isso continua sendo calculado sobre os 100 000
USD reais da conta demo. Consequência: o motor roda em condições de margem praticamente infinita
durante todo o teste. Ele nunca vai levar um stop out forçado nem esbarrar em "sem margem para a
6ª perna" — que é exatamente o cenário que precisamos validar antes de arriscar qualquer coisa.
**O teste, do jeito que o PRD v1 desenhou, aprova qualquer estratégia, inclusive as ruins.**

**Incorporado na v2 sem ressalva** (não é decisão de produto, é correção técnica): um *risk engine*
virtual próprio que replica a mecânica da corretora sobre a banca virtual — calcula margem exigida
por perna usando a especificação real do símbolo, mantém margem livre e nível de margem virtuais, e
dispara stop out virtual (fecha a cesta à força) quando o nível cruzar o threshold da corretora.
Sem isso, nenhuma estatística coletada depois vale alguma coisa — é Gate 0, bloqueante, antes de
qualquer outra contagem.

## 2. Ainda em aberto — o pedido literal de "10 USD" pode ser matematicamente inviável

Estimativa do Conselho (não confirmada — precisa ler a especificação real de AUDCAD no terminal):
0.01 lote AUDCAD ≈ 650 USD de nocional; a 1:100 de alavancagem, margem por perna ≈ 6,50 USD. Numa
banca de 10 USD virtuais, **uma única perna já consome ~65% da margem** — a segunda praticamente
não cabe. Não é questão de calibrar parâmetro; é aritmética de lote mínimo. "Entradas muito baixas
com alta frequência melhorando o preço médio" pode simplesmente não ser executável com banca de 10.

Três saídas que o Conselho colocou na mesa, nenhuma escolhida por mim:

| Saída | O que muda |
|---|---|
| **A — banca virtual de 300–500 USD** | Cabe cesta de 6-10 pernas com folga; testa o desenho pedido. Recomendação do Conselho. Muda a régua de sucesso: medir retorno % e drawdown % (transfere pra qualquer banca real), não valor absoluto de 10→140. |
| **B — conta cent**, se a corretora oferecer | 10 USD vira 1000 cents, lote mínimo fica granular de verdade. Depende de existir esse tipo de servidor. |
| **C — manter 10 USD literal** | Sobra 1 posição por vez. Não existe cesta, não existe preço médio — descarta o pedido original. |

**Isso muda a régua de sucesso que o usuário definiu** (100 000 real = 10, 100 130 = 140). Não
troquei isso na v2 sem validar — fica registrado como pergunta em aberto no `PRD.md` §10 até o
usuário decidir, depois de ler a especificação real do símbolo (10 minutos, ver §6 do veredito).

## 3. Arquitetura de execução — o Conselho diverge do meu PRD v1, e com razão técnica forte

Meu PRD v1 recomendava navegador headless (Playwright) contra `web.metatrader.app`, no mesmo padrão
do ADR-002 do MemeAlpha. **As cinco personas do Conselho convergem que essa é a pior rota possível
para este caso específico**, por três razões independentes:

1. **Física**: automação de DOM tem latência de centenas de ms a segundos por ação. "Alta
   frequência" e "headless browser" são fisicamente incompatíveis na escala que scalping exige —
   diferente do MemeAlpha, que não precisa de latência de milissegundos para checar carteiras 2x/dia.
2. **Fragilidade**: sem changelog, sem SLA; um deploy da corretora quebra o app no meio de uma
   cesta aberta, sem aviso.
3. **Termos de uso**: automação de UI não documentada normalmente viola ToS. Em demo, risco de
   banimento de conta. **Em conta real, risco de perda de fundos sem recurso.**

**Hipótese alternativa do Conselho, não verificada ainda**: `MetaQuotes-Demo` tem nome de servidor
MT5 padrão — é provável que as mesmas credenciais conectem direto num terminal MT5 desktop. Se
confirmar, o pacote Python oficial `MetaTrader5` resolve tudo, e o problema "não há API" deixa de
existir. Rota: VPS Windows (~15 USD/mês) + terminal MT5 + pacote oficial. Se não conectar, bridge de
terceiro (MetaApi etc.) antes de scraper próprio.

**Incorporado na v2 como novo default, condicionado a uma verificação de 30 minutos** (login no MT5
desktop com as mesmas credenciais) que abre o roadmap como Fase 0, item 1 — não decidi trocar de
arquitetura sem essa checagem primeiro, mas a razão técnica do Conselho é forte o suficiente (cinco
personas independentes, mesmo argumento de física de latência) para eu já assumir isso como
hipótese principal em vez de manter o headless como default.

## 4. Regras novas que o meu PRD v1 não tinha, incorporadas direto

- **Hedge mode nunca usado para "neutralizar" perda.** Abrir posição oposta em vez de fechar a
  perdedora não reduz risco — dobra margem e paga spread/swap nos dois lados. Parece controle de
  risco na tela, é alavancagem escondida no book. Ver `Scalpx-Vault/regras/`.
- **Filtro de regime** (ADX > 25 ou ATR acima do percentil 80) bloqueia abertura de cesta nova.
  Descrito pelo Conselho como "a única coisa que pode dar edge de verdade" nesse desenho — sem ele,
  o motor é só gestão de risco aplicada a ruído.
- Números concretos de trava que meu PRD v1 deixava genéricos: teto duro de 6 pernas (não
  "configurável sem teto"), basket stop-loss em -8% da banca virtual nunca revisado depois de ver
  perda, stop por tempo de 12h, TP calculado líquido de spread × pernas.
- Gates mais específicos: 300-500 **cestas fechadas** (não trades), ≥3 regimes incluindo evento de
  notícia (RBA/BoC/CPI), ≥2 pares (não só AUDCAD), critério de falsificação explícito definido
  antes de rodar, teste de caos (queda de conexão, restart com posição aberta, spread 5x — motor
  reconcilia estado com a corretora ao subir, nunca confia na memória).
- Logging bem mais rico: mark-to-market contínuo (não só no fechamento — grid só registra lucro
  quando a cesta bate meta, então o log de fechados sempre parece bom mesmo indo pra ruína), MAE/MFE
  por cesta, spread pago / P&L bruto como teste explícito de "isso é edge ou custo de transação
  disfarçado".

## 5. A pergunta que nenhum PRD (o meu nem o v1) respondia: existe edge de entrada, ou é ruído?

Convergência das cinco personas, não é só o Contrariador sendo contrário: money management (grid,
preço médio, cesta) é **gestão de risco, não previsão**. "Caçar alvos 24h" sem critério de entrada
com edge direcional validado estatisticamente é entrada essencialmente aleatória — e ruído com custo
de transação positivo tem valor esperado negativo conhecido *antes* do primeiro teste; alta
frequência só acelera a chegada até lá. O usuário nomeou certo — "gambling" — e o desenho técnico
confirma o nome.

**Isso não é motivo para parar.** É motivo para a pergunta certa não ser "como tornar o gambling
mais eficiente" e sim "o que precisaria ser verdade sobre o sinal de entrada para isso deixar de
ser gambling". O filtro de regime (§4 acima) é a primeira tentativa honesta de resposta — fica
registrado como a pergunta mais importante do `PRD.md` §10, não resolvida por verificação rápida,
só pelo modo paper de 500 cestas segmentadas por regime.

## Atualização — MetaApi pausado, custo real é menor que a estimativa do Conselho

Cheguei a abrir o formulário de "Add MetaTrader account" na MetaApi: custo mostrado na config
básica (Forex API, MT5, região London, confiabilidade High) foi **USD $0.0126/hora** (~9 USD/mês se
rodar contínuo) — bem abaixo da estimativa do Conselho (30-70 USD/mês), e a doc deles diz que a
primeira conta tem uso de API gratuito (não confirmado se esse valor mostrado já é coberto por
isso). Pausei antes de confirmar (login MT5 dentro do formulário deles ainda não foi feito) — decisão
do usuário foi guardar essa rota e seguir para o modo paper via ADR 002 (headless só leitura),
que não depende de nenhuma execução resolvida.

## O que eu não decidi sozinho

Os itens 2 e 3 (tamanho real da banca virtual, e a troca de arquitetura de headless para MT5
desktop) mudam premissa e produto o suficiente para não reescrever por cima sem o usuário — mesmo
cuidado que o MemeAlpha registrou na ADR 006 dele. Ficam como perguntas em aberto no `PRD.md` §10
até resolver com uma tarde de verificação (login MT5 desktop + leitura da especificação de AUDCAD)
e uma conversa sobre qual saída da tabela do item 2 faz mais sentido.
