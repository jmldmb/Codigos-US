# Análise: Preços Wholesale (Hub/RTO)

## Descrição

Análise de preços wholesale de eletricidade por hub/RTO nos EUA, usando dados do ICE (Intercontinental Exchange) disponibilizados pela EIA.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Dados originais**: ICE (Intercontinental Exchange)
- **URL**: https://www.eia.gov/electricity/wholesale/
- **Frequência**: Diária
- **Período disponível**: 2001-presente
- **Período MVP**: 2024 (1 ano)

## Hubs Disponíveis

| Hub | RTO/Região | Descrição |
|-----|------------|-----------|
| PJM WH Real Time Peak | PJM | Maior mercado, costa leste |
| Nepool MH DA LMP Peak | ISO-NE | New England |
| NP15 EZ Gen DA LMP Peak | CAISO-N | California Norte |
| SP15 EZ Gen DA LMP Peak | CAISO-S | California Sul |
| Indiana Hub RT Peak | MISO | Midwest |
| Mid C Peak | BPA | Pacific Northwest |
| Palo Verde Peak | Southwest | Arizona/Southwest |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `precos_diarios.parquet` | Preços diários por hub |
| `precos_mensais.parquet` | Agregação mensal por RTO |
| `estatisticas_rto.xlsx` | Estatísticas resumidas por RTO |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `evolucao_precos.png` | Série temporal por RTO |
| `boxplot_precos.png` | Distribuição de preços por RTO |
| `precos_mensais.png` | Preços médios mensais |
| `volatilidade.png` | Volatilidade (std rolling 30d) |

## Uso

```bash
# Via módulo Python
python -m analises.precos_wholesale.analise

# Via código
from analises.precos_wholesale import PrecosWholesaleAnalise

analise = PrecosWholesaleAnalise()
resultados = analise.run()
```

## Métricas Calculadas

- **Preço médio ponderado** (Wtd avg price): Principal métrica de preço
- **Volatilidade**: Desvio padrão rolling de 30 dias
- **Range**: Diferença entre preço máximo e mínimo
- **Volume**: Volume diário em MWh

## Notas

- Dados são de preços **peak** (horário de pico)
- Preços refletem mercado wholesale (atacado), não varejo
- Volatilidade varia significativamente entre regiões
- Pode ser correlacionado com geração renovável e demanda


## Descrição

Análise de preços wholesale de eletricidade por hub/RTO nos EUA, usando dados do ICE (Intercontinental Exchange) disponibilizados pela EIA.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Dados originais**: ICE (Intercontinental Exchange)
- **URL**: https://www.eia.gov/electricity/wholesale/
- **Frequência**: Diária
- **Período disponível**: 2001-presente
- **Período MVP**: 2024 (1 ano)

## Hubs Disponíveis

| Hub | RTO/Região | Descrição |
|-----|------------|-----------|
| PJM WH Real Time Peak | PJM | Maior mercado, costa leste |
| Nepool MH DA LMP Peak | ISO-NE | New England |
| NP15 EZ Gen DA LMP Peak | CAISO-N | California Norte |
| SP15 EZ Gen DA LMP Peak | CAISO-S | California Sul |
| Indiana Hub RT Peak | MISO | Midwest |
| Mid C Peak | BPA | Pacific Northwest |
| Palo Verde Peak | Southwest | Arizona/Southwest |

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `precos_diarios.parquet` | Preços diários por hub |
| `precos_mensais.parquet` | Agregação mensal por RTO |
| `estatisticas_rto.xlsx` | Estatísticas resumidas por RTO |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `evolucao_precos.png` | Série temporal por RTO |
| `boxplot_precos.png` | Distribuição de preços por RTO |
| `precos_mensais.png` | Preços médios mensais |
| `volatilidade.png` | Volatilidade (std rolling 30d) |

## Uso

```bash
# Via módulo Python
python -m analises.precos_wholesale.analise

# Via código
from analises.precos_wholesale import PrecosWholesaleAnalise

analise = PrecosWholesaleAnalise()
resultados = analise.run()
```

## Métricas Calculadas

- **Preço médio ponderado** (Wtd avg price): Principal métrica de preço
- **Volatilidade**: Desvio padrão rolling de 30 dias
- **Range**: Diferença entre preço máximo e mínimo
- **Volume**: Volume diário em MWh

## Notas

- Dados são de preços **peak** (horário de pico)
- Preços refletem mercado wholesale (atacado), não varejo
- Volatilidade varia significativamente entre regiões
- Pode ser correlacionado com geração renovável e demanda

