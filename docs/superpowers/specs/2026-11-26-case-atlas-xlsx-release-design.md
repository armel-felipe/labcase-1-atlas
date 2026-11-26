# Entrega de arquivos XLSX — desenho

## Intenção

Disponibilizar os dados do Case Atlas nos dois formatos na base do projeto e entregar aos consultores arquivos `.xlsx` quando o sistema aplicar recortes, limpeza ou filtros antes do compartilhamento pelo AnythingLLM.

## Objetivos

- Preservar os CSVs atuais e gerar um XLSX correspondente para cada arquivo-fonte em `99_Facilitador/data_room_seed/`.
- Fazer com que toda liberação produzida pelo serviço, inclusive escopos parciais/reutilizados, seja XLSX válido e baixado como `.xlsx`.
- Preservar conteúdo, ordem de colunas, filtros por data, contagem de linhas, proveniência e imutabilidade da fonte.
- Documentar dependências, geração dos dados e verificação local para manutenção e deploy.

## Fora de escopo

- Alterar o catálogo, as permissões ou a política de liberação dos dados.
- Montar `99_Facilitador/` no AnythingLLM ou enviar linhas da fonte ao provedor LLM.
- Fazer upload binário por API do AnythingLLM; o fluxo atual retorna um link de download autenticado no chat.

## Abordagem escolhida

Manter CSV como fonte determinística e gerar XLSX paralelo para o Data Room e para cada artefato filtrado. Isso conserva o serviço e os hashes de fonte atuais, enquanto torna XLSX o formato efetivamente entregue. A alternativa seria migrar leitura e proveniência do serviço para XLSX, o que duplicaria mudanças em catálogo, leitura, hashes e validações sem atender melhor ao requisito. Não se deve apenas renomear CSV para XLSX: os artefatos precisam ser workbooks válidos.

## Restrições e decisões

- XLSX paralelo fica junto dos CSVs dentro de `99_Facilitador/data_room_seed/`.
- Um gerador reproduzível converte as saídas CSV em workbooks, com os cabeçalhos e linhas preservados como texto.
- O serviço escreve os artefatos em `.xlsx`; a resposta HTTP declara o MIME de XLSX e uma disposição de download com extensão `.xlsx`.
- A biblioteca `openpyxl` será declarada e instalada na imagem do serviço.
- O volume persistente de artefatos continua fora do Git. Dados versionados continuam sendo os dados sintéticos atuais; credenciais e dados operacionais reais não entram no commit.
- Documentação deve dizer que o repositório é público, conforme informado pelo mantenedor.

## Critérios de aceite

- Geração local materializa os mesmos 15 CSVs e 15 XLSX correspondentes.
- Testes abrem as saídas XLSX com leitor de workbook e confirmam células, filtros e contagem.
- A rota HTTP devolve workbook XLSX válido com MIME e nome corretos.
- `verificar_data_room.py` continua aprovando os CSVs originais.
