# Área do facilitador — material sintético

Esta pasta contém a verdade-base do exercício, os dados sintéticos e os scripts para regenerá-los. O repositório do projeto é público, então todo o conteúdo versionado aqui pode ser lido por qualquer pessoa; não inclua dados reais, credenciais ou segredos operacionais. Na VPS, mantenha esta pasta fora dos mounts do AnythingLLM e monte-a somente em leitura no serviço de liberação.

## Conteúdo

- `guia_facilitador.md`: verdade-base, limites da evidência, fichas de stakeholder, concessões, eventos e rubrica de avaliação.
- `protocolo_e_log.md`: prompt para continuidade, regras de representação e log estruturado.
- `dicionario_de_dados.md`: campos, chaves, unidades e avisos de interpretação.
- `gerar_data_room.py`: gerador reproduzível, seed fixa; requer a dependência `openpyxl` de `requirements.txt`.
- `verificar_data_room.py`: verificações automáticas de consistência.
- `data_room_seed/`: os 15 CSVs originais e seus 15 workbooks XLSX correspondentes, mais o manifesto de execução. O gerador reproduz os dois formatos; mantenha os CSVs como fontes do serviço de liberação.

Os consultores recebem liberações pelo serviço autenticado no AnythingLLM. O serviço filtra uma cópia da fonte CSV e entrega o resultado como XLSX válido. Não copie arquivos diretamente para a pasta pública: registre a liberação, o escopo e os filtros no log.
