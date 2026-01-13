# Análise: Capacidade Projetada (Bottom-Up)

## Descrição

Projeta a evolução da capacidade instalada de geração elétrica nos Estados Unidos usando uma abordagem **bottom-up**, baseada em projetos reais de geradores planejados reportados ao EIA.

## Fonte de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Dataset**: EIA-860M (Monthly Update to the Annual Electric Generator Report)
- **Arquivo**: `november_generator2025.xlsx` (atualizado mensalmente)
- **Frequência**: Mensal
- **URL**: https://www.eia.gov/electricity/data/eia860m/

### Sheets Utilizadas

| Sheet | Descrição |
|-------|-----------|
| `Operating` | Geradores atualmente em operação |
| `Planned` | Geradores planejados com data prevista de entrada |
| `Retired` | Geradores já retirados |

## Metodologia

### Abordagem Bottom-Up

Esta análise usa uma abordagem **bottom-up**, que consiste em:

1. **Capacidade Atual**: Somar todos os geradores em operação (sheet Operating)
2. **Adições Planejadas**: Identificar geradores planejados e suas datas previstas (sheet Planned)
3. **Retiradas Planejadas**: Identificar geradores com retirada planejada (coluna `Planned Retirement Year` da sheet Operating)
4. **Projeção**: Aplicar a fórmula por ano:

```
Capacidade(ano) = Capacidade(ano-1) + Adições(ano) - Retiradas(ano)
```

### Vantagens

- Baseada em projetos **reais** já reportados ao regulador
- Mais precisa no **curto prazo** (2-3 anos)
- Inclui detalhes específicos de cada projeto

### Limitações

- Não captura projetos em estágios iniciais (não reportados)
- Datas previstas de entrada podem mudar
- Retiradas planejadas podem ser adiadas ou antecipadas
- Não considera cancelamentos futuros
- Menos precisa no longo prazo

### Agrupamento de Tecnologias

As tecnologias detalhadas são agrupadas em categorias agregadas:

| Grupo | Tecnologias Incluídas |
|-------|----------------------|
| Solar | Solar Photovoltaic, Solar Thermal |
| Wind | Onshore Wind, Offshore Wind |
| Battery | Batteries, Energy Storage |
| Natural Gas | Combined Cycle, Combustion Turbine, Steam Turbine |
| Coal | Conventional Steam Coal |
| Nuclear | Nuclear |
| Hydro | Conventional Hydroelectric, Pumped Storage |
| Other | Todas as demais |

## Uso

```bash
# Via módulo Python
python -m analises.cap_projetada.analise

# Via código
from analises.cap_projetada import CapacidadeProjetadaAnalise

analise = CapacidadeProjetadaAnalise()
resultados = analise.run()
```

## Outputs

### Dados
- `output/cap_projetada/data/projecao_capacidade.parquet` - Projeção por ano e tecnologia
- `output/cap_projetada/data/projecao_capacidade.xlsx` - Projeção (Excel)
- `output/cap_projetada/data/adicoes_planejadas.xlsx` - Adições por ano e tecnologia
- `output/cap_projetada/data/retiradas_planejadas.xlsx` - Retiradas por ano e tecnologia

### Gráficos
- `projecao_capacidade.png` - Área empilhada com projeção de capacidade
- `adicoes_por_ano.png` - Barras com adições planejadas por ano e tecnologia
- `retiradas_por_ano.png` - Barras com retiradas planejadas por ano e tecnologia

### Logs
- `output/cap_projetada/logs/[timestamp]_execucao.log` - Log detalhado
- `output/cap_projetada/logs/[timestamp]_premissas.json` - Snapshot das premissas

## Comparação com Abordagem Top-Down (AEO)

| Aspecto | Bottom-Up (EIA-860M) | Top-Down (AEO) |
|---------|---------------------|----------------|
| Base | Projetos reais | Modelos econômicos |
| Horizonte ideal | 2-5 anos | 10-30 anos |
| Atualização | Mensal | Anual |
| Detalhe | Por projeto | Agregado |
| Precisão curto prazo | Alta | Média |
| Precisão longo prazo | Baixa | Média |

## Configuração

Veja `config.yaml` para todas as opções configuráveis.

## Notas

- Dados do EIA-860M são atualizados mensalmente
- Projetos podem ser cancelados ou adiados
- Considere usar junto com análise histórica para contexto completo

