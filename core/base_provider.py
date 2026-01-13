# -*- coding: utf-8 -*-
"""
Base Provider Module
====================

Classe base abstrata para todos os provedores de dados.
"""

import os
import time
import requests
from abc import ABC, abstractmethod
from datetime import datetime, date
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from .logger import get_logger
from .config_loader import ConfigLoader


class BaseProvider(ABC):
    """
    Classe base abstrata para provedores de dados.
    
    Todos os provedores (EIA, PJM, ERCOT, etc.) devem herdar desta classe
    e implementar os métodos abstratos.
    """
    
    # Nome do provedor (deve ser sobrescrito nas subclasses)
    PROVIDER_NAME: str = "base"
    
    def __init__(self, config: ConfigLoader = None):
        """
        Inicializa o provedor.
        
        Args:
            config: Instância do ConfigLoader (opcional)
        """
        self.config = config or ConfigLoader()
        self.logger = get_logger(f"provider.{self.PROVIDER_NAME}")
        
        # Carregar configurações específicas do provedor
        self.provider_config = self.config.get_provider_config(self.PROVIDER_NAME) or {}
        
        # Configurações comuns
        self.base_url = self.provider_config.get("base_url", "")
        self.api_key = self.provider_config.get("api_key", "")
        self.timeout = self.provider_config.get("timeout", 60)
        
        # Session para requests
        self._session = None
    
    @property
    def session(self) -> requests.Session:
        """Retorna sessão HTTP reutilizável."""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(self._get_default_headers())
        return self._session
    
    def _get_default_headers(self) -> Dict[str, str]:
        """
        Retorna headers padrão para requisições.
        Pode ser sobrescrito nas subclasses.
        """
        return {
            "User-Agent": "US-Power-Sector-Data-System/1.0",
            "Accept": "application/json"
        }
    
    def _make_request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Dict = None,
        data: Dict = None,
        headers: Dict = None,
        retries: int = 3,
        retry_delay: float = 1.0
    ) -> requests.Response:
        """
        Faz uma requisição HTTP com retry automático.
        
        Args:
            endpoint: Endpoint da API (será concatenado com base_url)
            method: Método HTTP (GET, POST, etc.)
            params: Parâmetros de query string
            data: Dados para POST/PUT
            headers: Headers adicionais
            retries: Número de tentativas
            retry_delay: Delay entre tentativas (segundos)
            
        Returns:
            Response da requisição
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        for attempt in range(retries):
            try:
                self.logger.debug(f"Request [{attempt + 1}/{retries}]: {method} {url}")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    json=data,
                    headers=headers,
                    timeout=self.timeout
                )
                
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Tentativa {attempt + 1} falhou: {e}")
                
                if attempt < retries - 1:
                    time.sleep(retry_delay * (attempt + 1))
                else:
                    self.logger.error(f"Todas as tentativas falharam para {url}")
                    raise
    
    def _get_data_path(self, region: str = None, theme: str = None, raw: bool = True) -> Path:
        """
        Retorna o caminho para salvar/carregar dados.
        
        Args:
            region: Nome da região (pjm, ercot, etc.)
            theme: Nome do tema (prices, generation, etc.)
            raw: Se True, usa diretório raw; se False, usa processed
            
        Returns:
            Path para o diretório de dados
        """
        base_dir = self.config.get("diretorios.data_raw" if raw else "diretorios.data_processed")
        
        # Construir caminho baseado na estrutura região/tema
        parts = [base_dir]
        if region:
            parts.append(region)
        if theme:
            parts.append(theme)
        
        path = Path(*parts)
        path.mkdir(parents=True, exist_ok=True)
        
        return path
    
    def save_data(
        self,
        df: pd.DataFrame,
        filename: str,
        region: str = None,
        theme: str = None,
        raw: bool = True,
        formato: str = "parquet"
    ) -> Path:
        """
        Salva DataFrame em arquivo.
        
        Args:
            df: DataFrame a salvar
            filename: Nome do arquivo (sem extensão)
            region: Nome da região
            theme: Nome do tema
            raw: Se True, salva em raw; se False, em processed
            formato: Formato do arquivo (parquet, csv, xlsx)
            
        Returns:
            Path do arquivo salvo
        """
        path = self._get_data_path(region, theme, raw)
        
        # Adicionar timestamp ao nome se for raw
        if raw:
            timestamp = datetime.now().strftime("%Y%m%d")
            filename = f"{filename}_{timestamp}"
        
        filepath = path / f"{filename}.{formato}"
        
        if formato == "parquet":
            df.to_parquet(filepath, index=False)
        elif formato == "csv":
            df.to_csv(filepath, index=False, encoding='utf-8')
        elif formato == "xlsx":
            df.to_excel(filepath, index=False)
        else:
            raise ValueError(f"Formato não suportado: {formato}")
        
        self.logger.info(f"Dados salvos: {filepath}")
        return filepath
    
    def load_data(
        self,
        filename: str,
        region: str = None,
        theme: str = None,
        raw: bool = False
    ) -> Optional[pd.DataFrame]:
        """
        Carrega DataFrame de arquivo.
        
        Args:
            filename: Nome do arquivo (com ou sem extensão)
            region: Nome da região
            theme: Nome do tema
            raw: Se True, carrega de raw; se False, de processed
            
        Returns:
            DataFrame ou None se não encontrado
        """
        path = self._get_data_path(region, theme, raw)
        
        # Tentar diferentes extensões
        for ext in ["parquet", "csv", "xlsx"]:
            filepath = path / f"{filename}.{ext}" if "." not in filename else path / filename
            
            if filepath.exists():
                if filepath.suffix == ".parquet":
                    return pd.read_parquet(filepath)
                elif filepath.suffix == ".csv":
                    return pd.read_csv(filepath)
                elif filepath.suffix == ".xlsx":
                    return pd.read_excel(filepath)
        
        self.logger.warning(f"Arquivo não encontrado: {filename} em {path}")
        return None
    
    # ================================================================
    # MÉTODOS ABSTRATOS - Devem ser implementados nas subclasses
    # ================================================================
    
    @abstractmethod
    def fetch_prices(
        self,
        region: str,
        start_date: Union[str, date],
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços de energia.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final (default: hoje)
            **kwargs: Parâmetros adicionais específicos do provedor
            
        Returns:
            DataFrame com preços
        """
        pass
    
    @abstractmethod
    def fetch_generation(
        self,
        region: str,
        start_date: Union[str, date],
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração de energia.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final (default: hoje)
            fuel_type: Tipo de combustível/fonte (opcional)
            **kwargs: Parâmetros adicionais
            
        Returns:
            DataFrame com geração
        """
        pass
    
    @abstractmethod
    def fetch_demand(
        self,
        region: str,
        start_date: Union[str, date],
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda/carga.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final (default: hoje)
            **kwargs: Parâmetros adicionais
            
        Returns:
            DataFrame com demanda
        """
        pass
    
    def test_connection(self) -> bool:
        """
        Testa conectividade com a API do provedor.
        
        Returns:
            True se conexão OK, False caso contrário
        """
        try:
            # Implementação padrão - subclasses podem sobrescrever
            response = self.session.get(self.base_url, timeout=10)
            return response.status_code < 500
        except Exception as e:
            self.logger.error(f"Teste de conexão falhou: {e}")
            return False
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(provider={self.PROVIDER_NAME})>"

"""
Base Provider Module
====================

Classe base abstrata para todos os provedores de dados.
"""

import os
import time
import requests
from abc import ABC, abstractmethod
from datetime import datetime, date
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from .logger import get_logger
from .config_loader import ConfigLoader


class BaseProvider(ABC):
    """
    Classe base abstrata para provedores de dados.
    
    Todos os provedores (EIA, PJM, ERCOT, etc.) devem herdar desta classe
    e implementar os métodos abstratos.
    """
    
    # Nome do provedor (deve ser sobrescrito nas subclasses)
    PROVIDER_NAME: str = "base"
    
    def __init__(self, config: ConfigLoader = None):
        """
        Inicializa o provedor.
        
        Args:
            config: Instância do ConfigLoader (opcional)
        """
        self.config = config or ConfigLoader()
        self.logger = get_logger(f"provider.{self.PROVIDER_NAME}")
        
        # Carregar configurações específicas do provedor
        self.provider_config = self.config.get_provider_config(self.PROVIDER_NAME) or {}
        
        # Configurações comuns
        self.base_url = self.provider_config.get("base_url", "")
        self.api_key = self.provider_config.get("api_key", "")
        self.timeout = self.provider_config.get("timeout", 60)
        
        # Session para requests
        self._session = None
    
    @property
    def session(self) -> requests.Session:
        """Retorna sessão HTTP reutilizável."""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(self._get_default_headers())
        return self._session
    
    def _get_default_headers(self) -> Dict[str, str]:
        """
        Retorna headers padrão para requisições.
        Pode ser sobrescrito nas subclasses.
        """
        return {
            "User-Agent": "US-Power-Sector-Data-System/1.0",
            "Accept": "application/json"
        }
    
    def _make_request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Dict = None,
        data: Dict = None,
        headers: Dict = None,
        retries: int = 3,
        retry_delay: float = 1.0
    ) -> requests.Response:
        """
        Faz uma requisição HTTP com retry automático.
        
        Args:
            endpoint: Endpoint da API (será concatenado com base_url)
            method: Método HTTP (GET, POST, etc.)
            params: Parâmetros de query string
            data: Dados para POST/PUT
            headers: Headers adicionais
            retries: Número de tentativas
            retry_delay: Delay entre tentativas (segundos)
            
        Returns:
            Response da requisição
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        for attempt in range(retries):
            try:
                self.logger.debug(f"Request [{attempt + 1}/{retries}]: {method} {url}")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    json=data,
                    headers=headers,
                    timeout=self.timeout
                )
                
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Tentativa {attempt + 1} falhou: {e}")
                
                if attempt < retries - 1:
                    time.sleep(retry_delay * (attempt + 1))
                else:
                    self.logger.error(f"Todas as tentativas falharam para {url}")
                    raise
    
    def _get_data_path(self, region: str = None, theme: str = None, raw: bool = True) -> Path:
        """
        Retorna o caminho para salvar/carregar dados.
        
        Args:
            region: Nome da região (pjm, ercot, etc.)
            theme: Nome do tema (prices, generation, etc.)
            raw: Se True, usa diretório raw; se False, usa processed
            
        Returns:
            Path para o diretório de dados
        """
        base_dir = self.config.get("diretorios.data_raw" if raw else "diretorios.data_processed")
        
        # Construir caminho baseado na estrutura região/tema
        parts = [base_dir]
        if region:
            parts.append(region)
        if theme:
            parts.append(theme)
        
        path = Path(*parts)
        path.mkdir(parents=True, exist_ok=True)
        
        return path
    
    def save_data(
        self,
        df: pd.DataFrame,
        filename: str,
        region: str = None,
        theme: str = None,
        raw: bool = True,
        formato: str = "parquet"
    ) -> Path:
        """
        Salva DataFrame em arquivo.
        
        Args:
            df: DataFrame a salvar
            filename: Nome do arquivo (sem extensão)
            region: Nome da região
            theme: Nome do tema
            raw: Se True, salva em raw; se False, em processed
            formato: Formato do arquivo (parquet, csv, xlsx)
            
        Returns:
            Path do arquivo salvo
        """
        path = self._get_data_path(region, theme, raw)
        
        # Adicionar timestamp ao nome se for raw
        if raw:
            timestamp = datetime.now().strftime("%Y%m%d")
            filename = f"{filename}_{timestamp}"
        
        filepath = path / f"{filename}.{formato}"
        
        if formato == "parquet":
            df.to_parquet(filepath, index=False)
        elif formato == "csv":
            df.to_csv(filepath, index=False, encoding='utf-8')
        elif formato == "xlsx":
            df.to_excel(filepath, index=False)
        else:
            raise ValueError(f"Formato não suportado: {formato}")
        
        self.logger.info(f"Dados salvos: {filepath}")
        return filepath
    
    def load_data(
        self,
        filename: str,
        region: str = None,
        theme: str = None,
        raw: bool = False
    ) -> Optional[pd.DataFrame]:
        """
        Carrega DataFrame de arquivo.
        
        Args:
            filename: Nome do arquivo (com ou sem extensão)
            region: Nome da região
            theme: Nome do tema
            raw: Se True, carrega de raw; se False, de processed
            
        Returns:
            DataFrame ou None se não encontrado
        """
        path = self._get_data_path(region, theme, raw)
        
        # Tentar diferentes extensões
        for ext in ["parquet", "csv", "xlsx"]:
            filepath = path / f"{filename}.{ext}" if "." not in filename else path / filename
            
            if filepath.exists():
                if filepath.suffix == ".parquet":
                    return pd.read_parquet(filepath)
                elif filepath.suffix == ".csv":
                    return pd.read_csv(filepath)
                elif filepath.suffix == ".xlsx":
                    return pd.read_excel(filepath)
        
        self.logger.warning(f"Arquivo não encontrado: {filename} em {path}")
        return None
    
    # ================================================================
    # MÉTODOS ABSTRATOS - Devem ser implementados nas subclasses
    # ================================================================
    
    @abstractmethod
    def fetch_prices(
        self,
        region: str,
        start_date: Union[str, date],
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços de energia.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final (default: hoje)
            **kwargs: Parâmetros adicionais específicos do provedor
            
        Returns:
            DataFrame com preços
        """
        pass
    
    @abstractmethod
    def fetch_generation(
        self,
        region: str,
        start_date: Union[str, date],
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração de energia.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final (default: hoje)
            fuel_type: Tipo de combustível/fonte (opcional)
            **kwargs: Parâmetros adicionais
            
        Returns:
            DataFrame com geração
        """
        pass
    
    @abstractmethod
    def fetch_demand(
        self,
        region: str,
        start_date: Union[str, date],
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda/carga.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final (default: hoje)
            **kwargs: Parâmetros adicionais
            
        Returns:
            DataFrame com demanda
        """
        pass
    
    def test_connection(self) -> bool:
        """
        Testa conectividade com a API do provedor.
        
        Returns:
            True se conexão OK, False caso contrário
        """
        try:
            # Implementação padrão - subclasses podem sobrescrever
            response = self.session.get(self.base_url, timeout=10)
            return response.status_code < 500
        except Exception as e:
            self.logger.error(f"Teste de conexão falhou: {e}")
            return False
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(provider={self.PROVIDER_NAME})>"

