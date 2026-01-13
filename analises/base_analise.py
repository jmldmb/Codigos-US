# -*- coding: utf-8 -*-
"""
Base Analise - Classe Base para Análises Modulares
===================================================

Classe abstrata que define o padrão para todas as análises do sistema.
Garante consistência em:
- Documentação de premissas
- Logging detalhado
- Estrutura de outputs
- Rastreabilidade
"""

import sys
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from logging.handlers import RotatingFileHandler

import yaml
import pandas as pd


class BaseAnalise(ABC):
    """
    Classe base abstrata para todas as análises modulares.
    
    Cada análise deve herdar desta classe e implementar:
    - NOME: Nome identificador da análise
    - VERSAO: Versão da análise
    - DESCRICAO: Descrição breve
    - executar(): Método principal de execução
    
    A classe fornece:
    - Carregamento automático de config.yaml
    - Logging estruturado (console + arquivo)
    - Snapshot de premissas em JSON
    - Estrutura padronizada de outputs
    """
    
    # Metadados obrigatórios (devem ser sobrescritos)
    NOME: str = "base_analise"
    VERSAO: str = "0.0.0"
    DESCRICAO: str = "Análise base - não usar diretamente"
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Inicializa a análise.
        
        Args:
            config_path: Caminho para config.yaml (opcional, usa padrão se não fornecido)
        """
        # Diretórios
        self.analise_dir = Path(__file__).parent / self.NOME
        self.root_dir = Path(__file__).parent.parent
        
        # Paths de output
        self.output_dir = self.root_dir / 'output' / self.NOME
        self.charts_dir = self.output_dir / 'charts'
        self.data_dir = self.output_dir / 'data'
        self.logs_dir = self.output_dir / 'logs'
        
        # Criar diretórios
        self._criar_diretorios()
        
        # Timestamp da execução
        self.timestamp = datetime.now()
        self.timestamp_str = self.timestamp.strftime("%Y-%m-%d_%H-%M-%S")
        
        # Carregar configuração
        self.config_path = config_path or (self.analise_dir / 'config.yaml')
        self.config = self._load_config()
        
        # Setup logger
        self.logger = self._setup_logger()
        
        # Resultados da análise
        self.resultados: Dict[str, Any] = {}
        
    def _criar_diretorios(self):
        """Cria estrutura de diretórios para outputs."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Carrega configuração do arquivo YAML.
        
        Returns:
            Dicionário com configurações
        """
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _setup_logger(self) -> logging.Logger:
        """
        Configura logger com saída para console e arquivo.
        
        Returns:
            Logger configurado
        """
        logger = logging.getLogger(f"analise.{self.NOME}")
        logger.setLevel(logging.DEBUG)
        
        # Limpar handlers existentes
        logger.handlers.clear()
        
        # Formato
        formato = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler console
        console = logging.StreamHandler(sys.stdout)
        console.setLevel(logging.INFO)
        console.setFormatter(formato)
        logger.addHandler(console)
        
        # Handler arquivo (log da execução)
        log_file = self.logs_dir / f"{self.timestamp_str}_execucao.log"
        arquivo = RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        arquivo.setLevel(logging.DEBUG)
        arquivo.setFormatter(formato)
        logger.addHandler(arquivo)
        
        return logger
    
    def _log_premissas(self):
        """
        Loga e salva todas as premissas da análise.
        Cria um snapshot JSON das premissas usadas.
        """
        self.logger.info("="*70)
        self.logger.info(f"  {self.NOME.upper()} v{self.VERSAO}")
        self.logger.info(f"  {self.DESCRICAO}")
        self.logger.info("="*70)
        
        # Informações da execução
        info_execucao = {
            "analise": self.NOME,
            "versao": self.VERSAO,
            "descricao": self.DESCRICAO,
            "timestamp": self.timestamp.isoformat(),
            "config_path": str(self.config_path),
            "config": self.config
        }
        
        # Log das premissas
        self.logger.info("PREMISSAS:")
        
        if 'fontes' in self.config:
            self.logger.info("  Fontes de dados:")
            for fonte in self.config['fontes']:
                self.logger.info(f"    - {fonte.get('nome', 'N/A')}: {fonte.get('descricao', '')}")
                if 'url' in fonte:
                    self.logger.info(f"      URL: {fonte['url']}")
                if 'arquivo' in fonte:
                    self.logger.info(f"      Arquivo: {fonte['arquivo']}")
        
        if 'filtros' in self.config:
            self.logger.info("  Filtros aplicados:")
            for filtro, valor in self.config['filtros'].items():
                self.logger.info(f"    - {filtro}: {valor}")
        
        if 'parametros' in self.config:
            self.logger.info("  Parâmetros:")
            for param, valor in self.config['parametros'].items():
                self.logger.info(f"    - {param}: {valor}")
        
        # Salvar snapshot JSON
        snapshot_path = self.logs_dir / f"{self.timestamp_str}_premissas.json"
        with open(snapshot_path, 'w', encoding='utf-8') as f:
            json.dump(info_execucao, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.debug(f"Premissas salvas em: {snapshot_path}")
    
    def _log_resultado(self, nome: str, valor: Any):
        """
        Registra um resultado da análise.
        
        Args:
            nome: Nome do resultado
            valor: Valor do resultado
        """
        self.resultados[nome] = valor
        
        if isinstance(valor, pd.DataFrame):
            self.logger.info(f"  {nome}: DataFrame com {len(valor)} registros")
        elif isinstance(valor, (int, float)):
            self.logger.info(f"  {nome}: {valor:,.2f}")
        else:
            self.logger.info(f"  {nome}: {valor}")
    
    def salvar_dados(self, df: pd.DataFrame, nome: str, 
                     formatos: List[str] = None) -> Dict[str, Path]:
        """
        Salva DataFrame em múltiplos formatos.
        
        Args:
            df: DataFrame a salvar
            nome: Nome base do arquivo
            formatos: Lista de formatos ('parquet', 'xlsx', 'csv')
            
        Returns:
            Dicionário com paths salvos por formato
        """
        formatos = formatos or self.config.get('outputs', {}).get('formatos_dados', ['parquet'])
        paths = {}
        
        for fmt in formatos:
            path = self.data_dir / f"{nome}.{fmt}"
            
            try:
                if fmt == 'parquet':
                    df.to_parquet(path, index=False)
                elif fmt == 'xlsx':
                    df.to_excel(path, index=False)
                elif fmt == 'csv':
                    df.to_csv(path, index=False, encoding='utf-8-sig')
                
                paths[fmt] = path
                self.logger.debug(f"Dados salvos: {path}")
            except Exception as e:
                self.logger.warning(f"Erro ao salvar {fmt}: {e}")
        
        return paths
    
    def salvar_grafico(self, fig, nome: str, **kwargs) -> Path:
        """
        Salva figura matplotlib/plotly.
        
        Args:
            fig: Figura a salvar
            nome: Nome do arquivo (sem extensão)
            **kwargs: Argumentos adicionais para savefig
            
        Returns:
            Path do arquivo salvo
        """
        config_output = self.config.get('outputs', {})
        formato = config_output.get('formato_graficos', 'png')
        dpi = config_output.get('dpi', 150)
        
        path = self.charts_dir / f"{nome}.{formato}"
        
        # Matplotlib
        if hasattr(fig, 'savefig'):
            fig.savefig(path, dpi=dpi, bbox_inches='tight', **kwargs)
        # Plotly
        elif hasattr(fig, 'write_image'):
            fig.write_image(path, scale=2, **kwargs)
        
        self.logger.debug(f"Gráfico salvo: {path}")
        return path
    
    @abstractmethod
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise principal.
        
        Este método deve ser implementado por cada análise.
        Deve retornar um dicionário com os resultados.
        
        Returns:
            Dicionário com resultados da análise
        """
        pass
    
    def run(self) -> Dict[str, Any]:
        """
        Executa a análise com logging completo.
        
        Este é o ponto de entrada principal para executar uma análise.
        
        Returns:
            Dicionário com resultados da análise
        """
        try:
            # Log inicial
            self._log_premissas()
            
            self.logger.info("")
            self.logger.info("INICIANDO ANÁLISE...")
            self.logger.info("-"*70)
            
            inicio = datetime.now()
            
            # Executar análise
            self.resultados = self.executar()
            
            fim = datetime.now()
            duracao = (fim - inicio).total_seconds()
            
            # Log final
            self.logger.info("-"*70)
            self.logger.info("ANÁLISE CONCLUÍDA!")
            self.logger.info(f"  Duração: {duracao:.1f} segundos")
            self.logger.info(f"  Outputs: {self.output_dir}")
            self.logger.info("="*70)
            
            return self.resultados
            
        except Exception as e:
            self.logger.error(f"ERRO NA ANÁLISE: {e}", exc_info=True)
            raise
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}('{self.NOME}' v{self.VERSAO})>"

"""
Base Analise - Classe Base para Análises Modulares
===================================================

Classe abstrata que define o padrão para todas as análises do sistema.
Garante consistência em:
- Documentação de premissas
- Logging detalhado
- Estrutura de outputs
- Rastreabilidade
"""

import sys
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from logging.handlers import RotatingFileHandler

import yaml
import pandas as pd


class BaseAnalise(ABC):
    """
    Classe base abstrata para todas as análises modulares.
    
    Cada análise deve herdar desta classe e implementar:
    - NOME: Nome identificador da análise
    - VERSAO: Versão da análise
    - DESCRICAO: Descrição breve
    - executar(): Método principal de execução
    
    A classe fornece:
    - Carregamento automático de config.yaml
    - Logging estruturado (console + arquivo)
    - Snapshot de premissas em JSON
    - Estrutura padronizada de outputs
    """
    
    # Metadados obrigatórios (devem ser sobrescritos)
    NOME: str = "base_analise"
    VERSAO: str = "0.0.0"
    DESCRICAO: str = "Análise base - não usar diretamente"
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Inicializa a análise.
        
        Args:
            config_path: Caminho para config.yaml (opcional, usa padrão se não fornecido)
        """
        # Diretórios
        self.analise_dir = Path(__file__).parent / self.NOME
        self.root_dir = Path(__file__).parent.parent
        
        # Paths de output
        self.output_dir = self.root_dir / 'output' / self.NOME
        self.charts_dir = self.output_dir / 'charts'
        self.data_dir = self.output_dir / 'data'
        self.logs_dir = self.output_dir / 'logs'
        
        # Criar diretórios
        self._criar_diretorios()
        
        # Timestamp da execução
        self.timestamp = datetime.now()
        self.timestamp_str = self.timestamp.strftime("%Y-%m-%d_%H-%M-%S")
        
        # Carregar configuração
        self.config_path = config_path or (self.analise_dir / 'config.yaml')
        self.config = self._load_config()
        
        # Setup logger
        self.logger = self._setup_logger()
        
        # Resultados da análise
        self.resultados: Dict[str, Any] = {}
        
    def _criar_diretorios(self):
        """Cria estrutura de diretórios para outputs."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Carrega configuração do arquivo YAML.
        
        Returns:
            Dicionário com configurações
        """
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _setup_logger(self) -> logging.Logger:
        """
        Configura logger com saída para console e arquivo.
        
        Returns:
            Logger configurado
        """
        logger = logging.getLogger(f"analise.{self.NOME}")
        logger.setLevel(logging.DEBUG)
        
        # Limpar handlers existentes
        logger.handlers.clear()
        
        # Formato
        formato = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler console
        console = logging.StreamHandler(sys.stdout)
        console.setLevel(logging.INFO)
        console.setFormatter(formato)
        logger.addHandler(console)
        
        # Handler arquivo (log da execução)
        log_file = self.logs_dir / f"{self.timestamp_str}_execucao.log"
        arquivo = RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        arquivo.setLevel(logging.DEBUG)
        arquivo.setFormatter(formato)
        logger.addHandler(arquivo)
        
        return logger
    
    def _log_premissas(self):
        """
        Loga e salva todas as premissas da análise.
        Cria um snapshot JSON das premissas usadas.
        """
        self.logger.info("="*70)
        self.logger.info(f"  {self.NOME.upper()} v{self.VERSAO}")
        self.logger.info(f"  {self.DESCRICAO}")
        self.logger.info("="*70)
        
        # Informações da execução
        info_execucao = {
            "analise": self.NOME,
            "versao": self.VERSAO,
            "descricao": self.DESCRICAO,
            "timestamp": self.timestamp.isoformat(),
            "config_path": str(self.config_path),
            "config": self.config
        }
        
        # Log das premissas
        self.logger.info("PREMISSAS:")
        
        if 'fontes' in self.config:
            self.logger.info("  Fontes de dados:")
            for fonte in self.config['fontes']:
                self.logger.info(f"    - {fonte.get('nome', 'N/A')}: {fonte.get('descricao', '')}")
                if 'url' in fonte:
                    self.logger.info(f"      URL: {fonte['url']}")
                if 'arquivo' in fonte:
                    self.logger.info(f"      Arquivo: {fonte['arquivo']}")
        
        if 'filtros' in self.config:
            self.logger.info("  Filtros aplicados:")
            for filtro, valor in self.config['filtros'].items():
                self.logger.info(f"    - {filtro}: {valor}")
        
        if 'parametros' in self.config:
            self.logger.info("  Parâmetros:")
            for param, valor in self.config['parametros'].items():
                self.logger.info(f"    - {param}: {valor}")
        
        # Salvar snapshot JSON
        snapshot_path = self.logs_dir / f"{self.timestamp_str}_premissas.json"
        with open(snapshot_path, 'w', encoding='utf-8') as f:
            json.dump(info_execucao, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.debug(f"Premissas salvas em: {snapshot_path}")
    
    def _log_resultado(self, nome: str, valor: Any):
        """
        Registra um resultado da análise.
        
        Args:
            nome: Nome do resultado
            valor: Valor do resultado
        """
        self.resultados[nome] = valor
        
        if isinstance(valor, pd.DataFrame):
            self.logger.info(f"  {nome}: DataFrame com {len(valor)} registros")
        elif isinstance(valor, (int, float)):
            self.logger.info(f"  {nome}: {valor:,.2f}")
        else:
            self.logger.info(f"  {nome}: {valor}")
    
    def salvar_dados(self, df: pd.DataFrame, nome: str, 
                     formatos: List[str] = None) -> Dict[str, Path]:
        """
        Salva DataFrame em múltiplos formatos.
        
        Args:
            df: DataFrame a salvar
            nome: Nome base do arquivo
            formatos: Lista de formatos ('parquet', 'xlsx', 'csv')
            
        Returns:
            Dicionário com paths salvos por formato
        """
        formatos = formatos or self.config.get('outputs', {}).get('formatos_dados', ['parquet'])
        paths = {}
        
        for fmt in formatos:
            path = self.data_dir / f"{nome}.{fmt}"
            
            try:
                if fmt == 'parquet':
                    df.to_parquet(path, index=False)
                elif fmt == 'xlsx':
                    df.to_excel(path, index=False)
                elif fmt == 'csv':
                    df.to_csv(path, index=False, encoding='utf-8-sig')
                
                paths[fmt] = path
                self.logger.debug(f"Dados salvos: {path}")
            except Exception as e:
                self.logger.warning(f"Erro ao salvar {fmt}: {e}")
        
        return paths
    
    def salvar_grafico(self, fig, nome: str, **kwargs) -> Path:
        """
        Salva figura matplotlib/plotly.
        
        Args:
            fig: Figura a salvar
            nome: Nome do arquivo (sem extensão)
            **kwargs: Argumentos adicionais para savefig
            
        Returns:
            Path do arquivo salvo
        """
        config_output = self.config.get('outputs', {})
        formato = config_output.get('formato_graficos', 'png')
        dpi = config_output.get('dpi', 150)
        
        path = self.charts_dir / f"{nome}.{formato}"
        
        # Matplotlib
        if hasattr(fig, 'savefig'):
            fig.savefig(path, dpi=dpi, bbox_inches='tight', **kwargs)
        # Plotly
        elif hasattr(fig, 'write_image'):
            fig.write_image(path, scale=2, **kwargs)
        
        self.logger.debug(f"Gráfico salvo: {path}")
        return path
    
    @abstractmethod
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise principal.
        
        Este método deve ser implementado por cada análise.
        Deve retornar um dicionário com os resultados.
        
        Returns:
            Dicionário com resultados da análise
        """
        pass
    
    def run(self) -> Dict[str, Any]:
        """
        Executa a análise com logging completo.
        
        Este é o ponto de entrada principal para executar uma análise.
        
        Returns:
            Dicionário com resultados da análise
        """
        try:
            # Log inicial
            self._log_premissas()
            
            self.logger.info("")
            self.logger.info("INICIANDO ANÁLISE...")
            self.logger.info("-"*70)
            
            inicio = datetime.now()
            
            # Executar análise
            self.resultados = self.executar()
            
            fim = datetime.now()
            duracao = (fim - inicio).total_seconds()
            
            # Log final
            self.logger.info("-"*70)
            self.logger.info("ANÁLISE CONCLUÍDA!")
            self.logger.info(f"  Duração: {duracao:.1f} segundos")
            self.logger.info(f"  Outputs: {self.output_dir}")
            self.logger.info("="*70)
            
            return self.resultados
            
        except Exception as e:
            self.logger.error(f"ERRO NA ANÁLISE: {e}", exc_info=True)
            raise
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}('{self.NOME}' v{self.VERSAO})>"

