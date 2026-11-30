# Case Atlas Release Service

Serviço para registrar pedidos e disponibilizar cópias autorizadas em XLSX. Os CSVs continuam sendo as fontes e não são alterados. O custom skill carrega apenas a política geral e o perfil da persona escolhida; o modelo do workspace executa avaliações separadas do facilitador e do stakeholder. O serviço exige que ambos permitam o escopo e aplica a interseção de dados antes de gravar um workbook `.xlsx` válido.

## Estado

O backend e o custom skill estão instalados na VPS. O código deste repositório grava liberações em XLSX; a versão alterada passa a valer na VPS após sincronizar os arquivos e reconstruir o serviço. O skill lê `workspace.name`, `user_id` e `trackedChatId` do contexto interno do AnythingLLM 1.19.0; esses metadados não são argumentos do modelo. A documentação pública não promete esses campos, então falta validar uma invocação real e repetir esse teste após atualizações do AnythingLLM. Sem workspace, usuário ou chat no contexto, o skill falha fechado.

Para julgar um pedido novo, o skill busca no serviço a política geral e somente o perfil da persona selecionada. O texto da política/perfil e as últimas 12 mensagens do chat são enviados ao modelo configurado no workspace para duas avaliações separadas. O CSV original e suas linhas não são enviados ao modelo. O serviço recebe apenas a requisição estruturada e as decisões finais.

No ambiente verificado, o provider do AnythingLLM é `generic-openai` com endpoint `router.hostinger.com`. Assim, a política/perfil selecionados e as últimas 12 mensagens usadas na negociação passam por esse provider durante as duas avaliações. O CSV original e suas linhas não são enviados ao modelo. Essa transferência foi autorizada para a ativação atual.

O Caddy publica a rota de download e encaminha a sessão Bearer do AnythingLLM sem alterá-la. A cada download, o serviço consulta o endpoint autenticado `/api/workspace/case_atlas`; o acesso depende da sessão atual e da permissão do usuário no workspace. O link não carrega token na URL. O contêiner do serviço não publica porta no host; executado fora do Compose, o servidor escuta em `127.0.0.1` por padrão.

## Executar localmente

Requer Python 3.12 e `openpyxl` (declarado em `requirements.txt`).

```bash
export CASE_RELEASE_SOURCE_DIR=/opt/agent-projects/case_lab/99_Facilitador/data_room_seed
export CASE_RELEASE_STORAGE_DIR=/opt/agent-projects/case_lab/case_release_storage
export CASE_RELEASE_API_TOKEN='<segredo aleatório com pelo menos 32 caracteres>'
export CASE_RELEASE_WORKSPACE_VERIFY_URL='http://anythingllm:3001/api/workspace/case_atlas'
export CASE_RELEASE_WORKSPACE_SLUG='case_atlas'
export CASE_RELEASE_HOST=127.0.0.1
export CASE_RELEASE_PORT=8091
python3 -m pip install -r requirements.txt
python3 -m release_service
```

Mantenha `CASE_RELEASE_STORAGE_DIR` fora do Git e faça backup de `releases.sqlite3` e `artifacts/` juntos. O mount de `99_Facilitador/data_room_seed` no processo/contêiner do serviço deve ser somente leitura. Nunca monte `99_Facilitador/` no AnythingLLM dos consultores. `gerar_data_room.py` cria um CSV e um XLSX por tabela na base; o serviço lê o CSV e grava cada liberação como XLSX.

Gere o token de API fora do repositório, por exemplo com `python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`. Não reutilize a chave administrativa do AnythingLLM.

## Container preparado para a VPS

[`compose.release.yml`](../compose.release.yml) conecta o serviço às redes Docker `anythingllm-ykt4_default` e `casa-girassois_default`, sem publicar porta no host. O diretório reservado entra somente em leitura; banco e artefatos ficam em armazenamento persistente fora do Git. O serviço está ativo na VPS como `case_lab-case-release-1`.

Os segredos ficam em `.env` (ignorado pelo Git, modo `0600`), e o diretório persistente pertence ao UID/GID `10001`. Para reconstruir após uma mudança de código, use `docker compose -f compose.release.yml up -d --build`. O skill chama `http://case-release:8091` pela rede do AnythingLLM; Caddy alcança o mesmo alias pela rede dele.

O skill está instalado em `/app/server/storage/plugins/agent-skills/case-atlas-release/` no contêiner AnythingLLM, ativo e configurado com `CASE_RELEASE_SERVICE_URL`, `CASE_RELEASE_API_TOKEN` e `CASE_RELEASE_DOWNLOAD_BASE_URL`. O token de API é usado apenas entre contêineres; não aparece no link entregue ao consultor. Para baixar, a página no mesmo host lê o JWT já mantido no `localStorage` do AnythingLLM e refaz a chamada com `Authorization: Bearer ...`; o serviço valida o JWT e a associação ao workspace usando o endpoint autenticado do AnythingLLM. O formato do runtime de identidade/chat é interno à versão 1.19.0; valide uma invocação real após atualizações do AnythingLLM.

## API privada

Envie `Authorization: Bearer $CASE_RELEASE_API_TOKEN` para criar pedidos, enviar decisões e consultar registros. Todas as mudanças são autenticadas; o token não deve aparecer no navegador, no link de download, nem em arquivos versionados.

Criar um pedido:

```http
POST /v1/requests
Content-Type: application/json
Authorization: Bearer <token>

{
  "origin_thread_id": "<referência confiável fornecida pelo adaptador>",
  "requester_id": "<identidade autenticada fornecida pelo adaptador>",
  "workspace": "Case Atlas",
  "file": "pedidos.csv",
  "purpose": "investigar atraso por semana",
  "safeguards": "somente campos necessários ao recorte",
  "columns": ["pedido_id", "data_pedido", "quantidade_pedida"],
  "date_from": "2026-08-01",
  "date_to": "2026-10-31"
}
```

O catálogo limita o arquivo e as colunas. Filtros de período usam o campo de data definido no catálogo; filtros por valores de linha, SQL, campos desconhecidos e caminhos fornecidos pelo modelo não são aceitos. Se a finalidade depender de outro filtro, a avaliação deve pedir esclarecimento. O serviço intersecta o pedido com os escopos propostos pelo facilitador e pelo stakeholder e rejeita propriedades de escopo não suportadas. Recusa, esclarecimento, conflito ou escopo vazio não geram arquivo. `requester_id` e `origin_thread_id` só têm valor de auditoria confiável quando vierem do adaptador autenticado; não os preencha com texto inferido pelo modelo.

Enviar decisão:

```http
POST /v1/requests/<request_id>/decision
Authorization: Bearer <token>
Content-Type: application/json

{
  "facilitator": {
    "outcome": "partial",
    "reason": "O período completo mistura ciclos não comparáveis.",
    "scope": {
      "file": "pedidos.csv",
      "columns": ["pedido_id", "data_pedido", "quantidade_pedida"],
      "date_from": "2026-09-01",
      "date_to": "2026-10-31"
    }
  },
  "stakeholder": {
    "outcome": "partial",
    "reason": "Aceito o recorte recente para essa análise.",
    "scope": {
      "file": "pedidos.csv",
      "columns": ["pedido_id", "data_pedido", "quantidade_pedida"],
      "date_from": "2026-09-01",
      "date_to": "2026-10-31"
    }
  }
}
```

Uma liberação bem-sucedida retorna `release_id`, escopo, hashes e número de linhas. O endereço de download é estável: `https://llm.armelfelipe.com.br/v1/releases/<release_id>/download`. Uma navegação direta abre a página mínima que usa a sessão AnythingLLM; a chamada autenticada retorna o tipo MIME de XLSX e um nome `.xlsx` para download. Pedidos com o mesmo propósito, escopo, salvaguardas e hash atual da fonte reutilizam o artefato ativo; um escopo mais restrito pode gerar uma cópia derivada do mesmo snapshot da fonte nessas mesmas condições. Se as salvaguardas ou a fonte mudarem, ou se o pedido for mais amplo ou tiver outra finalidade, haverá nova negociação. As liberações antigas mantêm seus próprios snapshots e permanecem disponíveis até revogação explícita.

## Fronteira de download no Caddy

O endpoint de download exige um JWT Bearer válido do AnythingLLM e confirma que a conta pode acessar o workspace `case_atlas`. Uma navegação direta sem cabeçalho retorna uma página mínima no mesmo host; ela lê `anythingllm_authToken` do `localStorage` e refaz a chamada com `Authorization: Bearer ...`. O token nunca vai na URL. O Caddy encaminha a rota e preserva o cabeçalho de autenticação:

```caddyfile
@case_release_download path_regexp release ^/v1/releases/[a-f0-9]{32}/download$
handle @case_release_download {
	reverse_proxy case-release:8091
}
```

Configure `CASE_RELEASE_WORKSPACE_VERIFY_URL` para o endpoint interno `GET /api/workspace/<slug>` do AnythingLLM e `CASE_RELEASE_WORKSPACE_SLUG` para o slug autorizado. A verificação falha fechada se o AnythingLLM estiver indisponível ou se o usuário não tiver acesso ao workspace. A API administrativa continua privada e usa `CASE_RELEASE_API_TOKEN`.

As operações administrativas de revogação usam `POST /v1/releases/<release_id>/revoke` com o token de API; não publique essa rota no Caddy. A configuração ativa expõe somente a rota de download por ID de release.

## Verificação local

Na raiz do projeto:

```bash
python3 -m unittest discover -s tests -v
```

Os testes cobrem catálogo/escopo CSV, geração de workbook XLSX, consenso, persistência, reutilização, revogação e autenticação HTTP. Eles não substituem o piloto integrado no AnythingLLM e no Caddy.
