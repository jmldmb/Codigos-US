# Análise: Geração de Energia por Usina

## Descrição

Série temporal de geração de energia **por usina** nos EUA, usando dados da API EIA (facility-fuel).

Permite análises de geração por usina individual, estado, RTO ou tipo de combustível.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/facility-fuel`
- **Fonte original**: Form EIA-923
- **Frequência**: Mensal ou Anual
- **Período disponível**: 2001 a 2024
- **Período MVP**: 2020-2024 (5 anos para validação)

## Granularidade

| Aspecto | Detalhe |
|---------|---------|
| **Geográfico** | Por usina (Plant Code) |
| **Temporal** | Mensal ou Anual |
| **Por combustível** | Código de combustível (NG, SUN, WND, etc.) |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `geracao_por_usina.parquet` | Geração por usina/ano |
| `geracao_por_fonte.xlsx` | Geração por fonte/ano (TWh) |
| `geracao_por_estado.xlsx` | Geração por estado/ano |
| `geracao_raw.parquet` | Dados brutos completos |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `geracao_por_fonte.png` | Área empilhada por fonte |
| `evolucao_fonte.png` | Linhas por fonte |
| `geracao_total.png` | Total nacional por ano |
| `mix_percentual.png` | Mix percentual por fonte |

## Uso

```bash
# Via módulo Python
python -m analises.geracao.analise

# Via código
from analises.geracao import GeracaoAnalise

analise = GeracaoAnalise()
resultados = analise.run()
```

## Códigos de Combustível

| Código | Descrição |
|--------|-----------|
| NG | Natural Gas |
| SUN | Solar |
| WND | Wind |
| COL/BIT/SUB | Coal |
| NUC | Nuclear |
| WAT | Hydro |
| DFO/RFO | Petroleum |

## Notas

- Período MVP (2020-2024) para validação antes de processar histórico completo
- Dados por usina podem ser agregados por estado ou RTO
- Pode ser combinado com `cap_historica` para calcular fator de capacidade
- Unidade: MWh (convertido para TWh nos agregados)


## Descrição

Série temporal de geração de energia **por usina** nos EUA, usando dados da API EIA (facility-fuel).

Permite análises de geração por usina individual, estado, RTO ou tipo de combustível.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/facility-fuel`
- **Fonte original**: Form EIA-923
- **Frequência**: Mensal ou Anual
- **Período disponível**: 2001 a 2024
- **Período MVP**: 2020-2024 (5 anos para validação)

## Granularidade

| Aspecto | Detalhe |
|---------|---------|
| **Geográfico** | Por usina (Plant Code) |
| **Temporal** | Mensal ou Anual |
| **Por combustível** | Código de combustível (NG, SUN, WND, etc.) |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `geracao_por_usina.parquet` | Geração por usina/ano |
| `geracao_por_fonte.xlsx` | Geração por fonte/ano (TWh) |
| `geracao_por_estado.xlsx` | Geração por estado/ano |
| `geracao_raw.parquet` | Dados brutos completos |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `geracao_por_fonte.png` | Área empilhada por fonte |
| `evolucao_fonte.png` | Linhas por fonte |
| `geracao_total.png` | Total nacional por ano |
| `mix_percentual.png` | Mix percentual por fonte |

## Uso

```bash
# Via módulo Python
python -m analises.geracao.analise

# Via código
from analises.geracao import GeracaoAnalise

analise = GeracaoAnalise()
resultados = analise.run()
```

## Códigos de Combustível

| Código | Descrição |
|--------|-----------|
| NG | Natural Gas |
| SUN | Solar |
| WND | Wind |
| COL/BIT/SUB | Coal |
| NUC | Nuclear |
| WAT | Hydro |
| DFO/RFO | Petroleum |

## Notas

- Período MVP (2020-2024) para validação antes de processar histórico completo
- Dados por usina podem ser agregados por estado ou RTO
- Pode ser combinado com `cap_historica` para calcular fator de capacidade
- Unidade: MWh (convertido para TWh nos agregados)

