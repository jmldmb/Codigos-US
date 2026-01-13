# Análise: Capacidade Instalada Histórica

## Descrição

Computa a série temporal da capacidade instalada de geração elétrica nos Estados Unidos por fonte de energia, de 1990 a 2024.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/state-electricity-profiles/capability`
- **Frequência**: Anual
- **Documentação**: https://www.eia.gov/opendata/documentation.php

## Metodologia

### Filtros Aplicados

Para evitar dupla contagem, os seguintes filtros são aplicados:

1. **Geográfico**: `stateDescription = "United States"`
   - Usa o total nacional, não a soma dos estados

2. **Produtor**: `producerTypeDescription = "All sectors"`
   - Usa o total de todos os setores, não a soma de utilities + IPPs

3. **Fontes de Energia**: Apenas fontes principais
   - Exclui subtipos (ex: "Natural Gas - CC", "Solar - PV")
   - Os subtipos são detalhamentos, não devem ser somados ao total

### Fontes de Energia Incluídas

- Natural Gas
- Coal
- Nuclear
- Wind
- Solar
- Hydroelectric
- Petroleum
- Battery
- Pumped Storage
- Geothermal
- Wood
- Other Biomass
- Other Gas
- Other

## Uso

```bash
# Via módulo Python
python -m analises.cap_instalada.analise

# Via código
from analises.cap_instalada import CapacidadeInstaladaAnalise

analise = CapacidadeInstaladaAnalise()
resultados = analise.run()
```

## Outputs

### Dados
- `output/cap_instalada/data/capacity_raw.parquet` - Dados brutos da API
- `output/cap_instalada/data/capacity_by_source_year.parquet` - Dados processados
- `output/cap_instalada/data/capacity_by_source_year.xlsx` - Dados processados (Excel)
- `output/cap_instalada/data/resumo_capacidade.xlsx` - Tabela resumo

### Gráficos
- `capacidade_area_empilhada.png` - Área empilhada por fonte
- `capacidade_evolucao_fontes.png` - Linhas para top 8 fontes
- `capacidade_percentual.png` - Participação percentual
- `capacidade_comparacao.png` - Barras comparativas 1990 vs 2024

### Logs
- `output/cap_instalada/logs/[timestamp]_execucao.log` - Log detalhado
- `output/cap_instalada/logs/[timestamp]_premissas.json` - Snapshot das premissas

## Configuração

Veja `config.yaml` para todas as opções configuráveis.

## Notas

- Capacidade em "nameplate capacity" (capacidade de placa)
- Dados históricos podem ser revisados pela EIA anualmente
- API key pode ser configurada via variável de ambiente `EIA_API_KEY`


## Descrição

Computa a série temporal da capacidade instalada de geração elétrica nos Estados Unidos por fonte de energia, de 1990 a 2024.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/state-electricity-profiles/capability`
- **Frequência**: Anual
- **Documentação**: https://www.eia.gov/opendata/documentation.php

## Metodologia

### Filtros Aplicados

Para evitar dupla contagem, os seguintes filtros são aplicados:

1. **Geográfico**: `stateDescription = "United States"`
   - Usa o total nacional, não a soma dos estados

2. **Produtor**: `producerTypeDescription = "All sectors"`
   - Usa o total de todos os setores, não a soma de utilities + IPPs

3. **Fontes de Energia**: Apenas fontes principais
   - Exclui subtipos (ex: "Natural Gas - CC", "Solar - PV")
   - Os subtipos são detalhamentos, não devem ser somados ao total

### Fontes de Energia Incluídas

- Natural Gas
- Coal
- Nuclear
- Wind
- Solar
- Hydroelectric
- Petroleum
- Battery
- Pumped Storage
- Geothermal
- Wood
- Other Biomass
- Other Gas
- Other

## Uso

```bash
# Via módulo Python
python -m analises.cap_instalada.analise

# Via código
from analises.cap_instalada import CapacidadeInstaladaAnalise

analise = CapacidadeInstaladaAnalise()
resultados = analise.run()
```

## Outputs

### Dados
- `output/cap_instalada/data/capacity_raw.parquet` - Dados brutos da API
- `output/cap_instalada/data/capacity_by_source_year.parquet` - Dados processados
- `output/cap_instalada/data/capacity_by_source_year.xlsx` - Dados processados (Excel)
- `output/cap_instalada/data/resumo_capacidade.xlsx` - Tabela resumo

### Gráficos
- `capacidade_area_empilhada.png` - Área empilhada por fonte
- `capacidade_evolucao_fontes.png` - Linhas para top 8 fontes
- `capacidade_percentual.png` - Participação percentual
- `capacidade_comparacao.png` - Barras comparativas 1990 vs 2024

### Logs
- `output/cap_instalada/logs/[timestamp]_execucao.log` - Log detalhado
- `output/cap_instalada/logs/[timestamp]_premissas.json` - Snapshot das premissas

## Configuração

Veja `config.yaml` para todas as opções configuráveis.

## Notas

- Capacidade em "nameplate capacity" (capacidade de placa)
- Dados históricos podem ser revisados pela EIA anualmente
- API key pode ser configurada via variável de ambiente `EIA_API_KEY`

