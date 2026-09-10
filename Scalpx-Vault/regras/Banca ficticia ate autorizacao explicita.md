---
tags: [regra]
---

# Banca fictícia até autorização explícita

O motor só opera sobre a conta demo, com a leitura de banca remapeada para 10 USD virtuais
(`virtual = 10 + (real - 100000)`, ver `PRD.md` §2). Nenhuma execução com fundos reais acontece sem
o usuário autorizar explicitamente e sem bater todos os critérios do gate de validação (`PRD.md`
§7). Ver [[../decisoes/ADR 001 - Divergencias entre meu PRD e o veredito do Conselho]] quando
existir.
