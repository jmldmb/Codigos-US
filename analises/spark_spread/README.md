# Análise: Spark Spread

## Descrição

Análise de spark spread (margem bruta teórica de usinas termoelétricas a gás natural) calculada usando preços de eletricidade wholesale e preços de gás natural.

## Fórmula

**Spark Spread = Preço Eletricidade ($/MWh) - (Preço Gás Natural ($/MMBtu) / (Eficiência × 0.293))**

Onde:
- **Preço Eletricidade**: Preços wholesale por hub/RTO (de `precos_wholesale`)
- **Preço Gás Natural**: Preços spot do Henry Hub (benchmark nacional)
- **Eficiência**: Eficiência térmica da usina (50% para ciclo combinado, 35% para turbina de combustão)
- **0.293**: Conversão MMBtu para MWh (assumindo eficiência 100%)

## Fontes de Dados

### 1. Preços de Eletricidade
- **Fonte**: Análise `precos_wholesale`
- **Arquivo**: `output/precos_wholesale/data/precos_diarios.parquet`
- **Granularidade**: Diária por hub/RTO
- **Período**: 2024-2026

### 2. Preços de Gás Natural
- **Fonte**: EIA - Henry Hub Natural Gas Spot Prices
- **URL**: https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm
- **Granularidade**: Diária
- **Período**: Desde 1997
- **Unidade**: $/MMBtu

## Eficiências Configuradas

| Tipo de Usina | Eficiência | Descrição |
|---------------|------------|-----------|
| Combined Cycle (CC) | 50% | Ciclo combinado (mais eficiente) |
| Combustion Turbine (CT) | 35% | Turbina de combustão (menos eficiente) |
| Média | 45% | Média ponderada |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `spark_spread_diario.parquet` | Spark spread diário por hub/RTO e eficiência |
| `spark_spread_mensal.parquet` | Agregado mensal |
| `estatisticas_spark_spread.xlsx` | Estatísticas por RTO e eficiência |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `evolucao_spark_spread.png` | Série temporal por RTO (eficiência média) |
| `comparativo_eficiencias.png` | CC vs CT |
| `heatmap_spark_spread.png` | Matriz RTO × Período |
| `boxplot_spark_spread.png` | Distribuição por RTO |

## Uso

```bash
# Pré-requisito: Executar análise de preços wholesale primeiro
python -m analises.precos_wholesale.analise

# Executar análise de spark spread
python -m analises.spark_spread.analise

# Via código
from analises.spark_spread import SparkSpreadAnalise

analise = SparkSpreadAnalise()
resultados = analise.run()
```

## Interpretação

- **Spark Spread > 0**: Margem positiva (usina teoricamente rentável)
- **Spark Spread < 0**: Margem negativa (usina teoricamente não rentável)
- **Spark Spread = 0**: Break-even teórico

**Nota importante**: Spark spread é uma métrica **teórica** que não considera:
- Custos operacionais e de manutenção (O&M)
- Custos de startup/shutdown
- Custos de combustível adicionais
- Impostos e encargos
- Custos de transmissão

## Dependências

- `precos_wholesale` - Deve ser executado primeiro para gerar dados de preços de eletricidade

## Notas

- Henry Hub é usado como benchmark nacional para todos os hubs (simplificação)
- Futuramente pode-se mapear para hubs regionais específicos (Algonquin, SoCal, etc.)
- Eficiência varia por tecnologia e condições operacionais
- Período de análise alinhado com `precos_wholesale` (2024-2026)


## Descrição

Análise de spark spread (margem bruta teórica de usinas termoelétricas a gás natural) calculada usando preços de eletricidade wholesale e preços de gás natural.

## Fórmula

**Spark Spread = Preço Eletricidade ($/MWh) - (Preço Gás Natural ($/MMBtu) / (Eficiência × 0.293))**

Onde:
- **Preço Eletricidade**: Preços wholesale por hub/RTO (de `precos_wholesale`)
- **Preço Gás Natural**: Preços spot do Henry Hub (benchmark nacional)
- **Eficiência**: Eficiência térmica da usina (50% para ciclo combinado, 35% para turbina de combustão)
- **0.293**: Conversão MMBtu para MWh (assumindo eficiência 100%)

## Fontes de Dados

### 1. Preços de Eletricidade
- **Fonte**: Análise `precos_wholesale`
- **Arquivo**: `output/precos_wholesale/data/precos_diarios.parquet`
- **Granularidade**: Diária por hub/RTO
- **Período**: 2024-2026

### 2. Preços de Gás Natural
- **Fonte**: EIA - Henry Hub Natural Gas Spot Prices
- **URL**: https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm
- **Granularidade**: Diária
- **Período**: Desde 1997
- **Unidade**: $/MMBtu

## Eficiências Configuradas

| Tipo de Usina | Eficiência | Descrição |
|---------------|------------|-----------|
| Combined Cycle (CC) | 50% | Ciclo combinado (mais eficiente) |
| Combustion Turbine (CT) | 35% | Turbina de combustão (menos eficiente) |
| Média | 45% | Média ponderada |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `spark_spread_diario.parquet` | Spark spread diário por hub/RTO e eficiência |
| `spark_spread_mensal.parquet` | Agregado mensal |
| `estatisticas_spark_spread.xlsx` | Estatísticas por RTO e eficiência |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `evolucao_spark_spread.png` | Série temporal por RTO (eficiência média) |
| `comparativo_eficiencias.png` | CC vs CT |
| `heatmap_spark_spread.png` | Matriz RTO × Período |
| `boxplot_spark_spread.png` | Distribuição por RTO |

## Uso

```bash
# Pré-requisito: Executar análise de preços wholesale primeiro
python -m analises.precos_wholesale.analise

# Executar análise de spark spread
python -m analises.spark_spread.analise

# Via código
from analises.spark_spread import SparkSpreadAnalise

analise = SparkSpreadAnalise()
resultados = analise.run()
```

## Interpretação

- **Spark Spread > 0**: Margem positiva (usina teoricamente rentável)
- **Spark Spread < 0**: Margem negativa (usina teoricamente não rentável)
- **Spark Spread = 0**: Break-even teórico

**Nota importante**: Spark spread é uma métrica **teórica** que não considera:
- Custos operacionais e de manutenção (O&M)
- Custos de startup/shutdown
- Custos de combustível adicionais
- Impostos e encargos
- Custos de transmissão

## Dependências

- `precos_wholesale` - Deve ser executado primeiro para gerar dados de preços de eletricidade

## Notas

- Henry Hub é usado como benchmark nacional para todos os hubs (simplificação)
- Futuramente pode-se mapear para hubs regionais específicos (Algonquin, SoCal, etc.)
- Eficiência varia por tecnologia e condições operacionais
- Período de análise alinhado com `precos_wholesale` (2024-2026)

