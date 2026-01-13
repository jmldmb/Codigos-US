# 🇺🇸 US Power Sector Data System

Sistema para captura, armazenamento e processamento de dados do setor elétrico americano.

## 📋 Visão Geral

Este projeto centraliza a coleta de dados de múltiplos provedores e ISOs (Independent System Operators) do mercado de energia dos Estados Unidos.

### Provedores Suportados

| Provedor | Região | Status | Dados Disponíveis |
|----------|--------|--------|-------------------|
| **EIA** | Nacional | ✅ | Geração, Demanda, Capacidade |
| **PJM** | Leste | ✅ | LMP, Geração, Demanda, Renováveis |
| **ERCOT** | Texas | 🔧 | SPP, Geração, Demanda, Eólica |
| **CAISO** | Califórnia | 🔧 | LMP, Geração, Demanda, Curtailment |
| **MISO** | Centro-Norte | 🔧 | LMP, Geração, Demanda |
| **NYISO** | Nova York | 🔧 | LBMP, Geração, Demanda |
| **ISO-NE** | Nova Inglaterra | 🔧 | LMP, Geração, Demanda |
| **SPP** | Centro-Sul | 🔧 | LMP, Geração, Eólica |

> ✅ = Implementado | 🔧 = Template (requer API keys/credenciais)

### Categorias de Dados (Temas)

- **Preços (prices)**: LMP, SPP, preços nodais e zonais
- **Geração (generation)**: Por fonte (eólica, solar, térmica, nuclear, hidro)
- **Demanda (demand)**: Carga real e previsão
- **Capacidade (capacity)**: Capacidade instalada por fonte
- **Reservas (reserves)**: Reservas operacionais
- **Renováveis (renewables)**: Curtailment, penetração
- **Clima (weather)**: Temperatura, vento, irradiância

## 🗂️ Estrutura do Projeto

```
Codigos US/
├── config/
│   └── config.yaml           # Configuração global
├── core/                     # Módulos compartilhados
│   ├── __init__.py
│   ├── base_provider.py      # Classe base para provedores
│   ├── config_loader.py      # Carregamento de configurações
│   ├── data_handler.py       # Manipulação de dados
│   └── logger.py             # Logging centralizado
├── providers/                # Implementações por provedor
│   ├── __init__.py
│   ├── eia.py               # EIA (dados nacionais)
│   ├── pjm.py               # PJM Interconnection
│   ├── ercot.py             # ERCOT (Texas)
│   ├── caiso.py             # California ISO
│   ├── miso.py              # Midcontinent ISO
│   ├── nyiso.py             # New York ISO
│   ├── isone.py             # ISO New England
│   └── spp.py               # Southwest Power Pool
├── data/
│   ├── raw/                  # Dados brutos por região
│   │   ├── pjm/
│   │   ├── ercot/
│   │   └── ...
│   └── processed/            # Dados processados por tema
│       ├── prices/
│       ├── generation/
│       └── ...
├── output/
│   ├── charts/               # Gráficos gerados
│   └── reports/              # Relatórios
├── logs/                     # Logs do sistema
├── main.py                   # Entry point principal
├── requirements.txt          # Dependências Python
└── README.md                 # Este arquivo
```

## 🚀 Instalação

### 1. Criar ambiente virtual (recomendado)

```bash
cd "Codigos US"
python -m venv venv
venv\Scripts\activate  # Windows
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar API Keys

Edite o arquivo `config/config.yaml` ou defina variáveis de ambiente:

```bash
# Windows PowerShell
$env:EIA_API_KEY = "sua_chave_eia"
$env:NOAA_API_KEY = "sua_chave_noaa"
```

Para obter API keys:
- **EIA**: https://www.eia.gov/opendata/register.php
- **NOAA**: https://www.ncdc.noaa.gov/cdo-web/token

## 📖 Uso

### Linha de Comando

```bash
# Testar conexões com provedores
python main.py --test-connections

# Capturar preços do PJM (últimos 7 dias)
python main.py --region pjm --theme prices --days 7

# Capturar geração de todas as regiões
python main.py --all-regions --theme generation

# Captura completa (todos os temas, todas as regiões)
python main.py --full-capture --days 30

# Ver ajuda
python main.py --help
```

### Uso Programático

```python
from main import USPowerOrchestrator
from datetime import date, timedelta

# Inicializar orquestrador
orch = USPowerOrchestrator()

# Testar conexões
status = orch.test_connections()

# Capturar preços do PJM
start = date.today() - timedelta(days=7)
prices = orch.fetch_prices(
    regions=["pjm"],
    start_date=start,
    end_date=date.today()
)

# Capturar geração de todas as regiões
generation = orch.fetch_generation()

# Captura completa
orch.run_full_capture(days=30)
```

### Uso Direto dos Provedores

```python
from providers import PJMProvider, EIAProvider
from core import ConfigLoader

# Configurar
config = ConfigLoader("config/config.yaml")

# Usar PJM diretamente
pjm = PJMProvider(config)
prices = pjm.fetch_prices(
    region="PJM-RTO",
    start_date="2024-01-01",
    end_date="2024-01-31",
    market="rt"  # real-time
)

# Usar EIA para dados nacionais
eia = EIAProvider(config)
generation = eia.fetch_generation(
    region="us",  # todo o país
    start_date="2024-01-01",
    fuel_type="wind"
)
```

## ⚙️ Configuração

O arquivo `config/config.yaml` contém todas as configurações do sistema:

```yaml
# Regiões habilitadas
regioes:
  pjm:
    nome: "PJM Interconnection"
    timezone: "America/New_York"
    habilitado: true
  ercot:
    nome: "ERCOT"
    habilitado: true
  # ...

# Provedores de dados
provedores:
  eia:
    base_url: "https://api.eia.gov/v2/"
    api_key: "${EIA_API_KEY}"  # Via variável de ambiente
    habilitado: true

# Categorias de dados
temas:
  prices:
    nome: "Preços de Energia"
    frequencias: ["5min", "hourly", "daily"]
  generation:
    nome: "Geração de Energia"
    fontes: ["wind", "solar", "natural_gas", "coal", "nuclear", "hydro"]
  # ...
```

## 📊 Dados

### Formato de Saída

- **Raw data**: Parquet (compactado, rápido para leitura)
- **Relatórios**: Excel, CSV, HTML
- **Gráficos**: PNG

### Estrutura dos DataFrames

#### Preços
| Coluna | Tipo | Descrição |
|--------|------|-----------|
| datetime | datetime | Timestamp UTC |
| region | str | Código da região |
| lmp | float | Locational Marginal Price ($/MWh) |
| energy_price | float | Componente de energia |
| congestion_price | float | Componente de congestionamento |
| market | str | rt (real-time) ou da (day-ahead) |

#### Geração
| Coluna | Tipo | Descrição |
|--------|------|-----------|
| datetime | datetime | Timestamp UTC |
| region | str | Código da região |
| fuel_type | str | Tipo de combustível |
| generation_mw | float | Geração em MW |

#### Demanda
| Coluna | Tipo | Descrição |
|--------|------|-----------|
| datetime | datetime | Timestamp UTC |
| region | str | Código da região |
| demand_mw | float | Demanda em MW |

## 🔧 Desenvolvimento

### Adicionar Novo Provedor

1. Criar arquivo em `providers/novo_provider.py`
2. Herdar de `BaseProvider`
3. Implementar métodos abstratos: `fetch_prices`, `fetch_generation`, `fetch_demand`
4. Registrar em `providers/__init__.py`

```python
from core.base_provider import BaseProvider

class NovoProvider(BaseProvider):
    PROVIDER_NAME = "novo"
    
    def fetch_prices(self, region, start_date, end_date, **kwargs):
        # Implementação
        pass
    
    def fetch_generation(self, region, start_date, end_date, fuel_type=None, **kwargs):
        # Implementação
        pass
    
    def fetch_demand(self, region, start_date, end_date, **kwargs):
        # Implementação
        pass
```

## 📝 Notas

- Alguns provedores requerem credenciais/API keys para acesso completo
- Dados históricos podem ter delay de algumas horas
- Verifique os termos de uso de cada provedor antes de uso comercial

## 📚 Referências

- [EIA Open Data](https://www.eia.gov/opendata/)
- [PJM Data Miner](https://dataminer2.pjm.com/)
- [ERCOT Grid Info](https://www.ercot.com/gridinfo)
- [CAISO OASIS](http://oasis.caiso.com/)
- [MISO Market Reports](https://www.misoenergy.org/markets-and-operations/)
- [NYISO Market Data](https://www.nyiso.com/market-data)
- [ISO-NE Data](https://www.iso-ne.com/isoexpress/)
- [SPP Marketplace](https://marketplace.spp.org/)

---

*Desenvolvido para análise do setor elétrico americano*


Sistema para captura, armazenamento e processamento de dados do setor elétrico americano.

## 📋 Visão Geral

Este projeto centraliza a coleta de dados de múltiplos provedores e ISOs (Independent System Operators) do mercado de energia dos Estados Unidos.

### Provedores Suportados

| Provedor | Região | Status | Dados Disponíveis |
|----------|--------|--------|-------------------|
| **EIA** | Nacional | ✅ | Geração, Demanda, Capacidade |
| **PJM** | Leste | ✅ | LMP, Geração, Demanda, Renováveis |
| **ERCOT** | Texas | 🔧 | SPP, Geração, Demanda, Eólica |
| **CAISO** | Califórnia | 🔧 | LMP, Geração, Demanda, Curtailment |
| **MISO** | Centro-Norte | 🔧 | LMP, Geração, Demanda |
| **NYISO** | Nova York | 🔧 | LBMP, Geração, Demanda |
| **ISO-NE** | Nova Inglaterra | 🔧 | LMP, Geração, Demanda |
| **SPP** | Centro-Sul | 🔧 | LMP, Geração, Eólica |

> ✅ = Implementado | 🔧 = Template (requer API keys/credenciais)

### Categorias de Dados (Temas)

- **Preços (prices)**: LMP, SPP, preços nodais e zonais
- **Geração (generation)**: Por fonte (eólica, solar, térmica, nuclear, hidro)
- **Demanda (demand)**: Carga real e previsão
- **Capacidade (capacity)**: Capacidade instalada por fonte
- **Reservas (reserves)**: Reservas operacionais
- **Renováveis (renewables)**: Curtailment, penetração
- **Clima (weather)**: Temperatura, vento, irradiância

## 🗂️ Estrutura do Projeto

```
Codigos US/
├── config/
│   └── config.yaml           # Configuração global
├── core/                     # Módulos compartilhados
│   ├── __init__.py
│   ├── base_provider.py      # Classe base para provedores
│   ├── config_loader.py      # Carregamento de configurações
│   ├── data_handler.py       # Manipulação de dados
│   └── logger.py             # Logging centralizado
├── providers/                # Implementações por provedor
│   ├── __init__.py
│   ├── eia.py               # EIA (dados nacionais)
│   ├── pjm.py               # PJM Interconnection
│   ├── ercot.py             # ERCOT (Texas)
│   ├── caiso.py             # California ISO
│   ├── miso.py              # Midcontinent ISO
│   ├── nyiso.py             # New York ISO
│   ├── isone.py             # ISO New England
│   └── spp.py               # Southwest Power Pool
├── data/
│   ├── raw/                  # Dados brutos por região
│   │   ├── pjm/
│   │   ├── ercot/
│   │   └── ...
│   └── processed/            # Dados processados por tema
│       ├── prices/
│       ├── generation/
│       └── ...
├── output/
│   ├── charts/               # Gráficos gerados
│   └── reports/              # Relatórios
├── logs/                     # Logs do sistema
├── main.py                   # Entry point principal
├── requirements.txt          # Dependências Python
└── README.md                 # Este arquivo
```

## 🚀 Instalação

### 1. Criar ambiente virtual (recomendado)

```bash
cd "Codigos US"
python -m venv venv
venv\Scripts\activate  # Windows
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar API Keys

Edite o arquivo `config/config.yaml` ou defina variáveis de ambiente:

```bash
# Windows PowerShell
$env:EIA_API_KEY = "sua_chave_eia"
$env:NOAA_API_KEY = "sua_chave_noaa"
```

Para obter API keys:
- **EIA**: https://www.eia.gov/opendata/register.php
- **NOAA**: https://www.ncdc.noaa.gov/cdo-web/token

## 📖 Uso

### Linha de Comando

```bash
# Testar conexões com provedores
python main.py --test-connections

# Capturar preços do PJM (últimos 7 dias)
python main.py --region pjm --theme prices --days 7

# Capturar geração de todas as regiões
python main.py --all-regions --theme generation

# Captura completa (todos os temas, todas as regiões)
python main.py --full-capture --days 30

# Ver ajuda
python main.py --help
```

### Uso Programático

```python
from main import USPowerOrchestrator
from datetime import date, timedelta

# Inicializar orquestrador
orch = USPowerOrchestrator()

# Testar conexões
status = orch.test_connections()

# Capturar preços do PJM
start = date.today() - timedelta(days=7)
prices = orch.fetch_prices(
    regions=["pjm"],
    start_date=start,
    end_date=date.today()
)

# Capturar geração de todas as regiões
generation = orch.fetch_generation()

# Captura completa
orch.run_full_capture(days=30)
```

### Uso Direto dos Provedores

```python
from providers import PJMProvider, EIAProvider
from core import ConfigLoader

# Configurar
config = ConfigLoader("config/config.yaml")

# Usar PJM diretamente
pjm = PJMProvider(config)
prices = pjm.fetch_prices(
    region="PJM-RTO",
    start_date="2024-01-01",
    end_date="2024-01-31",
    market="rt"  # real-time
)

# Usar EIA para dados nacionais
eia = EIAProvider(config)
generation = eia.fetch_generation(
    region="us",  # todo o país
    start_date="2024-01-01",
    fuel_type="wind"
)
```

## ⚙️ Configuração

O arquivo `config/config.yaml` contém todas as configurações do sistema:

```yaml
# Regiões habilitadas
regioes:
  pjm:
    nome: "PJM Interconnection"
    timezone: "America/New_York"
    habilitado: true
  ercot:
    nome: "ERCOT"
    habilitado: true
  # ...

# Provedores de dados
provedores:
  eia:
    base_url: "https://api.eia.gov/v2/"
    api_key: "${EIA_API_KEY}"  # Via variável de ambiente
    habilitado: true

# Categorias de dados
temas:
  prices:
    nome: "Preços de Energia"
    frequencias: ["5min", "hourly", "daily"]
  generation:
    nome: "Geração de Energia"
    fontes: ["wind", "solar", "natural_gas", "coal", "nuclear", "hydro"]
  # ...
```

## 📊 Dados

### Formato de Saída

- **Raw data**: Parquet (compactado, rápido para leitura)
- **Relatórios**: Excel, CSV, HTML
- **Gráficos**: PNG

### Estrutura dos DataFrames

#### Preços
| Coluna | Tipo | Descrição |
|--------|------|-----------|
| datetime | datetime | Timestamp UTC |
| region | str | Código da região |
| lmp | float | Locational Marginal Price ($/MWh) |
| energy_price | float | Componente de energia |
| congestion_price | float | Componente de congestionamento |
| market | str | rt (real-time) ou da (day-ahead) |

#### Geração
| Coluna | Tipo | Descrição |
|--------|------|-----------|
| datetime | datetime | Timestamp UTC |
| region | str | Código da região |
| fuel_type | str | Tipo de combustível |
| generation_mw | float | Geração em MW |

#### Demanda
| Coluna | Tipo | Descrição |
|--------|------|-----------|
| datetime | datetime | Timestamp UTC |
| region | str | Código da região |
| demand_mw | float | Demanda em MW |

## 🔧 Desenvolvimento

### Adicionar Novo Provedor

1. Criar arquivo em `providers/novo_provider.py`
2. Herdar de `BaseProvider`
3. Implementar métodos abstratos: `fetch_prices`, `fetch_generation`, `fetch_demand`
4. Registrar em `providers/__init__.py`

```python
from core.base_provider import BaseProvider

class NovoProvider(BaseProvider):
    PROVIDER_NAME = "novo"
    
    def fetch_prices(self, region, start_date, end_date, **kwargs):
        # Implementação
        pass
    
    def fetch_generation(self, region, start_date, end_date, fuel_type=None, **kwargs):
        # Implementação
        pass
    
    def fetch_demand(self, region, start_date, end_date, **kwargs):
        # Implementação
        pass
```

## 📝 Notas

- Alguns provedores requerem credenciais/API keys para acesso completo
- Dados históricos podem ter delay de algumas horas
- Verifique os termos de uso de cada provedor antes de uso comercial

## 📚 Referências

- [EIA Open Data](https://www.eia.gov/opendata/)
- [PJM Data Miner](https://dataminer2.pjm.com/)
- [ERCOT Grid Info](https://www.ercot.com/gridinfo)
- [CAISO OASIS](http://oasis.caiso.com/)
- [MISO Market Reports](https://www.misoenergy.org/markets-and-operations/)
- [NYISO Market Data](https://www.nyiso.com/market-data)
- [ISO-NE Data](https://www.iso-ne.com/isoexpress/)
- [SPP Marketplace](https://marketplace.spp.org/)

---

*Desenvolvido para análise do setor elétrico americano*

