# Scalpx — Índice

Cérebro do projeto. Consultar antes de mexer, atualizar na mesma entrega que gerou o aprendizado.

## O que é o Scalpx

Bot de scalping que:
- opera grid/DCA de lote fixo num símbolo do MetaTrader Web, melhorando o preço médio de uma cesta
  de posições com entradas pequenas e frequentes;
- fecha a cesta por meta de saída sobre o preço médio ponderado, nunca por posição isolada;
- tem stop de drawdown duro por sessão de grid, nunca desligado, sem martingale/multiplicador de
  lote;
- roda 24/7 sobre banca fictícia (conta demo remapeada para 10 USD virtuais) enquanto o app está em
  desenvolvimento, registrando histórico e métricas de acerto contra baseline.

## Mapa

- [[Arquitetura]] — como as peças se encaixam
- `decisoes/` — decisões e a alternativa recusada (ADRs, inclusive o cruzamento com o Conselho)
- `regras/` — as poucas regras que governam tudo
- `armadilhas/` — o que já sabemos que quebra, abrir antes de mexer na área
- `medicoes/` — perguntas em aberto com método definido, ainda sem número
- `sessoes/` — histórico de sessões e deliberações (inclusive as do Conselho, quando acionado)

## Fora deste vault

- `PRD.md` (raiz do repo) — escopo e requisitos do produto
- `CLAUDE.md` (raiz do repo) — notas técnicas para sessões futuras
- Conselho de conselheiros (adaptado para cripto/finanças/bots de trade) vive em
  `../MemeAlpha/MemeAlpha/CLAUDE-CONCIL/`, projeto irmão fora deste repo — ferramenta de apoio ao
  desenvolvimento, não um componente do bot em runtime, acionado só quando solicitado
  explicitamente.
