---
tags: [armadilha]
---

# Margem calculada sobre o saldo real, nunca sobre a banca virtual

`virtual = 10 + (real - 100000)` é só uma etiqueta de exibição no log. A corretora continua
calculando margem, margin call e stop out sobre os 100 000 USD reais da conta demo — não sobre os
10 (ou 300, ou o que for) virtuais. Sem um risk engine próprio replicando essa mecânica sobre a
banca virtual, o motor roda em margem praticamente infinita e nunca leva um stop out forçado: o
teste aprova qualquer estratégia, inclusive as ruins, porque o único cenário que precisa validar
(sequência adversa que quebra a cesta) não consegue acontecer. Achado do Conselho — ver
[[../decisoes/ADR 001 - Divergencias entre meu PRD e o veredito do Conselho]] e `PRD.md` §3 (Gate 0,
bloqueante).
