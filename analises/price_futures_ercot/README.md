# Análise: Preços de Futuros ERCOT

## Descrição

Análise de preços de contratos futuros de eletricidade ERCOT (Electric Reliability Council of Texas) usando dados da Bloomberg API. A análise busca preços spot e futuros para o período de Janeiro 2025 a Dezembro 2027.

## Fonte de Dados

- **Provedor**: Bloomberg API (via wrapper interno)
- **Endpoint**: `http://10.10.60.147/api/`
- **Método**: `bdh` (Bloomberg Historical Data)
- **Frequência**: Diária
- **Campo**: `PX_LAST` (Last Price)

### Tickers

- **Spot Price**: `ERDAHBNT Index` (ERCOT North Hub Spot Price)
- **Futuros**: `FN3AM [MONTH][YEAR] Index`
  - Exemplo: `FN3AM G26 Index` = Contrato futuro de Fevereiro 2026
  - Exemplo: `FN3AM H26 Index` = Contrato futuro de Março 2026

### Códigos de Meses (Bloomberg)

| Mês | Código | Exemplo |
|-----|--------|---------|
| Janeiro | F | FN3AM F25 Index |
| Fevereiro | G | FN3AM G25 Index |
| Março | H | FN3AM H25 Index |
| Abril | J | FN3AM J25 Index |
| Maio | K | FN3AM K25 Index |
| Junho | M | FN3AM M25 Index |
| Julho | N | FN3AM N25 Index |
| Agosto | Q | FN3AM Q25 Index |
| Setembro | U | FN3AM U25 Index |
| Outubro | V | FN3AM V25 Index |
| Novembro | X | FN3AM X25 Index |
| Dezembro | Z | FN3AM Z25 Index |

## Metodologia

### Coleta de Dados

1. **Preço Spot**: Busca dados históricos do ticker `ERDAHBNT Index` para o período especificado
2. **Contratos Futuros**: Gera automaticamente todos os contratos futuros de Jan 2025 a Dec 2027 seguindo o padrão Bloomberg
3. **Download em Lotes**: Os contratos futuros são baixados em lotes de 10 para evitar timeouts

### Processamento

1. **Normalização de Dados**: Converte formato wide (colunas por contrato) para formato long (uma linha por data/contrato)
2. **Extração de Metadados**: Extrai mês e ano do contrato a partir do ticker Bloomberg
3. **Combinação**: Combina dados de spot e futuros em um único DataFrame

### Análise

- Preços spot históricos
- Preços de todos os contratos futuros disponíveis
- Curva de preços futuros (última data disponível)

## Uso

```bash
# Via módulo Python
python -m analises.price_futures_ercot.analise

# Via código
from analises.price_futures_ercot import PriceFuturesERCOTAnalise

analise = PriceFuturesERCOTAnalise()
resultados = analise.run()
```

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `dados_spot.parquet` | Preços spot históricos |
| `dados_futuros_brutos.parquet` | Dados brutos de futuros do Bloomberg |
| `dados_futuros_processados.parquet` | Dados de futuros processados e normalizados |
| `dados_combinados.parquet` | Dados combinados (spot + futuros) |
| `dados_combinados.xlsx` | Dados combinados em formato Excel |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `precos_spot_futuros.png` | Evolução temporal de preços spot e principais contratos futuros |
| `curva_precos_futuros.png` | Curva de preços futuros na última data disponível |

### Logs

| Arquivo | Descrição |
|---------|-----------|
| `[timestamp]_execucao.log` | Log detalhado da execução |
| `[timestamp]_premissas.json` | Snapshot das premissas usadas |

## Configuração

Veja `config.yaml` para todas as opções configuráveis:

- **fontes**: Configuração da API Bloomberg
- **filtros**: Período e contratos a buscar
- **parametros**: URL da API, códigos de meses, campos Bloomberg
- **outputs**: Formatos de dados e gráficos

### Parâmetros Principais

- `data_inicio`: Data inicial no formato YYYYMMDD (padrão: "20250101")
- `data_fim`: Data final no formato YYYYMMDD (padrão: "20271231")
- `bloomberg_api_url`: URL da API wrapper Bloomberg
- `base_ticker`: Base do ticker de futuros (padrão: "FN3AM")
- `spot_ticker`: Ticker do preço spot (padrão: "ERDAHBNT Index")

## Premissas e Limitações

### Premissas

- A API Bloomberg wrapper está disponível e acessível
- Os tickers seguem o padrão Bloomberg para futuros ERCOT
- Os dados estão disponíveis para o período especificado
- O campo `PX_LAST` contém o preço de fechamento diário

### Limitações

- Depende da disponibilidade da API Bloomberg wrapper
- Alguns contratos futuros podem não ter dados disponíveis
- Timeout pode ocorrer com muitos contratos simultâneos (mitigado por download em lotes)
- Formato de resposta da API pode variar e requer tratamento

## Estrutura de Dados

### Dados Combinados

O arquivo `dados_combinados.parquet` contém:

- `date`: Data da observação
- `contract`: Ticker do contrato (ex: "ERDAHBNT Index" ou "FN3AM G26 Index")
- `spot_price`: Preço spot (apenas para contrato "Spot")
- `price`: Preço do contrato futuro (apenas para futuros)
- `contract_month_code`: Código do mês (F, G, H, J, K, M, N, Q, U, V, X, Z)
- `contract_month`: Número do mês (1-12)
- `contract_year`: Ano do contrato (2025, 2026, 2027)

## Changelog

### v1.0.0 (2026-01-23)

- Versão inicial
- Implementação de busca de preços spot e futuros
- Geração automática de contratos futuros (Jan 2025 - Dec 2027)
- Visualizações de preços spot, futuros e curva de preços

---

## Notas Técnicas

### Geração de Contratos Futuros

A análise gera automaticamente todos os contratos futuros seguindo o padrão:
- Base: `FN3AM`
- Formato: `FN3AM [MONTH_CODE][YEAR] Index`
- Período: Janeiro 2025 a Dezembro 2027
- Total: 36 contratos (12 meses × 3 anos)

### Tratamento de Erros

- Contratos sem dados são registrados como warning mas não interrompem a execução
- Timeouts são tratados por lotes menores
- Dados vazios são tratados graciosamente
