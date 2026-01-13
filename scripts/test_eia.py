#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TESTE DO PROVEDOR EIA
=====================

Script para testar e validar a captura de dados da EIA.

Uso:
    python scripts/test_eia.py
    python scripts/test_eia.py --with-key YOUR_API_KEY
"""

import sys
import os
from pathlib import Path
from datetime import date, timedelta

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from core import ConfigLoader, setup_logger
from providers import EIAProvider


def test_eia_connection(eia: EIAProvider) -> bool:
    """Testa conexão com a API."""
    print("\n" + "="*50)
    print("1. TESTE DE CONEXAO")
    print("="*50)
    
    status = eia.test_connection()
    print(f"   Status: {'[OK]' if status else '[FALHOU]'}")
    
    if not status:
        print("\n   ATENCAO: Verifique se a API key esta configurada corretamente")
        print("   Para obter uma API key gratuita:")
        print("   https://www.eia.gov/opendata/register.php")
    
    return status


def test_api_info(eia: EIAProvider):
    """Mostra informações da API."""
    print("\n" + "="*50)
    print("2. INFORMAÇÕES DA API")
    print("="*50)
    
    info = eia.get_api_info()
    
    print(f"\n   Provider: {info['provider']}")
    print(f"   API Version: {info['api_version']}")
    print(f"   Base URL: {info['base_url']}")
    
    print(f"\n   Endpoints disponíveis:")
    for name, endpoint in info['endpoints'].items():
        print(f"     - {name}: {endpoint}")
    
    print(f"\n   Regiões mapeadas: {len(info['regions'])}")
    print(f"   Tipos de combustível: {len(info['fuel_types'])}")


def test_generation_data(eia: EIAProvider):
    """Testa captura de dados de geração."""
    print("\n" + "="*50)
    print("3. TESTE DE DADOS DE GERAÇÃO")
    print("="*50)
    
    # Período de teste
    end_date = date.today()
    start_date = end_date - timedelta(days=2)
    
    print(f"\n   Período: {start_date} a {end_date}")
    
    # Testar para PJM
    print("\n   Buscando geração do PJM (todas as fontes)...")
    df = eia.fetch_generation(
        region="pjm",
        start_date=start_date,
        end_date=end_date,
        frequency="hourly"
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        print(f"   [OK] Colunas: {list(df.columns)}")
        print(f"\n   Fontes de geracao encontradas:")
        if "fuel_name" in df.columns:
            for fuel in df["fuel_name"].unique():
                print(f"     - {fuel}")
        
        print(f"\n   Amostra dos dados:")
        print(df.head(3).to_string(index=False))
    else:
        print("   [X] Sem dados retornados")
    
    return df


def test_demand_data(eia: EIAProvider):
    """Testa captura de dados de demanda."""
    print("\n" + "="*50)
    print("4. TESTE DE DADOS DE DEMANDA")
    print("="*50)
    
    end_date = date.today()
    start_date = end_date - timedelta(days=1)
    
    print(f"\n   Período: {start_date} a {end_date}")
    
    # Testar demanda do ERCOT
    print("\n   Buscando demanda do ERCOT...")
    df = eia.fetch_demand(
        region="ercot",
        start_date=start_date,
        end_date=end_date
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        print(f"   [OK] Colunas: {list(df.columns)}")
        
        if "demand_mw" in df.columns:
            print(f"\n   Estatisticas de demanda (MW):")
            print(f"     - Minimo: {df['demand_mw'].min():,.0f}")
            print(f"     - Maximo: {df['demand_mw'].max():,.0f}")
            print(f"     - Media: {df['demand_mw'].mean():,.0f}")
    else:
        print("   [X] Sem dados retornados")
    
    return df


def test_all_regions(eia: EIAProvider):
    """Testa captura de demanda de todas as regiões."""
    print("\n" + "="*50)
    print("5. TESTE DE TODAS AS REGIÕES")
    print("="*50)
    
    end_date = date.today()
    start_date = end_date - timedelta(hours=6)  # Últimas 6 horas
    
    print(f"\n   Buscando demanda de todas as regiões...")
    df = eia.fetch_all_regions_demand(
        start_date=start_date,
        end_date=end_date
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        
        if "region_name" in df.columns:
            print(f"\n   Regioes encontradas:")
            for region in df["region_name"].unique()[:10]:  # Top 10
                print(f"     - {region}")
            
            if len(df["region_name"].unique()) > 10:
                print(f"     ... e mais {len(df['region_name'].unique()) - 10} regioes")
    else:
        print("   [X] Sem dados retornados")
    
    return df


def test_fuel_mix(eia: EIAProvider):
    """Testa captura do mix de combustíveis."""
    print("\n" + "="*50)
    print("6. TESTE DE MIX DE COMBUSTÍVEIS")
    print("="*50)
    
    end_date = date.today()
    start_date = end_date - timedelta(days=1)
    
    print(f"\n   Buscando mix de combustíveis do CAISO...")
    df = eia.fetch_all_fuel_mix(
        region="caiso",
        start_date=start_date,
        end_date=end_date
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        
        if "fuel_name" in df.columns and "generation_mwh" in df.columns:
            # Agrupar por fonte
            fuel_summary = df.groupby("fuel_name")["generation_mwh"].sum()
            total = fuel_summary.sum()
            
            print(f"\n   Mix de geracao (ultimas 24h):")
            for fuel, gen in fuel_summary.sort_values(ascending=False).items():
                pct = (gen / total) * 100
                print(f"     - {fuel}: {gen:,.0f} MWh ({pct:.1f}%)")
    else:
        print("   [X] Sem dados retornados")
    
    return df


def main():
    """Função principal de teste."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Teste do provedor EIA")
    parser.add_argument("--with-key", type=str, help="API key da EIA")
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("     TESTE DO PROVEDOR EIA - US POWER SECTOR DATA SYSTEM")
    print("="*60)
    
    # Configurar
    if args.with_key:
        os.environ["EIA_API_KEY"] = args.with_key
    
    # Carregar config
    config_path = ROOT_DIR / "config" / "config.yaml"
    
    try:
        config = ConfigLoader(str(config_path))
    except Exception as e:
        print(f"\n⚠️  Erro ao carregar configuração: {e}")
        config = None
    
    # Inicializar provedor
    eia = EIAProvider(config)
    
    # Verificar API key
    if not eia.api_key or eia.api_key.startswith("${"):
        print("\n[!] API key nao configurada!")
        print("   Use: python scripts/test_eia.py --with-key SUA_API_KEY")
        print("   Ou defina a variavel de ambiente EIA_API_KEY")
        print("\n   Para obter uma API key gratuita:")
        print("   https://www.eia.gov/opendata/register.php")
        return
    
    # Executar testes
    try:
        # Teste de conexao
        if not test_eia_connection(eia):
            print("\n[ERRO] Teste de conexao falhou. Verifique sua API key.")
            return
        
        # Informações da API
        test_api_info(eia)
        
        # Dados de geração
        test_generation_data(eia)
        
        # Dados de demanda
        test_demand_data(eia)
        
        # Todas as regiões
        test_all_regions(eia)
        
        # Mix de combustíveis
        test_fuel_mix(eia)
        
        print("\n" + "="*60)
        print("     [OK] TODOS OS TESTES CONCLUIDOS COM SUCESSO!")
        print("="*60)
        
    except Exception as e:
        print(f"\n[ERRO] Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()



"""
TESTE DO PROVEDOR EIA
=====================

Script para testar e validar a captura de dados da EIA.

Uso:
    python scripts/test_eia.py
    python scripts/test_eia.py --with-key YOUR_API_KEY
"""

import sys
import os
from pathlib import Path
from datetime import date, timedelta

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from core import ConfigLoader, setup_logger
from providers import EIAProvider


def test_eia_connection(eia: EIAProvider) -> bool:
    """Testa conexão com a API."""
    print("\n" + "="*50)
    print("1. TESTE DE CONEXAO")
    print("="*50)
    
    status = eia.test_connection()
    print(f"   Status: {'[OK]' if status else '[FALHOU]'}")
    
    if not status:
        print("\n   ATENCAO: Verifique se a API key esta configurada corretamente")
        print("   Para obter uma API key gratuita:")
        print("   https://www.eia.gov/opendata/register.php")
    
    return status


def test_api_info(eia: EIAProvider):
    """Mostra informações da API."""
    print("\n" + "="*50)
    print("2. INFORMAÇÕES DA API")
    print("="*50)
    
    info = eia.get_api_info()
    
    print(f"\n   Provider: {info['provider']}")
    print(f"   API Version: {info['api_version']}")
    print(f"   Base URL: {info['base_url']}")
    
    print(f"\n   Endpoints disponíveis:")
    for name, endpoint in info['endpoints'].items():
        print(f"     - {name}: {endpoint}")
    
    print(f"\n   Regiões mapeadas: {len(info['regions'])}")
    print(f"   Tipos de combustível: {len(info['fuel_types'])}")


def test_generation_data(eia: EIAProvider):
    """Testa captura de dados de geração."""
    print("\n" + "="*50)
    print("3. TESTE DE DADOS DE GERAÇÃO")
    print("="*50)
    
    # Período de teste
    end_date = date.today()
    start_date = end_date - timedelta(days=2)
    
    print(f"\n   Período: {start_date} a {end_date}")
    
    # Testar para PJM
    print("\n   Buscando geração do PJM (todas as fontes)...")
    df = eia.fetch_generation(
        region="pjm",
        start_date=start_date,
        end_date=end_date,
        frequency="hourly"
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        print(f"   [OK] Colunas: {list(df.columns)}")
        print(f"\n   Fontes de geracao encontradas:")
        if "fuel_name" in df.columns:
            for fuel in df["fuel_name"].unique():
                print(f"     - {fuel}")
        
        print(f"\n   Amostra dos dados:")
        print(df.head(3).to_string(index=False))
    else:
        print("   [X] Sem dados retornados")
    
    return df


def test_demand_data(eia: EIAProvider):
    """Testa captura de dados de demanda."""
    print("\n" + "="*50)
    print("4. TESTE DE DADOS DE DEMANDA")
    print("="*50)
    
    end_date = date.today()
    start_date = end_date - timedelta(days=1)
    
    print(f"\n   Período: {start_date} a {end_date}")
    
    # Testar demanda do ERCOT
    print("\n   Buscando demanda do ERCOT...")
    df = eia.fetch_demand(
        region="ercot",
        start_date=start_date,
        end_date=end_date
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        print(f"   [OK] Colunas: {list(df.columns)}")
        
        if "demand_mw" in df.columns:
            print(f"\n   Estatisticas de demanda (MW):")
            print(f"     - Minimo: {df['demand_mw'].min():,.0f}")
            print(f"     - Maximo: {df['demand_mw'].max():,.0f}")
            print(f"     - Media: {df['demand_mw'].mean():,.0f}")
    else:
        print("   [X] Sem dados retornados")
    
    return df


def test_all_regions(eia: EIAProvider):
    """Testa captura de demanda de todas as regiões."""
    print("\n" + "="*50)
    print("5. TESTE DE TODAS AS REGIÕES")
    print("="*50)
    
    end_date = date.today()
    start_date = end_date - timedelta(hours=6)  # Últimas 6 horas
    
    print(f"\n   Buscando demanda de todas as regiões...")
    df = eia.fetch_all_regions_demand(
        start_date=start_date,
        end_date=end_date
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        
        if "region_name" in df.columns:
            print(f"\n   Regioes encontradas:")
            for region in df["region_name"].unique()[:10]:  # Top 10
                print(f"     - {region}")
            
            if len(df["region_name"].unique()) > 10:
                print(f"     ... e mais {len(df['region_name'].unique()) - 10} regioes")
    else:
        print("   [X] Sem dados retornados")
    
    return df


def test_fuel_mix(eia: EIAProvider):
    """Testa captura do mix de combustíveis."""
    print("\n" + "="*50)
    print("6. TESTE DE MIX DE COMBUSTÍVEIS")
    print("="*50)
    
    end_date = date.today()
    start_date = end_date - timedelta(days=1)
    
    print(f"\n   Buscando mix de combustíveis do CAISO...")
    df = eia.fetch_all_fuel_mix(
        region="caiso",
        start_date=start_date,
        end_date=end_date
    )
    
    if not df.empty:
        print(f"   [OK] Registros obtidos: {len(df)}")
        
        if "fuel_name" in df.columns and "generation_mwh" in df.columns:
            # Agrupar por fonte
            fuel_summary = df.groupby("fuel_name")["generation_mwh"].sum()
            total = fuel_summary.sum()
            
            print(f"\n   Mix de geracao (ultimas 24h):")
            for fuel, gen in fuel_summary.sort_values(ascending=False).items():
                pct = (gen / total) * 100
                print(f"     - {fuel}: {gen:,.0f} MWh ({pct:.1f}%)")
    else:
        print("   [X] Sem dados retornados")
    
    return df


def main():
    """Função principal de teste."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Teste do provedor EIA")
    parser.add_argument("--with-key", type=str, help="API key da EIA")
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("     TESTE DO PROVEDOR EIA - US POWER SECTOR DATA SYSTEM")
    print("="*60)
    
    # Configurar
    if args.with_key:
        os.environ["EIA_API_KEY"] = args.with_key
    
    # Carregar config
    config_path = ROOT_DIR / "config" / "config.yaml"
    
    try:
        config = ConfigLoader(str(config_path))
    except Exception as e:
        print(f"\n⚠️  Erro ao carregar configuração: {e}")
        config = None
    
    # Inicializar provedor
    eia = EIAProvider(config)
    
    # Verificar API key
    if not eia.api_key or eia.api_key.startswith("${"):
        print("\n[!] API key nao configurada!")
        print("   Use: python scripts/test_eia.py --with-key SUA_API_KEY")
        print("   Ou defina a variavel de ambiente EIA_API_KEY")
        print("\n   Para obter uma API key gratuita:")
        print("   https://www.eia.gov/opendata/register.php")
        return
    
    # Executar testes
    try:
        # Teste de conexao
        if not test_eia_connection(eia):
            print("\n[ERRO] Teste de conexao falhou. Verifique sua API key.")
            return
        
        # Informações da API
        test_api_info(eia)
        
        # Dados de geração
        test_generation_data(eia)
        
        # Dados de demanda
        test_demand_data(eia)
        
        # Todas as regiões
        test_all_regions(eia)
        
        # Mix de combustíveis
        test_fuel_mix(eia)
        
        print("\n" + "="*60)
        print("     [OK] TODOS OS TESTES CONCLUIDOS COM SUCESSO!")
        print("="*60)
        
    except Exception as e:
        print(f"\n[ERRO] Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

