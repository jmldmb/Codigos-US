#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
EXEMPLOS DE USO - US Power Sector Data System
==============================================

Este arquivo demonstra como utilizar o sistema de diferentes formas.
"""

from datetime import date, timedelta
from pathlib import Path

# Adicionar diretório raiz ao path
import sys
ROOT_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(ROOT_DIR))


def exemplo_orquestrador():
    """Exemplo usando o orquestrador principal."""
    print("\n" + "="*50)
    print("EXEMPLO 1: Usando o Orquestrador")
    print("="*50)
    
    from main import USPowerOrchestrator
    
    # Inicializar
    orch = USPowerOrchestrator()
    
    # Testar conexões
    print("\n1. Testando conexões...")
    status = orch.test_connections()
    
    # Capturar preços do PJM
    print("\n2. Capturando preços do PJM...")
    start = date.today() - timedelta(days=3)
    prices = orch.fetch_prices(
        regions=["pjm"],
        start_date=start,
        save=False  # Não salvar para teste
    )
    
    if prices:
        print(f"   Dados capturados: {len(prices[0])} registros")
    
    print("\n✓ Exemplo concluído!")


def exemplo_provedor_direto():
    """Exemplo usando provedores diretamente."""
    print("\n" + "="*50)
    print("EXEMPLO 2: Usando Provedores Diretamente")
    print("="*50)
    
    from providers import PJMProvider, EIAProvider
    from core import ConfigLoader
    
    # Carregar configuração
    config = ConfigLoader(str(ROOT_DIR / "config" / "config.yaml"))
    
    # Usar PJM
    print("\n1. Buscando dados do PJM...")
    pjm = PJMProvider(config)
    
    # Testar conexão
    if pjm.test_connection():
        print("   ✓ Conexão PJM OK")
    
    # Buscar demanda
    demand = pjm.fetch_demand(
        region="PJM-RTO",
        start_date=date.today() - timedelta(days=1),
        end_date=date.today()
    )
    print(f"   Demanda: {len(demand)} registros")
    
    # Usar EIA
    print("\n2. Buscando dados da EIA...")
    eia = EIAProvider(config)
    
    if eia.test_connection():
        print("   ✓ Conexão EIA OK")
    
    generation = eia.fetch_generation(
        region="pjm",
        start_date=date.today() - timedelta(days=1),
        fuel_type="wind"
    )
    print(f"   Geração eólica: {len(generation)} registros")
    
    print("\n✓ Exemplo concluído!")


def exemplo_data_handler():
    """Exemplo usando o DataHandler para manipulação de dados."""
    print("\n" + "="*50)
    print("EXEMPLO 3: Manipulação de Dados")
    print("="*50)
    
    import pandas as pd
    from core import DataHandler
    
    # Criar dados de exemplo
    df = pd.DataFrame({
        'datetime': pd.date_range(start='2024-01-01', periods=24, freq='H'),
        'region': 'PJM',
        'lmp': [30 + i*0.5 for i in range(24)],
        'demand_mw': [45000 + i*100 for i in range(24)]
    })
    
    handler = DataHandler()
    
    # Verificar qualidade dos dados
    print("\n1. Verificando qualidade dos dados...")
    quality = handler.check_data_quality(
        df,
        datetime_col='datetime',
        expected_freq='H'
    )
    print(f"   Total de linhas: {quality['total_rows']}")
    print(f"   Valores faltantes: {quality['missing_values']}")
    print(f"   Duplicatas: {quality['duplicates']}")
    
    # Reamostrar para diário
    print("\n2. Reamostrando para frequência diária...")
    df_daily = handler.resample_data(
        df,
        datetime_col='datetime',
        freq='D',
        agg_func={'lmp': 'mean', 'demand_mw': 'max'}
    )
    print(f"   Resultado: {len(df_daily)} registros diários")
    
    # Calcular estatísticas
    print("\n3. Calculando estatísticas...")
    stats = handler.calculate_statistics(df, value_cols=['lmp', 'demand_mw'])
    print(stats)
    
    print("\n✓ Exemplo concluído!")


def exemplo_config():
    """Exemplo usando o ConfigLoader."""
    print("\n" + "="*50)
    print("EXEMPLO 4: Configurações")
    print("="*50)
    
    from core import ConfigLoader
    
    config = ConfigLoader(str(ROOT_DIR / "config" / "config.yaml"))
    
    # Acessar configurações
    print("\n1. Configurações do projeto:")
    print(f"   Nome: {config.get('projeto.nome')}")
    print(f"   Versão: {config.get('projeto.versao')}")
    
    print("\n2. Regiões habilitadas:")
    for region in config.list_enabled_regions():
        region_config = config.get_region_config(region)
        print(f"   - {region.upper()}: {region_config['nome']}")
    
    print("\n3. Temas configurados:")
    for theme, theme_config in config.get('temas', {}).items():
        print(f"   - {theme}: {theme_config['nome']}")
    
    print("\n4. Provedores habilitados:")
    for provider in config.list_enabled_providers():
        prov_config = config.get_provider_config(provider)
        print(f"   - {provider.upper()}: {prov_config['nome']}")
    
    print("\n✓ Exemplo concluído!")


def main():
    """Executa todos os exemplos."""
    print("\n" + "="*60)
    print("US POWER SECTOR DATA SYSTEM - EXEMPLOS DE USO")
    print("="*60)
    
    try:
        # Exemplo de configuração (sempre funciona)
        exemplo_config()
        
        # Exemplo de data handler (sempre funciona)
        exemplo_data_handler()
        
        # Exemplo de provedor direto (requer conexão)
        exemplo_provedor_direto()
        
        # Exemplo de orquestrador (requer conexão)
        # exemplo_orquestrador()
        
        print("\n" + "="*60)
        print("TODOS OS EXEMPLOS EXECUTADOS COM SUCESSO!")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-

"""
EXEMPLOS DE USO - US Power Sector Data System
==============================================

Este arquivo demonstra como utilizar o sistema de diferentes formas.
"""

from datetime import date, timedelta
from pathlib import Path

# Adicionar diretório raiz ao path
import sys
ROOT_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(ROOT_DIR))


def exemplo_orquestrador():
    """Exemplo usando o orquestrador principal."""
    print("\n" + "="*50)
    print("EXEMPLO 1: Usando o Orquestrador")
    print("="*50)
    
    from main import USPowerOrchestrator
    
    # Inicializar
    orch = USPowerOrchestrator()
    
    # Testar conexões
    print("\n1. Testando conexões...")
    status = orch.test_connections()
    
    # Capturar preços do PJM
    print("\n2. Capturando preços do PJM...")
    start = date.today() - timedelta(days=3)
    prices = orch.fetch_prices(
        regions=["pjm"],
        start_date=start,
        save=False  # Não salvar para teste
    )
    
    if prices:
        print(f"   Dados capturados: {len(prices[0])} registros")
    
    print("\n✓ Exemplo concluído!")


def exemplo_provedor_direto():
    """Exemplo usando provedores diretamente."""
    print("\n" + "="*50)
    print("EXEMPLO 2: Usando Provedores Diretamente")
    print("="*50)
    
    from providers import PJMProvider, EIAProvider
    from core import ConfigLoader
    
    # Carregar configuração
    config = ConfigLoader(str(ROOT_DIR / "config" / "config.yaml"))
    
    # Usar PJM
    print("\n1. Buscando dados do PJM...")
    pjm = PJMProvider(config)
    
    # Testar conexão
    if pjm.test_connection():
        print("   ✓ Conexão PJM OK")
    
    # Buscar demanda
    demand = pjm.fetch_demand(
        region="PJM-RTO",
        start_date=date.today() - timedelta(days=1),
        end_date=date.today()
    )
    print(f"   Demanda: {len(demand)} registros")
    
    # Usar EIA
    print("\n2. Buscando dados da EIA...")
    eia = EIAProvider(config)
    
    if eia.test_connection():
        print("   ✓ Conexão EIA OK")
    
    generation = eia.fetch_generation(
        region="pjm",
        start_date=date.today() - timedelta(days=1),
        fuel_type="wind"
    )
    print(f"   Geração eólica: {len(generation)} registros")
    
    print("\n✓ Exemplo concluído!")


def exemplo_data_handler():
    """Exemplo usando o DataHandler para manipulação de dados."""
    print("\n" + "="*50)
    print("EXEMPLO 3: Manipulação de Dados")
    print("="*50)
    
    import pandas as pd
    from core import DataHandler
    
    # Criar dados de exemplo
    df = pd.DataFrame({
        'datetime': pd.date_range(start='2024-01-01', periods=24, freq='H'),
        'region': 'PJM',
        'lmp': [30 + i*0.5 for i in range(24)],
        'demand_mw': [45000 + i*100 for i in range(24)]
    })
    
    handler = DataHandler()
    
    # Verificar qualidade dos dados
    print("\n1. Verificando qualidade dos dados...")
    quality = handler.check_data_quality(
        df,
        datetime_col='datetime',
        expected_freq='H'
    )
    print(f"   Total de linhas: {quality['total_rows']}")
    print(f"   Valores faltantes: {quality['missing_values']}")
    print(f"   Duplicatas: {quality['duplicates']}")
    
    # Reamostrar para diário
    print("\n2. Reamostrando para frequência diária...")
    df_daily = handler.resample_data(
        df,
        datetime_col='datetime',
        freq='D',
        agg_func={'lmp': 'mean', 'demand_mw': 'max'}
    )
    print(f"   Resultado: {len(df_daily)} registros diários")
    
    # Calcular estatísticas
    print("\n3. Calculando estatísticas...")
    stats = handler.calculate_statistics(df, value_cols=['lmp', 'demand_mw'])
    print(stats)
    
    print("\n✓ Exemplo concluído!")


def exemplo_config():
    """Exemplo usando o ConfigLoader."""
    print("\n" + "="*50)
    print("EXEMPLO 4: Configurações")
    print("="*50)
    
    from core import ConfigLoader
    
    config = ConfigLoader(str(ROOT_DIR / "config" / "config.yaml"))
    
    # Acessar configurações
    print("\n1. Configurações do projeto:")
    print(f"   Nome: {config.get('projeto.nome')}")
    print(f"   Versão: {config.get('projeto.versao')}")
    
    print("\n2. Regiões habilitadas:")
    for region in config.list_enabled_regions():
        region_config = config.get_region_config(region)
        print(f"   - {region.upper()}: {region_config['nome']}")
    
    print("\n3. Temas configurados:")
    for theme, theme_config in config.get('temas', {}).items():
        print(f"   - {theme}: {theme_config['nome']}")
    
    print("\n4. Provedores habilitados:")
    for provider in config.list_enabled_providers():
        prov_config = config.get_provider_config(provider)
        print(f"   - {provider.upper()}: {prov_config['nome']}")
    
    print("\n✓ Exemplo concluído!")


def main():
    """Executa todos os exemplos."""
    print("\n" + "="*60)
    print("US POWER SECTOR DATA SYSTEM - EXEMPLOS DE USO")
    print("="*60)
    
    try:
        # Exemplo de configuração (sempre funciona)
        exemplo_config()
        
        # Exemplo de data handler (sempre funciona)
        exemplo_data_handler()
        
        # Exemplo de provedor direto (requer conexão)
        exemplo_provedor_direto()
        
        # Exemplo de orquestrador (requer conexão)
        # exemplo_orquestrador()
        
        print("\n" + "="*60)
        print("TODOS OS EXEMPLOS EXECUTADOS COM SUCESSO!")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

