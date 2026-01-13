# Análise: Carga/Demanda - ERCOT

## Descrição

Análise de carga/demanda horária do **ERCOT** (Electric Reliability Council of Texas) incluindo:
- Carga/Demanda horária
- Geração por fonte/combustível
- Balanço de oferta e demanda (carga líquida)
- Intercâmbio (importação/exportação)

## Sobre o ERCOT

O ERCOT é o operador da maior parte da rede elétrica do Texas:
- **Cobertura**: ~90% do Texas
- **Capacidade instalada**: ~110 GW
- **Demanda de pico**: ~85 GW (verão)
- **Características**:
  - **Alta penetração de eólica**: ~40 GW instalados
  - **Crescimento acelerado de solar**: ~15 GW instalados
  - **Relativamente isolado**: pouco intercâmbio com outros sistemas
  - **Mercado desregulado**

## Fontes de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoints**:
  - `electricity/rto/region-data/data` - Carga, geração líquida, intercâmbio
  - `electricity/rto/fuel-type-data/data` - Geração por fonte/combustível
- **Frequência**: Horária
- **Código RTO**: `ERCO`

## Carga Líquida

### Fórmula
```
Carga Líquida = Demanda - (Geração Solar + Geração Eólica)
```

A carga líquida representa a carga que precisa ser atendida por fontes **controláveis**.

**Nota**: No ERCOT, a carga líquida é especialmente relevante devido à alta penetração de fontes renováveis variáveis.

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `carga_demanda_consolidado.parquet` | Dados horários consolidados |
| `geracao_por_fonte.parquet` | Geração detalhada por fonte |
| `carga_demanda_diario.parquet` | Agregado diário |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `carga_geracao.png` | Carga, geração e carga líquida |
| `geracao_por_fonte.png` | Geração por fonte (stacked area) |
| `intercambio.png` | Intercâmbio (importação/exportação) |

## Uso

```bash
# Via módulo Python
python -m analises.carga_demanda_ercot.analise

# Via código
from analises.carga_demanda_ercot import CargaDemandaERCOTAnalise

analise = CargaDemandaERCOTAnalise()
resultados = analise.run()
```

## Configuração

Edite `config.yaml` para alterar o período:

```yaml
filtros:
  periodo:
    inicio: "2024-01-01"
    fim: "2024-01-31"
```

## Notas

- ERCOT tem alta variabilidade de geração eólica/solar
- A carga líquida pode variar significativamente ao longo do dia
- Intercâmbio limitado com sistemas vizinhos (SPP, México)


## Descrição

Análise de carga/demanda horária do **ERCOT** (Electric Reliability Council of Texas) incluindo:
- Carga/Demanda horária
- Geração por fonte/combustível
- Balanço de oferta e demanda (carga líquida)
- Intercâmbio (importação/exportação)

## Sobre o ERCOT

O ERCOT é o operador da maior parte da rede elétrica do Texas:
- **Cobertura**: ~90% do Texas
- **Capacidade instalada**: ~110 GW
- **Demanda de pico**: ~85 GW (verão)
- **Características**:
  - **Alta penetração de eólica**: ~40 GW instalados
  - **Crescimento acelerado de solar**: ~15 GW instalados
  - **Relativamente isolado**: pouco intercâmbio com outros sistemas
  - **Mercado desregulado**

## Fontes de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoints**:
  - `electricity/rto/region-data/data` - Carga, geração líquida, intercâmbio
  - `electricity/rto/fuel-type-data/data` - Geração por fonte/combustível
- **Frequência**: Horária
- **Código RTO**: `ERCO`

## Carga Líquida

### Fórmula
```
Carga Líquida = Demanda - (Geração Solar + Geração Eólica)
```

A carga líquida representa a carga que precisa ser atendida por fontes **controláveis**.

**Nota**: No ERCOT, a carga líquida é especialmente relevante devido à alta penetração de fontes renováveis variáveis.

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `carga_demanda_consolidado.parquet` | Dados horários consolidados |
| `geracao_por_fonte.parquet` | Geração detalhada por fonte |
| `carga_demanda_diario.parquet` | Agregado diário |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `carga_geracao.png` | Carga, geração e carga líquida |
| `geracao_por_fonte.png` | Geração por fonte (stacked area) |
| `intercambio.png` | Intercâmbio (importação/exportação) |

## Uso

```bash
# Via módulo Python
python -m analises.carga_demanda_ercot.analise

# Via código
from analises.carga_demanda_ercot import CargaDemandaERCOTAnalise

analise = CargaDemandaERCOTAnalise()
resultados = analise.run()
```

## Configuração

Edite `config.yaml` para alterar o período:

```yaml
filtros:
  periodo:
    inicio: "2024-01-01"
    fim: "2024-01-31"
```

## Notas

- ERCOT tem alta variabilidade de geração eólica/solar
- A carga líquida pode variar significativamente ao longo do dia
- Intercâmbio limitado com sistemas vizinhos (SPP, México)

