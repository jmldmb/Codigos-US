# Análise: Fator de Capacidade

## Descrição

Calcula o **fator de capacidade** combinando dados de capacidade histórica e geração por usina.

```
Fator de Capacidade = Geração (MWh) / (Capacidade (MW) × Horas no Período) × 100
```

## Fontes de Dados

Esta análise **depende** das outras duas análises:

| Análise | Dados | Arquivo |
|---------|-------|---------|
| `cap_historica` | Capacidade por usina | `capacidade_por_usina.parquet` |
| `geracao` | Geração por usina | `geracao_por_usina.parquet` |

**Execute primeiro:**
```bash
python -m analises.cap_historica.analise
python -m analises.geracao.analise
```

## Metodologia

1. **Carregar** dados de capacidade e geração
2. **Agregar** por usina e ano
3. **Fazer join** usando `plant_id` como chave
4. **Calcular** FC = Geração / (Capacidade × 8760 horas)
5. **Agregar** por tecnologia, estado, etc. (ponderado por capacidade)

## Valores Típicos

| Tecnologia | FC Típico |
|------------|-----------|
| Nuclear | 85-95% |
| Coal | 40-60% |
| Natural Gas CC | 40-50% |
| Hydro | 30-50% |
| Wind | 25-40% |
| Solar | 20-30% |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `fc_por_usina.parquet` | FC por usina/ano |
| `fc_por_tecnologia.xlsx` | FC médio por tecnologia/ano |
| `fc_por_estado.xlsx` | FC médio por estado/ano |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `fc_por_tecnologia.png` | Evolução do FC por tecnologia |
| `fc_comparacao_tecnologia.png` | Comparação de FC (último ano) |
| `fc_nacional.png` | FC médio nacional |

## Uso

```bash
# Via módulo Python
python -m analises.fator_capacidade.analise

# Via código
from analises.fator_capacidade import FatorCapacidadeAnalise

analise = FatorCapacidadeAnalise()
resultados = analise.run()
```

## Notas

- FC > 100% pode indicar problemas nos dados fonte
- Média ponderada por capacidade para agregações
- Join por `plant_id` entre capacidade e geração
- Período limitado à interseção das duas fontes


## Descrição

Calcula o **fator de capacidade** combinando dados de capacidade histórica e geração por usina.

```
Fator de Capacidade = Geração (MWh) / (Capacidade (MW) × Horas no Período) × 100
```

## Fontes de Dados

Esta análise **depende** das outras duas análises:

| Análise | Dados | Arquivo |
|---------|-------|---------|
| `cap_historica` | Capacidade por usina | `capacidade_por_usina.parquet` |
| `geracao` | Geração por usina | `geracao_por_usina.parquet` |

**Execute primeiro:**
```bash
python -m analises.cap_historica.analise
python -m analises.geracao.analise
```

## Metodologia

1. **Carregar** dados de capacidade e geração
2. **Agregar** por usina e ano
3. **Fazer join** usando `plant_id` como chave
4. **Calcular** FC = Geração / (Capacidade × 8760 horas)
5. **Agregar** por tecnologia, estado, etc. (ponderado por capacidade)

## Valores Típicos

| Tecnologia | FC Típico |
|------------|-----------|
| Nuclear | 85-95% |
| Coal | 40-60% |
| Natural Gas CC | 40-50% |
| Hydro | 30-50% |
| Wind | 25-40% |
| Solar | 20-30% |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `fc_por_usina.parquet` | FC por usina/ano |
| `fc_por_tecnologia.xlsx` | FC médio por tecnologia/ano |
| `fc_por_estado.xlsx` | FC médio por estado/ano |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `fc_por_tecnologia.png` | Evolução do FC por tecnologia |
| `fc_comparacao_tecnologia.png` | Comparação de FC (último ano) |
| `fc_nacional.png` | FC médio nacional |

## Uso

```bash
# Via módulo Python
python -m analises.fator_capacidade.analise

# Via código
from analises.fator_capacidade import FatorCapacidadeAnalise

analise = FatorCapacidadeAnalise()
resultados = analise.run()
```

## Notas

- FC > 100% pode indicar problemas nos dados fonte
- Média ponderada por capacidade para agregações
- Join por `plant_id` entre capacidade e geração
- Período limitado à interseção das duas fontes

