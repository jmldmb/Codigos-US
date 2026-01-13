# Análise: Carga/Demanda - PJM

## Descrição

Análise de carga/demanda horária do **PJM** (Pennsylvania-New Jersey-Maryland Interconnection) incluindo:
- Carga/Demanda horária
- Geração por fonte/combustível
- Balanço de oferta e demanda (carga líquida)
- Intercâmbio (importação/exportação)

## Sobre o PJM

O PJM é um dos maiores RTOs (Regional Transmission Organizations) dos Estados Unidos, cobrindo:
- **13 estados** + Distrito de Columbia
- **Capacidade instalada**: ~180 GW
- **Demanda de pico**: ~165 GW
- **Fontes principais**: Nuclear, Gás Natural, Carvão

## Fontes de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoints**:
  - `electricity/rto/region-data/data` - Carga, geração líquida, intercâmbio
  - `electricity/rto/fuel-type-data/data` - Geração por fonte/combustível
- **Frequência**: Horária
- **Código RTO**: `PJM`

## Carga Líquida

### Fórmula
```
Carga Líquida = Demanda - (Geração Solar + Geração Eólica)
```

A carga líquida representa a carga que precisa ser atendida por fontes **controláveis**.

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
python -m analises.carga_demanda_pjm.analise

# Via código
from analises.carga_demanda_pjm import CargaDemandaPJMAnalise

analise = CargaDemandaPJMAnalise()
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


## Descrição

Análise de carga/demanda horária do **PJM** (Pennsylvania-New Jersey-Maryland Interconnection) incluindo:
- Carga/Demanda horária
- Geração por fonte/combustível
- Balanço de oferta e demanda (carga líquida)
- Intercâmbio (importação/exportação)

## Sobre o PJM

O PJM é um dos maiores RTOs (Regional Transmission Organizations) dos Estados Unidos, cobrindo:
- **13 estados** + Distrito de Columbia
- **Capacidade instalada**: ~180 GW
- **Demanda de pico**: ~165 GW
- **Fontes principais**: Nuclear, Gás Natural, Carvão

## Fontes de Dados

- **Provedor**: EIA - U.S. Energy Information Administration
- **Endpoints**:
  - `electricity/rto/region-data/data` - Carga, geração líquida, intercâmbio
  - `electricity/rto/fuel-type-data/data` - Geração por fonte/combustível
- **Frequência**: Horária
- **Código RTO**: `PJM`

## Carga Líquida

### Fórmula
```
Carga Líquida = Demanda - (Geração Solar + Geração Eólica)
```

A carga líquida representa a carga que precisa ser atendida por fontes **controláveis**.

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
python -m analises.carga_demanda_pjm.analise

# Via código
from analises.carga_demanda_pjm import CargaDemandaPJMAnalise

analise = CargaDemandaPJMAnalise()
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

