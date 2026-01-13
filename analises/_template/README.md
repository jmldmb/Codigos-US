# Análise: [Nome da Análise]

> **TEMPLATE** - Copie esta pasta e customize para criar uma nova análise.

## Descrição

[Descrição detalhada do que a análise faz, qual problema resolve, etc.]

## Fonte de Dados

- **Provedor**: [Nome do provedor]
- **Endpoint/Arquivo**: [Endpoint da API ou nome do arquivo]
- **Frequência**: [Diária, semanal, mensal, anual]
- **Documentação**: [Link para documentação]

## Metodologia

### Coleta de Dados

[Descreva como os dados são obtidos]

### Processamento

[Descreva os filtros e transformações aplicados]

### Análise

[Descreva os cálculos e agregações realizados]

## Uso

```bash
# Via módulo Python
python -m analises.[nome_pasta].analise

# Via código
from analises.[nome_pasta] import [NomeAnalise]

analise = [NomeAnalise]()
resultados = analise.run()
```

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `dados_brutos.parquet` | Dados brutos da fonte |
| `dados_processados.parquet` | Dados após processamento |
| `dados_processados.xlsx` | Dados processados (Excel) |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `grafico1.png` | [Descrição do gráfico] |
| `grafico2.png` | [Descrição do gráfico] |

### Logs

| Arquivo | Descrição |
|---------|-----------|
| `[timestamp]_execucao.log` | Log detalhado da execução |
| `[timestamp]_premissas.json` | Snapshot das premissas usadas |

## Configuração

Veja `config.yaml` para todas as opções configuráveis:

- **fontes**: Configuração das fontes de dados
- **filtros**: Filtros aplicados aos dados
- **parametros**: Parâmetros de cálculo
- **outputs**: Configuração dos outputs

## Premissas e Limitações

### Premissas

- [Premissa 1]
- [Premissa 2]

### Limitações

- [Limitação 1]
- [Limitação 2]

## Changelog

### v1.0.0 (2026-01-12)

- Versão inicial

---

## Checklist para Nova Análise

Ao criar uma nova análise a partir deste template:

- [ ] Renomear pasta de `_template` para nome descritivo
- [ ] Atualizar `NOME`, `VERSAO`, `DESCRICAO` em `analise.py`
- [ ] Renomear classe de `TemplateAnalise` para nome apropriado
- [ ] Configurar fontes de dados em `config.yaml`
- [ ] Implementar `_fetch_data()` 
- [ ] Implementar `_process_data()`
- [ ] Implementar `_validate_data()` (opcional)
- [ ] Implementar `_create_visualizations()` (opcional)
- [ ] Atualizar `README.md` com documentação
- [ ] Testar execução completa
- [ ] Verificar outputs gerados


> **TEMPLATE** - Copie esta pasta e customize para criar uma nova análise.

## Descrição

[Descrição detalhada do que a análise faz, qual problema resolve, etc.]

## Fonte de Dados

- **Provedor**: [Nome do provedor]
- **Endpoint/Arquivo**: [Endpoint da API ou nome do arquivo]
- **Frequência**: [Diária, semanal, mensal, anual]
- **Documentação**: [Link para documentação]

## Metodologia

### Coleta de Dados

[Descreva como os dados são obtidos]

### Processamento

[Descreva os filtros e transformações aplicados]

### Análise

[Descreva os cálculos e agregações realizados]

## Uso

```bash
# Via módulo Python
python -m analises.[nome_pasta].analise

# Via código
from analises.[nome_pasta] import [NomeAnalise]

analise = [NomeAnalise]()
resultados = analise.run()
```

## Outputs

### Dados

| Arquivo | Descrição |
|---------|-----------|
| `dados_brutos.parquet` | Dados brutos da fonte |
| `dados_processados.parquet` | Dados após processamento |
| `dados_processados.xlsx` | Dados processados (Excel) |

### Gráficos

| Arquivo | Descrição |
|---------|-----------|
| `grafico1.png` | [Descrição do gráfico] |
| `grafico2.png` | [Descrição do gráfico] |

### Logs

| Arquivo | Descrição |
|---------|-----------|
| `[timestamp]_execucao.log` | Log detalhado da execução |
| `[timestamp]_premissas.json` | Snapshot das premissas usadas |

## Configuração

Veja `config.yaml` para todas as opções configuráveis:

- **fontes**: Configuração das fontes de dados
- **filtros**: Filtros aplicados aos dados
- **parametros**: Parâmetros de cálculo
- **outputs**: Configuração dos outputs

## Premissas e Limitações

### Premissas

- [Premissa 1]
- [Premissa 2]

### Limitações

- [Limitação 1]
- [Limitação 2]

## Changelog

### v1.0.0 (2026-01-12)

- Versão inicial

---

## Checklist para Nova Análise

Ao criar uma nova análise a partir deste template:

- [ ] Renomear pasta de `_template` para nome descritivo
- [ ] Atualizar `NOME`, `VERSAO`, `DESCRICAO` em `analise.py`
- [ ] Renomear classe de `TemplateAnalise` para nome apropriado
- [ ] Configurar fontes de dados em `config.yaml`
- [ ] Implementar `_fetch_data()` 
- [ ] Implementar `_process_data()`
- [ ] Implementar `_validate_data()` (opcional)
- [ ] Implementar `_create_visualizations()` (opcional)
- [ ] Atualizar `README.md` com documentação
- [ ] Testar execução completa
- [ ] Verificar outputs gerados

