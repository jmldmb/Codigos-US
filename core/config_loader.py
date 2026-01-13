# -*- coding: utf-8 -*-
"""
Config Loader Module
====================

Carregamento e gerenciamento de configurações do sistema.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional


class ConfigLoader:
    """Gerenciador de configurações do sistema."""
    
    _instance = None
    _config = None
    
    def __new__(cls, config_path: str = None):
        """Implementação Singleton para garantir uma única instância."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, config_path: str = None):
        """
        Inicializa o carregador de configurações.
        
        Args:
            config_path: Caminho para o arquivo de configuração YAML
        """
        if self._config is None and config_path:
            self.load(config_path)
    
    def load(self, config_path: str) -> Dict[str, Any]:
        """
        Carrega configurações de um arquivo YAML.
        
        Args:
            config_path: Caminho para o arquivo YAML
            
        Returns:
            Dicionário com as configurações
        """
        config_file = Path(config_path)
        
        if not config_file.exists():
            raise FileNotFoundError(f"Arquivo de configuração não encontrado: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
        
        # Substituir variáveis de ambiente
        self._config = self._resolve_env_vars(self._config)
        
        return self._config
    
    def _resolve_env_vars(self, obj: Any) -> Any:
        """
        Resolve variáveis de ambiente em strings do tipo ${VAR_NAME}.
        
        Args:
            obj: Objeto a processar (dict, list, str, etc.)
            
        Returns:
            Objeto com variáveis de ambiente resolvidas
        """
        if isinstance(obj, dict):
            return {k: self._resolve_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._resolve_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            if obj.startswith("${") and obj.endswith("}"):
                env_var = obj[2:-1]
                return os.environ.get(env_var, obj)
            return obj
        return obj
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Obtém um valor de configuração usando notação de ponto.
        
        Args:
            key: Chave no formato "secao.subsecao.chave"
            default: Valor padrão se a chave não existir
            
        Returns:
            Valor da configuração ou default
            
        Example:
            >>> config.get("regioes.pjm.timezone")
            "America/New_York"
        """
        if self._config is None:
            return default
            
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_provider_config(self, provider: str) -> Optional[Dict[str, Any]]:
        """
        Obtém configuração de um provedor específico.
        
        Args:
            provider: Nome do provedor (eia, noaa, etc.)
            
        Returns:
            Configurações do provedor ou None
        """
        return self.get(f"provedores.{provider}")
    
    def get_region_config(self, region: str) -> Optional[Dict[str, Any]]:
        """
        Obtém configuração de uma região específica.
        
        Args:
            region: Nome da região (pjm, ercot, etc.)
            
        Returns:
            Configurações da região ou None
        """
        return self.get(f"regioes.{region}")
    
    def get_theme_config(self, theme: str) -> Optional[Dict[str, Any]]:
        """
        Obtém configuração de um tema específico.
        
        Args:
            theme: Nome do tema (prices, generation, etc.)
            
        Returns:
            Configurações do tema ou None
        """
        return self.get(f"temas.{theme}")
    
    def list_enabled_regions(self) -> list:
        """Retorna lista de regiões habilitadas."""
        regions = self.get("regioes", {})
        return [r for r, cfg in regions.items() if cfg.get("habilitado", False)]
    
    def list_enabled_providers(self) -> list:
        """Retorna lista de provedores habilitados."""
        providers = self.get("provedores", {})
        return [p for p, cfg in providers.items() if cfg.get("habilitado", False)]
    
    @property
    def config(self) -> Dict[str, Any]:
        """Retorna o dicionário completo de configurações."""
        return self._config or {}

"""
Config Loader Module
====================

Carregamento e gerenciamento de configurações do sistema.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional


class ConfigLoader:
    """Gerenciador de configurações do sistema."""
    
    _instance = None
    _config = None
    
    def __new__(cls, config_path: str = None):
        """Implementação Singleton para garantir uma única instância."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, config_path: str = None):
        """
        Inicializa o carregador de configurações.
        
        Args:
            config_path: Caminho para o arquivo de configuração YAML
        """
        if self._config is None and config_path:
            self.load(config_path)
    
    def load(self, config_path: str) -> Dict[str, Any]:
        """
        Carrega configurações de um arquivo YAML.
        
        Args:
            config_path: Caminho para o arquivo YAML
            
        Returns:
            Dicionário com as configurações
        """
        config_file = Path(config_path)
        
        if not config_file.exists():
            raise FileNotFoundError(f"Arquivo de configuração não encontrado: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
        
        # Substituir variáveis de ambiente
        self._config = self._resolve_env_vars(self._config)
        
        return self._config
    
    def _resolve_env_vars(self, obj: Any) -> Any:
        """
        Resolve variáveis de ambiente em strings do tipo ${VAR_NAME}.
        
        Args:
            obj: Objeto a processar (dict, list, str, etc.)
            
        Returns:
            Objeto com variáveis de ambiente resolvidas
        """
        if isinstance(obj, dict):
            return {k: self._resolve_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._resolve_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            if obj.startswith("${") and obj.endswith("}"):
                env_var = obj[2:-1]
                return os.environ.get(env_var, obj)
            return obj
        return obj
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Obtém um valor de configuração usando notação de ponto.
        
        Args:
            key: Chave no formato "secao.subsecao.chave"
            default: Valor padrão se a chave não existir
            
        Returns:
            Valor da configuração ou default
            
        Example:
            >>> config.get("regioes.pjm.timezone")
            "America/New_York"
        """
        if self._config is None:
            return default
            
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_provider_config(self, provider: str) -> Optional[Dict[str, Any]]:
        """
        Obtém configuração de um provedor específico.
        
        Args:
            provider: Nome do provedor (eia, noaa, etc.)
            
        Returns:
            Configurações do provedor ou None
        """
        return self.get(f"provedores.{provider}")
    
    def get_region_config(self, region: str) -> Optional[Dict[str, Any]]:
        """
        Obtém configuração de uma região específica.
        
        Args:
            region: Nome da região (pjm, ercot, etc.)
            
        Returns:
            Configurações da região ou None
        """
        return self.get(f"regioes.{region}")
    
    def get_theme_config(self, theme: str) -> Optional[Dict[str, Any]]:
        """
        Obtém configuração de um tema específico.
        
        Args:
            theme: Nome do tema (prices, generation, etc.)
            
        Returns:
            Configurações do tema ou None
        """
        return self.get(f"temas.{theme}")
    
    def list_enabled_regions(self) -> list:
        """Retorna lista de regiões habilitadas."""
        regions = self.get("regioes", {})
        return [r for r, cfg in regions.items() if cfg.get("habilitado", False)]
    
    def list_enabled_providers(self) -> list:
        """Retorna lista de provedores habilitados."""
        providers = self.get("provedores", {})
        return [p for p, cfg in providers.items() if cfg.get("habilitado", False)]
    
    @property
    def config(self) -> Dict[str, Any]:
        """Retorna o dicionário completo de configurações."""
        return self._config or {}

