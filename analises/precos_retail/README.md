# Análise: Preços Retail (Varejo por Estado/Setor)

## Descrição

Análise de preços de varejo de eletricidade por estado e setor nos EUA, usando dados da EIA API.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/retail-sales/data`
- **Frequência**: Mensal
- **Período disponível**: 2001-presente
- **Período MVP**: 2024 (1 ano)

## Setores Analisados

| Código | Setor | Descrição |
|--------|-------|-----------|
| RES | Residencial | Consumidores residenciais |
| COM | Comercial | Estabelecimentos comerciais |
| IND | Industrial | Indústrias |
| ALL | Total | Todos os setores (média ponderada) |
| TRA | Transporte | Transporte (veículos elétricos, ferrovias) |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `precos_por_estado.parquet` | Preços mensais por estado e setor |
| `precos_por_setor.parquet` | Média mensal nacional por setor |
| `ranking_estados.xlsx` | Ranking de estados por preço médio |
| `estatisticas_setor.xlsx` | Estatísticas por setor |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `evolucao_por_setor.png` | Série temporal por setor (média nacional) |
| `comparativo_setores.png` | Barras comparativas por setor |
| `ranking_estados.png` | Top 15 estados mais caros |
| `estados_mais_baratos.png` | Top 15 estados mais baratos |

## Uso

```bash
# Via módulo Python
python -m analises.precos_retail.analise

# Via código
from analises.precos_retail import PrecosRetailAnalise

analise = PrecosRetailAnalise()
resultados = analise.run()
```

## Métricas

- **Preço em cents/kWh**: Unidade padrão dos EUA
- Para converter para R$/MWh: multiplicar por ~0.5-0.6 (depende do câmbio)
- Para converter para $/MWh: multiplicar por 10

## Observações

- Setor Residencial tipicamente tem preços mais altos que Industrial
- Estados do Havaí e Nova Inglaterra têm preços significativamente maiores
- Estados com muita hidrelétrica (Washington, Oregon) tendem a ter preços menores
- Texas (ERCOT) tem preços retail competitivos devido ao mercado desregulado

## Notas

- Preços são médias mensais ponderadas por volume de vendas
- Dados incluem todos os 50 estados + DC + territórios
- Alguns estados têm mercado regulado, outros desregulado (afeta preços)


## Descrição

Análise de preços de varejo de eletricidade por estado e setor nos EUA, usando dados da EIA API.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoint**: `electricity/retail-sales/data`
- **Frequência**: Mensal
- **Período disponível**: 2001-presente
- **Período MVP**: 2024 (1 ano)

## Setores Analisados

| Código | Setor | Descrição |
|--------|-------|-----------|
| RES | Residencial | Consumidores residenciais |
| COM | Comercial | Estabelecimentos comerciais |
| IND | Industrial | Indústrias |
| ALL | Total | Todos os setores (média ponderada) |
| TRA | Transporte | Transporte (veículos elétricos, ferrovias) |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `precos_por_estado.parquet` | Preços mensais por estado e setor |
| `precos_por_setor.parquet` | Média mensal nacional por setor |
| `ranking_estados.xlsx` | Ranking de estados por preço médio |
| `estatisticas_setor.xlsx` | Estatísticas por setor |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `evolucao_por_setor.png` | Série temporal por setor (média nacional) |
| `comparativo_setores.png` | Barras comparativas por setor |
| `ranking_estados.png` | Top 15 estados mais caros |
| `estados_mais_baratos.png` | Top 15 estados mais baratos |

## Uso

```bash
# Via módulo Python
python -m analises.precos_retail.analise

# Via código
from analises.precos_retail import PrecosRetailAnalise

analise = PrecosRetailAnalise()
resultados = analise.run()
```

## Métricas

- **Preço em cents/kWh**: Unidade padrão dos EUA
- Para converter para R$/MWh: multiplicar por ~0.5-0.6 (depende do câmbio)
- Para converter para $/MWh: multiplicar por 10

## Observações

- Setor Residencial tipicamente tem preços mais altos que Industrial
- Estados do Havaí e Nova Inglaterra têm preços significativamente maiores
- Estados com muita hidrelétrica (Washington, Oregon) tendem a ter preços menores
- Texas (ERCOT) tem preços retail competitivos devido ao mercado desregulado

## Notas

- Preços são médias mensais ponderadas por volume de vendas
- Dados incluem todos os 50 estados + DC + territórios
- Alguns estados têm mercado regulado, outros desregulado (afeta preços)

