#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
US POWER SECTOR DATA SYSTEM - ORQUESTRADOR PRINCIPAL
=====================================================

Este script coordena toda a captura, processamento e análise
de dados do setor elétrico americano.

Uso:
    python main.py --help
    python main.py --region pjm --theme prices --days 7
    python main.py --all-regions --theme generation
    python main.py --test-connections
"""

import os
import sys
import argparse
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Optional

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from core import ConfigLoader, setup_logger, get_logger, DataHandler
from providers import (
    EIAProvider, PJMProvider, ERCOTProvider, CAISOProvider,
    MISOProvider, NYISOProvider, ISONEProvider, SPPProvider,
    get_provider, REGION_PROVIDERS
)


class USPowerOrchestrator:
    """
    Orquestrador principal do sistema de dados do setor elétrico US.
    
    Coordena a captura de dados de múltiplos provedores e regiões,
    processamento e armazenamento.
    """
    
    def __init__(self, config_path: str = None):
        """
        Inicializa o orquestrador.
        
        Args:
            config_path: Caminho para arquivo de configuração (opcional)
        """
        # Carregar configuração
        if config_path is None:
            config_path = ROOT_DIR / "config" / "config.yaml"
        
        self.config = ConfigLoader(str(config_path))
        
        # Configurar logging
        log_config = self.config.get("logging", {})
        log_file = ROOT_DIR / self.config.get("diretorios.logs", "logs") / log_config.get("arquivo", "us_power_system.log")
        
        self.logger = setup_logger(
            name="orchestrator",
            log_file=str(log_file),
            level=log_config.get("nivel", "INFO"),
            formato=log_config.get("formato", "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )
        
        # Inicializar handlers
        self.data_handler = DataHandler()
        
        # Cache de provedores inicializados
        self._providers = {}
        
        # Criar diretórios necessários
        self._setup_directories()
        
        self.logger.info("Orquestrador US Power inicializado")
    
    def _setup_directories(self):
        """Cria estrutura de diretórios necessária."""
        dirs = [
            self.config.get("diretorios.data_raw", "data/raw"),
            self.config.get("diretorios.data_processed", "data/processed"),
            self.config.get("diretorios.output_charts", "output/charts"),
            self.config.get("diretorios.output_reports", "output/reports"),
            self.config.get("diretorios.logs", "logs"),
        ]
        
        for dir_path in dirs:
            full_path = ROOT_DIR / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
        
        # Criar subdiretórios por região em data/raw
        for region in self.config.get("regioes", {}).keys():
            (ROOT_DIR / "data" / "raw" / region).mkdir(parents=True, exist_ok=True)
        
        # Criar subdiretórios por tema em data/processed
        for theme in self.config.get("temas", {}).keys():
            (ROOT_DIR / "data" / "processed" / theme).mkdir(parents=True, exist_ok=True)
    
    def get_provider(self, region: str):
        """
        Obtém instância do provedor para uma região.
        
        Args:
            region: Nome da região (pjm, ercot, etc.)
            
        Returns:
            Instância do provedor
        """
        region = region.lower()
        
        if region not in self._providers:
            provider_class = get_provider(region)
            self._providers[region] = provider_class(self.config)
        
        return self._providers[region]
    
    def test_connections(self) -> dict:
        """
        Testa conexão com todos os provedores.
        
        Returns:
            Dicionário com status de cada provedor
        """
        self.logger.info("Testando conexões com provedores...")
        results = {}
        
        for region in REGION_PROVIDERS.keys():
            try:
                provider = self.get_provider(region)
                status = provider.test_connection()
                results[region] = "OK" if status else "FALHOU"
                self.logger.info(f"  {region.upper()}: {'✓' if status else '✗'}")
            except Exception as e:
                results[region] = f"ERRO: {str(e)}"
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        # Testar EIA separadamente
        try:
            eia = EIAProvider(self.config)
            status = eia.test_connection()
            results["eia"] = "OK" if status else "FALHOU"
            self.logger.info(f"  EIA: {'✓' if status else '✗'}")
        except Exception as e:
            results["eia"] = f"ERRO: {str(e)}"
        
        return results
    
    def fetch_prices(
        self,
        regions: List[str] = None,
        start_date: date = None,
        end_date: date = None,
        save: bool = True
    ):
        """
        Captura dados de preços de energia.
        
        Args:
            regions: Lista de regiões (None = todas habilitadas)
            start_date: Data inicial
            end_date: Data final
            save: Se True, salva os dados
        """
        if regions is None:
            regions = self.config.list_enabled_regions()
        
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Capturando preços para regiões: {regions}")
        
        all_data = []
        
        for region in regions:
            try:
                provider = self.get_provider(region)
                df = provider.fetch_prices(
                    region=region,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if not df.empty:
                    all_data.append(df)
                    self.logger.info(f"  {region.upper()}: {len(df)} registros")
                    
                    if save:
                        provider.save_data(
                            df, 
                            filename=f"prices_{region}",
                            region=region,
                            theme="prices",
                            raw=True
                        )
                        
            except Exception as e:
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        return all_data
    
    def fetch_generation(
        self,
        regions: List[str] = None,
        start_date: date = None,
        end_date: date = None,
        fuel_type: str = None,
        save: bool = True
    ):
        """
        Captura dados de geração de energia.
        
        Args:
            regions: Lista de regiões
            start_date: Data inicial
            end_date: Data final
            fuel_type: Tipo de combustível (opcional)
            save: Se True, salva os dados
        """
        if regions is None:
            regions = self.config.list_enabled_regions()
        
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Capturando geração para regiões: {regions}")
        
        all_data = []
        
        for region in regions:
            try:
                provider = self.get_provider(region)
                df = provider.fetch_generation(
                    region=region,
                    start_date=start_date,
                    end_date=end_date,
                    fuel_type=fuel_type
                )
                
                if not df.empty:
                    all_data.append(df)
                    self.logger.info(f"  {region.upper()}: {len(df)} registros")
                    
                    if save:
                        suffix = f"_{fuel_type}" if fuel_type else ""
                        provider.save_data(
                            df,
                            filename=f"generation_{region}{suffix}",
                            region=region,
                            theme="generation",
                            raw=True
                        )
                        
            except Exception as e:
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        return all_data
    
    def fetch_demand(
        self,
        regions: List[str] = None,
        start_date: date = None,
        end_date: date = None,
        save: bool = True
    ):
        """
        Captura dados de demanda/carga.
        
        Args:
            regions: Lista de regiões
            start_date: Data inicial
            end_date: Data final
            save: Se True, salva os dados
        """
        if regions is None:
            regions = self.config.list_enabled_regions()
        
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Capturando demanda para regiões: {regions}")
        
        all_data = []
        
        for region in regions:
            try:
                provider = self.get_provider(region)
                df = provider.fetch_demand(
                    region=region,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if not df.empty:
                    all_data.append(df)
                    self.logger.info(f"  {region.upper()}: {len(df)} registros")
                    
                    if save:
                        provider.save_data(
                            df,
                            filename=f"demand_{region}",
                            region=region,
                            theme="demand",
                            raw=True
                        )
                        
            except Exception as e:
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        return all_data
    
    def run_full_capture(
        self,
        regions: List[str] = None,
        themes: List[str] = None,
        days: int = 7
    ):
        """
        Executa captura completa de dados.
        
        Args:
            regions: Lista de regiões (None = todas)
            themes: Lista de temas (None = todos)
            days: Número de dias para capturar
        """
        start_date = date.today() - timedelta(days=days)
        end_date = date.today()
        
        if themes is None:
            themes = ["prices", "generation", "demand"]
        
        self.logger.info("="*60)
        self.logger.info("INICIANDO CAPTURA COMPLETA")
        self.logger.info(f"Período: {start_date} a {end_date}")
        self.logger.info(f"Regiões: {regions or 'TODAS'}")
        self.logger.info(f"Temas: {themes}")
        self.logger.info("="*60)
        
        results = {}
        
        for theme in themes:
            self.logger.info(f"\n>>> Tema: {theme.upper()}")
            
            if theme == "prices":
                results[theme] = self.fetch_prices(regions, start_date, end_date)
            elif theme == "generation":
                results[theme] = self.fetch_generation(regions, start_date, end_date)
            elif theme == "demand":
                results[theme] = self.fetch_demand(regions, start_date, end_date)
        
        self.logger.info("\n" + "="*60)
        self.logger.info("CAPTURA COMPLETA FINALIZADA")
        self.logger.info("="*60)
        
        return results


def main():
    """Função principal - CLI do orquestrador."""
    parser = argparse.ArgumentParser(
        description="US Power Sector Data System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python main.py --test-connections
  python main.py --region pjm --theme prices --days 7
  python main.py --all-regions --theme generation
  python main.py --full-capture --days 30
        """
    )
    
    # Argumentos de região
    region_group = parser.add_mutually_exclusive_group()
    region_group.add_argument(
        "--region", "-r",
        type=str,
        choices=["pjm", "ercot", "caiso", "miso", "nyiso", "isone", "spp"],
        help="Região específica para captura"
    )
    region_group.add_argument(
        "--all-regions", "-a",
        action="store_true",
        help="Capturar de todas as regiões habilitadas"
    )
    
    # Argumentos de tema
    parser.add_argument(
        "--theme", "-t",
        type=str,
        choices=["prices", "generation", "demand", "all"],
        default="all",
        help="Tema de dados (default: all)"
    )
    
    # Argumentos de período
    parser.add_argument(
        "--days", "-d",
        type=int,
        default=7,
        help="Número de dias para capturar (default: 7)"
    )
    
    # Ações especiais
    parser.add_argument(
        "--test-connections",
        action="store_true",
        help="Testar conexão com todos os provedores"
    )
    
    parser.add_argument(
        "--full-capture",
        action="store_true",
        help="Executar captura completa de todos os dados"
    )
    
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        help="Caminho para arquivo de configuração"
    )
    
    args = parser.parse_args()
    
    # Inicializar orquestrador
    orchestrator = USPowerOrchestrator(config_path=args.config)
    
    try:
        # Testar conexões
        if args.test_connections:
            results = orchestrator.test_connections()
            print("\n" + "="*40)
            print("RESULTADOS DOS TESTES DE CONEXÃO")
            print("="*40)
            for provider, status in results.items():
                icon = "✓" if status == "OK" else "✗"
                print(f"  {icon} {provider.upper()}: {status}")
            return
        
        # Determinar regiões
        regions = None
        if args.region:
            regions = [args.region]
        elif args.all_regions:
            regions = None  # None = todas
        
        # Determinar temas
        themes = None
        if args.theme != "all":
            themes = [args.theme]
        
        # Captura completa ou específica
        if args.full_capture:
            orchestrator.run_full_capture(
                regions=regions,
                themes=themes,
                days=args.days
            )
        elif args.region or args.all_regions:
            orchestrator.run_full_capture(
                regions=regions,
                themes=themes,
                days=args.days
            )
        else:
            parser.print_help()
            
    except KeyboardInterrupt:
        print("\n⚠️ Execução interrompida pelo usuário")
    except Exception as e:
        print(f"\n❌ Erro fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-

"""
US POWER SECTOR DATA SYSTEM - ORQUESTRADOR PRINCIPAL
=====================================================

Este script coordena toda a captura, processamento e análise
de dados do setor elétrico americano.

Uso:
    python main.py --help
    python main.py --region pjm --theme prices --days 7
    python main.py --all-regions --theme generation
    python main.py --test-connections
"""

import os
import sys
import argparse
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Optional

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from core import ConfigLoader, setup_logger, get_logger, DataHandler
from providers import (
    EIAProvider, PJMProvider, ERCOTProvider, CAISOProvider,
    MISOProvider, NYISOProvider, ISONEProvider, SPPProvider,
    get_provider, REGION_PROVIDERS
)


class USPowerOrchestrator:
    """
    Orquestrador principal do sistema de dados do setor elétrico US.
    
    Coordena a captura de dados de múltiplos provedores e regiões,
    processamento e armazenamento.
    """
    
    def __init__(self, config_path: str = None):
        """
        Inicializa o orquestrador.
        
        Args:
            config_path: Caminho para arquivo de configuração (opcional)
        """
        # Carregar configuração
        if config_path is None:
            config_path = ROOT_DIR / "config" / "config.yaml"
        
        self.config = ConfigLoader(str(config_path))
        
        # Configurar logging
        log_config = self.config.get("logging", {})
        log_file = ROOT_DIR / self.config.get("diretorios.logs", "logs") / log_config.get("arquivo", "us_power_system.log")
        
        self.logger = setup_logger(
            name="orchestrator",
            log_file=str(log_file),
            level=log_config.get("nivel", "INFO"),
            formato=log_config.get("formato", "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )
        
        # Inicializar handlers
        self.data_handler = DataHandler()
        
        # Cache de provedores inicializados
        self._providers = {}
        
        # Criar diretórios necessários
        self._setup_directories()
        
        self.logger.info("Orquestrador US Power inicializado")
    
    def _setup_directories(self):
        """Cria estrutura de diretórios necessária."""
        dirs = [
            self.config.get("diretorios.data_raw", "data/raw"),
            self.config.get("diretorios.data_processed", "data/processed"),
            self.config.get("diretorios.output_charts", "output/charts"),
            self.config.get("diretorios.output_reports", "output/reports"),
            self.config.get("diretorios.logs", "logs"),
        ]
        
        for dir_path in dirs:
            full_path = ROOT_DIR / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
        
        # Criar subdiretórios por região em data/raw
        for region in self.config.get("regioes", {}).keys():
            (ROOT_DIR / "data" / "raw" / region).mkdir(parents=True, exist_ok=True)
        
        # Criar subdiretórios por tema em data/processed
        for theme in self.config.get("temas", {}).keys():
            (ROOT_DIR / "data" / "processed" / theme).mkdir(parents=True, exist_ok=True)
    
    def get_provider(self, region: str):
        """
        Obtém instância do provedor para uma região.
        
        Args:
            region: Nome da região (pjm, ercot, etc.)
            
        Returns:
            Instância do provedor
        """
        region = region.lower()
        
        if region not in self._providers:
            provider_class = get_provider(region)
            self._providers[region] = provider_class(self.config)
        
        return self._providers[region]
    
    def test_connections(self) -> dict:
        """
        Testa conexão com todos os provedores.
        
        Returns:
            Dicionário com status de cada provedor
        """
        self.logger.info("Testando conexões com provedores...")
        results = {}
        
        for region in REGION_PROVIDERS.keys():
            try:
                provider = self.get_provider(region)
                status = provider.test_connection()
                results[region] = "OK" if status else "FALHOU"
                self.logger.info(f"  {region.upper()}: {'✓' if status else '✗'}")
            except Exception as e:
                results[region] = f"ERRO: {str(e)}"
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        # Testar EIA separadamente
        try:
            eia = EIAProvider(self.config)
            status = eia.test_connection()
            results["eia"] = "OK" if status else "FALHOU"
            self.logger.info(f"  EIA: {'✓' if status else '✗'}")
        except Exception as e:
            results["eia"] = f"ERRO: {str(e)}"
        
        return results
    
    def fetch_prices(
        self,
        regions: List[str] = None,
        start_date: date = None,
        end_date: date = None,
        save: bool = True
    ):
        """
        Captura dados de preços de energia.
        
        Args:
            regions: Lista de regiões (None = todas habilitadas)
            start_date: Data inicial
            end_date: Data final
            save: Se True, salva os dados
        """
        if regions is None:
            regions = self.config.list_enabled_regions()
        
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Capturando preços para regiões: {regions}")
        
        all_data = []
        
        for region in regions:
            try:
                provider = self.get_provider(region)
                df = provider.fetch_prices(
                    region=region,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if not df.empty:
                    all_data.append(df)
                    self.logger.info(f"  {region.upper()}: {len(df)} registros")
                    
                    if save:
                        provider.save_data(
                            df, 
                            filename=f"prices_{region}",
                            region=region,
                            theme="prices",
                            raw=True
                        )
                        
            except Exception as e:
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        return all_data
    
    def fetch_generation(
        self,
        regions: List[str] = None,
        start_date: date = None,
        end_date: date = None,
        fuel_type: str = None,
        save: bool = True
    ):
        """
        Captura dados de geração de energia.
        
        Args:
            regions: Lista de regiões
            start_date: Data inicial
            end_date: Data final
            fuel_type: Tipo de combustível (opcional)
            save: Se True, salva os dados
        """
        if regions is None:
            regions = self.config.list_enabled_regions()
        
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Capturando geração para regiões: {regions}")
        
        all_data = []
        
        for region in regions:
            try:
                provider = self.get_provider(region)
                df = provider.fetch_generation(
                    region=region,
                    start_date=start_date,
                    end_date=end_date,
                    fuel_type=fuel_type
                )
                
                if not df.empty:
                    all_data.append(df)
                    self.logger.info(f"  {region.upper()}: {len(df)} registros")
                    
                    if save:
                        suffix = f"_{fuel_type}" if fuel_type else ""
                        provider.save_data(
                            df,
                            filename=f"generation_{region}{suffix}",
                            region=region,
                            theme="generation",
                            raw=True
                        )
                        
            except Exception as e:
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        return all_data
    
    def fetch_demand(
        self,
        regions: List[str] = None,
        start_date: date = None,
        end_date: date = None,
        save: bool = True
    ):
        """
        Captura dados de demanda/carga.
        
        Args:
            regions: Lista de regiões
            start_date: Data inicial
            end_date: Data final
            save: Se True, salva os dados
        """
        if regions is None:
            regions = self.config.list_enabled_regions()
        
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Capturando demanda para regiões: {regions}")
        
        all_data = []
        
        for region in regions:
            try:
                provider = self.get_provider(region)
                df = provider.fetch_demand(
                    region=region,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if not df.empty:
                    all_data.append(df)
                    self.logger.info(f"  {region.upper()}: {len(df)} registros")
                    
                    if save:
                        provider.save_data(
                            df,
                            filename=f"demand_{region}",
                            region=region,
                            theme="demand",
                            raw=True
                        )
                        
            except Exception as e:
                self.logger.error(f"  {region.upper()}: ERRO - {e}")
        
        return all_data
    
    def run_full_capture(
        self,
        regions: List[str] = None,
        themes: List[str] = None,
        days: int = 7
    ):
        """
        Executa captura completa de dados.
        
        Args:
            regions: Lista de regiões (None = todas)
            themes: Lista de temas (None = todos)
            days: Número de dias para capturar
        """
        start_date = date.today() - timedelta(days=days)
        end_date = date.today()
        
        if themes is None:
            themes = ["prices", "generation", "demand"]
        
        self.logger.info("="*60)
        self.logger.info("INICIANDO CAPTURA COMPLETA")
        self.logger.info(f"Período: {start_date} a {end_date}")
        self.logger.info(f"Regiões: {regions or 'TODAS'}")
        self.logger.info(f"Temas: {themes}")
        self.logger.info("="*60)
        
        results = {}
        
        for theme in themes:
            self.logger.info(f"\n>>> Tema: {theme.upper()}")
            
            if theme == "prices":
                results[theme] = self.fetch_prices(regions, start_date, end_date)
            elif theme == "generation":
                results[theme] = self.fetch_generation(regions, start_date, end_date)
            elif theme == "demand":
                results[theme] = self.fetch_demand(regions, start_date, end_date)
        
        self.logger.info("\n" + "="*60)
        self.logger.info("CAPTURA COMPLETA FINALIZADA")
        self.logger.info("="*60)
        
        return results


def main():
    """Função principal - CLI do orquestrador."""
    parser = argparse.ArgumentParser(
        description="US Power Sector Data System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python main.py --test-connections
  python main.py --region pjm --theme prices --days 7
  python main.py --all-regions --theme generation
  python main.py --full-capture --days 30
        """
    )
    
    # Argumentos de região
    region_group = parser.add_mutually_exclusive_group()
    region_group.add_argument(
        "--region", "-r",
        type=str,
        choices=["pjm", "ercot", "caiso", "miso", "nyiso", "isone", "spp"],
        help="Região específica para captura"
    )
    region_group.add_argument(
        "--all-regions", "-a",
        action="store_true",
        help="Capturar de todas as regiões habilitadas"
    )
    
    # Argumentos de tema
    parser.add_argument(
        "--theme", "-t",
        type=str,
        choices=["prices", "generation", "demand", "all"],
        default="all",
        help="Tema de dados (default: all)"
    )
    
    # Argumentos de período
    parser.add_argument(
        "--days", "-d",
        type=int,
        default=7,
        help="Número de dias para capturar (default: 7)"
    )
    
    # Ações especiais
    parser.add_argument(
        "--test-connections",
        action="store_true",
        help="Testar conexão com todos os provedores"
    )
    
    parser.add_argument(
        "--full-capture",
        action="store_true",
        help="Executar captura completa de todos os dados"
    )
    
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        help="Caminho para arquivo de configuração"
    )
    
    args = parser.parse_args()
    
    # Inicializar orquestrador
    orchestrator = USPowerOrchestrator(config_path=args.config)
    
    try:
        # Testar conexões
        if args.test_connections:
            results = orchestrator.test_connections()
            print("\n" + "="*40)
            print("RESULTADOS DOS TESTES DE CONEXÃO")
            print("="*40)
            for provider, status in results.items():
                icon = "✓" if status == "OK" else "✗"
                print(f"  {icon} {provider.upper()}: {status}")
            return
        
        # Determinar regiões
        regions = None
        if args.region:
            regions = [args.region]
        elif args.all_regions:
            regions = None  # None = todas
        
        # Determinar temas
        themes = None
        if args.theme != "all":
            themes = [args.theme]
        
        # Captura completa ou específica
        if args.full_capture:
            orchestrator.run_full_capture(
                regions=regions,
                themes=themes,
                days=args.days
            )
        elif args.region or args.all_regions:
            orchestrator.run_full_capture(
                regions=regions,
                themes=themes,
                days=args.days
            )
        else:
            parser.print_help()
            
    except KeyboardInterrupt:
        print("\n⚠️ Execução interrompida pelo usuário")
    except Exception as e:
        print(f"\n❌ Erro fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

