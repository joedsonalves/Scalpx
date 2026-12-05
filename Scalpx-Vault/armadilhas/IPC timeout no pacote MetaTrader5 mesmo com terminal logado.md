---
tags: [armadilha]
---

# IPC timeout no pacote `MetaTrader5` mesmo com terminal logado

Tentativa de verificação da Fase 0 (`PRD.md` §10, pergunta 1) — se `mt5.initialize()` do pacote
Python oficial conecta no terminal desktop já logado na conta observada no `web.metatrader.app`.

**Resultado: bloqueado nesta sessão, causa raiz não encontrada.**

Sequência observada:
1. Primeiras tentativas: `(-6, 'Terminal: Authorization failed')` — Journal do terminal mostrava
   `'<conta demo>': authorization on HonorProMU-Demo failed (Invalid account)`, mesmo com o terminal
   web mostrando servidor `MetaQuotes-Demo` pro mesmo login. Hipótese: o autocomplete do servidor
   no login desktop resolveu pro broker/servidor errado (login MT5 não é único globalmente, só por
   servidor).
2. Depois de reabrir o terminal e logar com sucesso interativo (gráfico e cotações normais, sem
   diálogo pendente) o erro mudou pra `(-10005, 'IPC timeout')` — consistente em 4+ tentativas.
3. Eliminado como causa: terminal/sessão rodando como administrador (testado com e sem), antivírus
   (não instalado na máquina), firewall (desativado), diálogo modal aberto sobre o terminal
   (nenhum), e o toggle específico "Desativar algotrading por meio de uma API Python externa" em
   Ferramentas → Opções → Experts (nunca esteve marcado).
4. Confirmado que "Permitir algotrading" e "Permitir DLL externo" estavam marcados o tempo todo.

**Ambiente**: MT5 build 6184, pacote `MetaTrader5==5.0.6180` (via `uv pip install`, Python 3.11,
venv em `Scalpx/.venv`), Windows 11. Terminal roda como front-end de um broker chamado
`HonorProMU` (nome real por trás do rótulo genérico `MetaQuotes-Demo` do terminal web) — ver ADR
001 §3 para o contexto completo.

**Também eliminado**: pin do pacote pra `5.0.6162` (versão anterior à `5.0.6180` instalada) — erro
idêntico. Como a numeração do pacote já acompanha de perto o build do terminal (6180 vs. build
6184), mismatch de versão não parece ser a causa; voltamos pra `5.0.6180`.

**Também eliminado**: `mt5.initialize(path=..., portable=True)` — vários relatos de terceiros
apontam modo portátil como fix específico pra esse tipo de falha de bridge, mas deu o mesmo `IPC
timeout`. **Efeito colateral encontrado**: passar `path=` explícito pro `initialize()` parece matar
e reiniciar o processo `terminal64.exe` (PID mudou antes/depois da chamada) em vez de só anexar na
instância já logada — o que pode explicar timeouts recorrentes, já que o terminal relançado precisa
reautenticar do zero e provavelmente não termina a tempo do timeout interno do IPC. Script revertido
pra `mt5.initialize()` sem argumentos (comportamento mais seguro, não força relançamento).

**Não tentado ainda, candidatos pra próxima sessão**:
- `mt5.initialize()` com `login`/`password`/`server` explícitos (sem `path`) — via variáveis de
  ambiente num `.env` local, nunca hardcoded nem colado em chat.
- Testar em conta limpa sem o AI Assistant/MCP nativo do terminal habilitado (o Journal mostra
  `MCP started on 127.0.0.1:22346` rodando por padrão nesse build — não isolado como variável).
- Testar com uma conta demo nova, criada direto pelo próprio MT5 desktop (em vez de uma conta
  aberta originalmente pelo `web.metatrader.app`), pra isolar se o problema é específico dessa
  conta/broker ou do ambiente local.
- Ferramenta de terceiro **MT5 Console** (earnforex.com) — CLI dedicado pro MT5 que não depende do
  bridge Python; não testada ainda, mas é uma rota alternativa de automação via linha de comando se
  o bridge Python continuar bloqueado.

**Recomendação depois de ~10 tentativas nesta sessão**: parar de insistir no bridge Python local por
agora. Ver ADR 001 §3 — plano B do Conselho (bridge de terceiro tipo MetaApi) evita essa classe
inteira de problema de IPC local.

**Efeito no roadmap**: `PRD.md` §4 mantém o MT5 desktop como hipótese preferida (razão técnica do
Conselho continua válida), mas a Fase 0 não fechou essa pergunta — decisão de arquitetura segue em
aberto até resolver isso ou decidir partir pro plano B (bridge de terceiro) sem mais tentativas
cegas.
