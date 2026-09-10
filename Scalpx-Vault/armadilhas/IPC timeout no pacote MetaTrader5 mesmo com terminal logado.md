---
tags: [armadilha]
---

# IPC timeout no pacote `MetaTrader5` mesmo com terminal logado

Tentativa de verificação da Fase 0 (`PRD.md` §10, pergunta 1) — se `mt5.initialize()` do pacote
Python oficial conecta no terminal desktop já logado na conta observada no `web.metatrader.app`.

**Resultado: bloqueado nesta sessão, causa raiz não encontrada.**

Sequência observada:
1. Primeiras tentativas: `(-6, 'Terminal: Authorization failed')` — Journal do terminal mostrava
   `'5055742904': authorization on HonorProMU-Demo failed (Invalid account)`, mesmo com o terminal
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

**Não tentado ainda, candidatos pra próxima sessão**:
- Pinning de uma versão mais antiga do pacote `MetaTrader5` (mismatch de versão entre o pacote
  (5.0.6180) e um build de terminal muito recente (6184) é uma causa documentada em relatos de
  terceiros para esse mesmo erro).
- `mt5.initialize()` com `login`/`password`/`server` explícitos em vez de anexar à sessão já
  logada (via variáveis de ambiente num `.env` local, nunca hardcoded nem colado em chat).
- Testar em conta limpa sem o AI Assistant/MCP nativo do terminal habilitado (não deveria
  interferir, mas não foi isolado como variável).

**Efeito no roadmap**: `PRD.md` §4 mantém o MT5 desktop como hipótese preferida (razão técnica do
Conselho continua válida), mas a Fase 0 não fechou essa pergunta — decisão de arquitetura segue em
aberto até resolver isso ou decidir partir pro plano B (bridge de terceiro) sem mais tentativas
cegas.
