#!/bin/sh
# Instala/atualiza as ferramentas de pesquisa usadas no desenvolvimento do Scalpx
# (checagem de espacamento de grid, referencia de fontes/APIs de dados de mercado).
# Nao versionadas: vendor/ e o pacote agent-reach ficam fora do git (.gitignore).
set -e

echo "== Agent-Reach (acesso a redes sociais/web para pesquisa) =="
pip install --quiet https://github.com/Panniantong/agent-reach/archive/main.zip
agent-reach install --env=auto
agent-reach doctor

echo
echo "== public-apis (referencia de fontes de dados, vendorizado em vendor/) =="
mkdir -p vendor
if [ -d vendor/public-apis ]; then
    git -C vendor/public-apis pull --ff-only
else
    git clone --depth 1 https://github.com/public-apis/public-apis.git vendor/public-apis
fi

echo
echo "Pronto. Twitter/Reddit/etc precisam de cookie proprio - rode 'agent-reach doctor'"
echo "e siga as instrucoes de cada canal quando for usa-lo de verdade."
