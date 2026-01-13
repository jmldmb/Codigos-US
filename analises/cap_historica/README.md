# Análise: Capacidade Histórica por Usina

## Descrição

Série temporal de capacidade instalada **por usina** nos EUA, usando dados da API EIA (operating-generator-capacity).

Diferente da análise `cap_instalada` (que usa dados agregados), esta análise trabalha com **dados por gerador individual**, permitindo análises mais granulares.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/operating-generator-capacity`
- **Fonte original**: Forms EIA-860, EIA-860M
- **Frequência**: Mensal
- **Período disponível**: 2008 a 2025
- **Período MVP**: 2020-2024 (5 anos para validação)

## Granularidade

| Aspecto | Detalhe |
|---------|---------|
| **Geográfico** | Por usina (Plant ID) e gerador (Generator ID) |
| **Temporal** | Mensal (agregado para anual nos outputs) |
| **Tecnológico** | Por tecnologia específica + grupos agregados |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `capacidade_por_usina.parquet` | Capacidade por usina/ano |
| `capacidade_por_tecnologia.xlsx` | Capacidade por grupo tecnológico/ano |
| `capacidade_por_estado.xlsx` | Capacidade por estado/ano |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `capacidade_por_tecnologia.png` | Área empilhada por tecnologia |
| `evolucao_tecnologia.png` | Linhas por tecnologia |
| `capacidade_total.png` | Total nacional por ano |

## Uso

```bash
# Via módulo Python
python -m analises.cap_historica.analise

# Via código
from analises.cap_historica import CapacidadeHistoricaAnalise

analise = CapacidadeHistoricaAnalise()
resultados = analise.run()
```

## Comparação com Outras Análises

| Análise | Fonte | Granularidade | Uso |
|---------|-------|---------------|-----|
| `cap_instalada` | EIA API (state-profiles) | Agregado por estado/fonte | Tendências nacionais |
| `cap_projetada` | EIA-860M (arquivo) | Por usina (snapshot) | Projeções futuras |
| **`cap_historica`** | EIA API (operating-generator) | **Por usina (histórico)** | **Análises por usina** |

## Notas

- Período MVP (2020-2024) para validação antes de processar histórico completo
- Dados por gerador individual podem ser agregados conforme necessidade
- Pode ser combinado com `geracao` para calcular fator de capacidade


## Descrição

Série temporal de capacidade instalada **por usina** nos EUA, usando dados da API EIA (operating-generator-capacity).

Diferente da análise `cap_instalada` (que usa dados agregados), esta análise trabalha com **dados por gerador individual**, permitindo análises mais granulares.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/operating-generator-capacity`
- **Fonte original**: Forms EIA-860, EIA-860M
- **Frequência**: Mensal
- **Período disponível**: 2008 a 2025
- **Período MVP**: 2020-2024 (5 anos para validação)

## Granularidade

| Aspecto | Detalhe |
|---------|---------|
| **Geográfico** | Por usina (Plant ID) e gerador (Generator ID) |
| **Temporal** | Mensal (agregado para anual nos outputs) |
| **Tecnológico** | Por tecnologia específica + grupos agregados |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `capacidade_por_usina.parquet` | Capacidade por usina/ano |
| `capacidade_por_tecnologia.xlsx` | Capacidade por grupo tecnológico/ano |
| `capacidade_por_estado.xlsx` | Capacidade por estado/ano |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `capacidade_por_tecnologia.png` | Área empilhada por tecnologia |
| `evolucao_tecnologia.png` | Linhas por tecnologia |
| `capacidade_total.png` | Total nacional por ano |

## Uso

```bash
# Via módulo Python
python -m analises.cap_historica.analise

# Via código
from analises.cap_historica import CapacidadeHistoricaAnalise

analise = CapacidadeHistoricaAnalise()
resultados = analise.run()
```

## Comparação com Outras Análises

| Análise | Fonte | Granularidade | Uso |
|---------|-------|---------------|-----|
| `cap_instalada` | EIA API (state-profiles) | Agregado por estado/fonte | Tendências nacionais |
| `cap_projetada` | EIA-860M (arquivo) | Por usina (snapshot) | Projeções futuras |
| **`cap_historica`** | EIA API (operating-generator) | **Por usina (histórico)** | **Análises por usina** |

## Notas

- Período MVP (2020-2024) para validação antes de processar histórico completo
- Dados por gerador individual podem ser agregados conforme necessidade
- Pode ser combinado com `geracao` para calcular fator de capacidade

