---
tags: [armadilha]
---

# `storage_state` do Playwright não basta pra manter sessão logada nesse terminal

Ao montar o coletor de preço headless (`scalpx/price_feed.py`), a primeira tentativa usou
`context.storage_state(path=...)` (só cookies + localStorage) pra persistir o login entre a sessão
headed (login manual) e a sessão headless (coleta). Resultado: a sessão headless caía direto na
tela de login (`Conectar-se à conta`), mesmo com o `storage_state` salvo depois de confirmar
`"Saldo"` no texto da página durante o login manual.

**Causa provável**: esse terminal usa algo que `storage_state` não captura (IndexedDB é o principal
suspeito — Playwright historicamente só serializa cookies e `localStorage`).

**Fix**: trocar `browser.new_context(storage_state=...)` por
`chromium.launch_persistent_context(user_data_dir=...)` — persiste o diretório de perfil inteiro
(cookies, localStorage, IndexedDB, cache, service workers), não só um subconjunto serializado.
Login manual uma vez com `headless=False` nesse mesmo `user_data_dir`, e toda sessão headless
seguinte reusa o mesmo diretório. Funcionou de primeira depois da troca.
