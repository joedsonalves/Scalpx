---
tags: [armadilha]
---

# Gráfico ao vivo esquenta a CPU mesmo headless (94-95°C)

O coletor de preço (`scalpx/price_feed.py`) só precisa do texto do painel de cotações, mas a
página inteira do terminal carrega — inclusive o gráfico de velas, redesenhado continuamente em
`<canvas>`. Rodando o modo paper por alguns minutos, a CPU da máquina bateu **94-95°C** duas vezes
seguidas, mesmo headless (sem janela visível) e mesmo depois de aumentar o poll de 2s pra 3s.

**Descartado como causa**: intervalo de polling (2s → 3s não mudou nada) e paralelismo — limitar a
árvore de processos a 2 núcleos via `ProcessorAffinity` também não ajudou (na verdade pode ter
piorado: mesmo trabalho total concentrado em menos núcleos tende a rodar cada núcleo mais quente,
não mais frio).

**Causa real**: o `<canvas>` do gráfico de velas continua sendo redesenhado a cada tick de preço
mesmo headless — é renderização de verdade acontecendo, não só leitura de DOM. Combina com o
achado antigo do MemeAlpha (`Screenshot trava em páginas com gráfico pesado`): esse tipo de gráfico
é pesado pro navegador de um jeito geral, headless ou não.

**Fix**: em `stream_ticks()`, depois de carregar a página, remove todos os `<canvas>` via JS
(`document.querySelectorAll('canvas').forEach(c => c.remove())`), reduz o viewport pra 200x200, e
lança o Chromium com `--disable-gpu`. Temperatura caiu pra 52-55°C (normal) rodando o mesmo tempo
que antes batia 94-95°C.

**Lição pra próximas automações de navegador nesse projeto**: qualquer página com gráfico
ao vivo é candidata a esse mesmo problema — sempre que o objetivo for só ler texto/dado, matar o
canvas/elemento de gráfico antes de deixar rodando por muito tempo, não confiar que "headless" por
si só já é leve.
