# -*- coding: utf-8 -*-
"""
PJM Provider
============

Provedor de dados do PJM Interconnection.
https://dataminer2.pjm.com/

Dados disponíveis:
- Preços LMP (nodais e zonais)
- Geração por fonte
- Demanda real e previsão
- Reservas e regulação
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class PJMProvider(BaseProvider):
    """
    Provedor de dados do PJM Interconnection.
    
    PJM é o maior mercado de energia dos EUA, cobrindo 13 estados
    e o Distrito de Columbia.
    """
    
    PROVIDER_NAME = "pjm"
    
    # Configuração específica do PJM
    BASE_URL = "https://api.pjm.com/api/v1/"
    DATAMINER_URL = "https://dataminer2.pjm.com/feed/"
    
    # Zonas de preço do PJM
    PRICING_ZONES = [
        "PJM-RTO", "AECO", "AEP", "AP", "ATSI", "BGE", "COMED",
        "DAY", "DEOK", "DOM", "DPL", "DUQ", "EKPC", "JCPL",
        "METED", "PECO", "PENELEC", "PEPCO", "PPL", "PSEG", "RECO"
    ]
    
    def __init__(self, config=None):
        super().__init__(config)
        # PJM DataMiner usa URL diferente
        self.dataminer_url = self.DATAMINER_URL
    
    def fetch_prices(
        self,
        region: str = "PJM-RTO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        price_type: str = "lmp",
        market: str = "rt",  # 'rt' = real-time, 'da' = day-ahead
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do PJM.
        
        Args:
            region: Zona de preço (default: 'PJM-RTO' para todo o sistema)
            start_date: Data inicial
            end_date: Data final (default: hoje)
            price_type: Tipo de preço ('lmp', 'mcp')
            market: Mercado ('rt' = real-time, 'da' = day-ahead)
            
        Returns:
            DataFrame com preços
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        # Endpoint depende do mercado
        if market.lower() == "rt":
            endpoint = "rt_hrl_lmps"
        else:
            endpoint = "da_hrl_lmps"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "fields": "datetime_beginning_ept,datetime_beginning_utc,pnode_id,pnode_name,voltage,equipment,type,zone,system_energy_price_lmp,total_lmp_lmp,congestion_price_lmp,marginal_loss_price_lmp",
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        # Filtrar por zona se especificado
        if region and region != "PJM-RTO":
            params["zone"] = region
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df = self._standardize_price_columns(df)
                df["region"] = region
                df["market"] = market
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning(f"Sem dados de preço para {region}")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços PJM: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "PJM-RTO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do PJM.
        
        Args:
            region: Região (geralmente 'PJM-RTO')
            start_date: Data inicial
            end_date: Data final
            fuel_type: Tipo de combustível (opcional)
            
        Returns:
            DataFrame com geração
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        endpoint = "gen_by_fuel"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        if fuel_type:
            params["fuel_type"] = fuel_type.upper()
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df = self._standardize_generation_columns(df)
                df["region"] = region
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning("Sem dados de geração PJM")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar geração PJM: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "PJM-RTO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        demand_type: str = "actual",  # 'actual' ou 'forecast'
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do PJM.
        
        Args:
            region: Região
            start_date: Data inicial
            end_date: Data final
            demand_type: 'actual' para demanda real, 'forecast' para previsão
            
        Returns:
            DataFrame com demanda
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        # Endpoint depende do tipo
        if demand_type == "forecast":
            endpoint = "load_frcstd_7_day"
        else:
            endpoint = "inst_load"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df = self._standardize_demand_columns(df)
                df["region"] = region
                df["demand_type"] = demand_type
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning("Sem dados de demanda PJM")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda PJM: {e}")
            return pd.DataFrame()
    
    def fetch_wind_solar(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        source_type: str = "wind",  # 'wind' ou 'solar'
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração eólica ou solar.
        
        Args:
            start_date: Data inicial
            end_date: Data final
            source_type: 'wind' ou 'solar'
            
        Returns:
            DataFrame com geração renovável
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        endpoint = f"hrl_{source_type}_gen"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df["source_type"] = source_type
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning(f"Sem dados de {source_type} PJM")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar {source_type} PJM: {e}")
            return pd.DataFrame()
    
    def _standardize_price_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza colunas de preço."""
        column_mapping = {
            "datetime_beginning_ept": "datetime_local",
            "datetime_beginning_utc": "datetime_utc",
            "total_lmp_lmp": "lmp",
            "system_energy_price_lmp": "energy_price",
            "congestion_price_lmp": "congestion_price",
            "marginal_loss_price_lmp": "loss_price",
            "pnode_name": "node_name",
            "pnode_id": "node_id"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        for col in ["datetime_local", "datetime_utc"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        return df
    
    def _standardize_generation_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza colunas de geração."""
        column_mapping = {
            "datetime_beginning_ept": "datetime_local",
            "datetime_beginning_utc": "datetime_utc",
            "fuel_type": "fuel_type",
            "mw": "generation_mw",
            "percentage": "generation_pct"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        for col in ["datetime_local", "datetime_utc"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        return df
    
    def _standardize_demand_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza colunas de demanda."""
        column_mapping = {
            "datetime_beginning_ept": "datetime_local",
            "datetime_beginning_utc": "datetime_utc",
            "instantaneous_load": "demand_mw",
            "load": "demand_mw",
            "area": "zone"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        for col in ["datetime_local", "datetime_utc"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        return df
    
    def test_connection(self) -> bool:
        """Testa conexão com a API PJM."""
        try:
            url = f"{self.dataminer_url}inst_load"
            params = {"startRow": 1, "rowCount": 1}
            response = self.session.get(url, params=params, timeout=10)
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão PJM falhou: {e}")
            return False

"""
PJM Provider
============

Provedor de dados do PJM Interconnection.
https://dataminer2.pjm.com/

Dados disponíveis:
- Preços LMP (nodais e zonais)
- Geração por fonte
- Demanda real e previsão
- Reservas e regulação
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class PJMProvider(BaseProvider):
    """
    Provedor de dados do PJM Interconnection.
    
    PJM é o maior mercado de energia dos EUA, cobrindo 13 estados
    e o Distrito de Columbia.
    """
    
    PROVIDER_NAME = "pjm"
    
    # Configuração específica do PJM
    BASE_URL = "https://api.pjm.com/api/v1/"
    DATAMINER_URL = "https://dataminer2.pjm.com/feed/"
    
    # Zonas de preço do PJM
    PRICING_ZONES = [
        "PJM-RTO", "AECO", "AEP", "AP", "ATSI", "BGE", "COMED",
        "DAY", "DEOK", "DOM", "DPL", "DUQ", "EKPC", "JCPL",
        "METED", "PECO", "PENELEC", "PEPCO", "PPL", "PSEG", "RECO"
    ]
    
    def __init__(self, config=None):
        super().__init__(config)
        # PJM DataMiner usa URL diferente
        self.dataminer_url = self.DATAMINER_URL
    
    def fetch_prices(
        self,
        region: str = "PJM-RTO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        price_type: str = "lmp",
        market: str = "rt",  # 'rt' = real-time, 'da' = day-ahead
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do PJM.
        
        Args:
            region: Zona de preço (default: 'PJM-RTO' para todo o sistema)
            start_date: Data inicial
            end_date: Data final (default: hoje)
            price_type: Tipo de preço ('lmp', 'mcp')
            market: Mercado ('rt' = real-time, 'da' = day-ahead)
            
        Returns:
            DataFrame com preços
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        # Endpoint depende do mercado
        if market.lower() == "rt":
            endpoint = "rt_hrl_lmps"
        else:
            endpoint = "da_hrl_lmps"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "fields": "datetime_beginning_ept,datetime_beginning_utc,pnode_id,pnode_name,voltage,equipment,type,zone,system_energy_price_lmp,total_lmp_lmp,congestion_price_lmp,marginal_loss_price_lmp",
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        # Filtrar por zona se especificado
        if region and region != "PJM-RTO":
            params["zone"] = region
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df = self._standardize_price_columns(df)
                df["region"] = region
                df["market"] = market
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning(f"Sem dados de preço para {region}")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços PJM: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "PJM-RTO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do PJM.
        
        Args:
            region: Região (geralmente 'PJM-RTO')
            start_date: Data inicial
            end_date: Data final
            fuel_type: Tipo de combustível (opcional)
            
        Returns:
            DataFrame com geração
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        endpoint = "gen_by_fuel"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        if fuel_type:
            params["fuel_type"] = fuel_type.upper()
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df = self._standardize_generation_columns(df)
                df["region"] = region
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning("Sem dados de geração PJM")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar geração PJM: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "PJM-RTO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        demand_type: str = "actual",  # 'actual' ou 'forecast'
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do PJM.
        
        Args:
            region: Região
            start_date: Data inicial
            end_date: Data final
            demand_type: 'actual' para demanda real, 'forecast' para previsão
            
        Returns:
            DataFrame com demanda
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        # Endpoint depende do tipo
        if demand_type == "forecast":
            endpoint = "load_frcstd_7_day"
        else:
            endpoint = "inst_load"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df = self._standardize_demand_columns(df)
                df["region"] = region
                df["demand_type"] = demand_type
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning("Sem dados de demanda PJM")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda PJM: {e}")
            return pd.DataFrame()
    
    def fetch_wind_solar(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        source_type: str = "wind",  # 'wind' ou 'solar'
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração eólica ou solar.
        
        Args:
            start_date: Data inicial
            end_date: Data final
            source_type: 'wind' ou 'solar'
            
        Returns:
            DataFrame com geração renovável
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        start_str = pd.to_datetime(start_date).strftime("%m/%d/%Y")
        end_str = pd.to_datetime(end_date).strftime("%m/%d/%Y")
        
        endpoint = f"hrl_{source_type}_gen"
        
        params = {
            "startRow": 1,
            "isActiveMetadata": True,
            "datetime_beginning_ept": f"{start_str} 00:00:00to{end_str} 23:59:59"
        }
        
        try:
            url = f"{self.dataminer_url}{endpoint}"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df["source_type"] = source_type
                df["provider"] = self.PROVIDER_NAME
                return df
            
            self.logger.warning(f"Sem dados de {source_type} PJM")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar {source_type} PJM: {e}")
            return pd.DataFrame()
    
    def _standardize_price_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza colunas de preço."""
        column_mapping = {
            "datetime_beginning_ept": "datetime_local",
            "datetime_beginning_utc": "datetime_utc",
            "total_lmp_lmp": "lmp",
            "system_energy_price_lmp": "energy_price",
            "congestion_price_lmp": "congestion_price",
            "marginal_loss_price_lmp": "loss_price",
            "pnode_name": "node_name",
            "pnode_id": "node_id"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        for col in ["datetime_local", "datetime_utc"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        return df
    
    def _standardize_generation_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza colunas de geração."""
        column_mapping = {
            "datetime_beginning_ept": "datetime_local",
            "datetime_beginning_utc": "datetime_utc",
            "fuel_type": "fuel_type",
            "mw": "generation_mw",
            "percentage": "generation_pct"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        for col in ["datetime_local", "datetime_utc"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        return df
    
    def _standardize_demand_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza colunas de demanda."""
        column_mapping = {
            "datetime_beginning_ept": "datetime_local",
            "datetime_beginning_utc": "datetime_utc",
            "instantaneous_load": "demand_mw",
            "load": "demand_mw",
            "area": "zone"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        for col in ["datetime_local", "datetime_utc"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        return df
    
    def test_connection(self) -> bool:
        """Testa conexão com a API PJM."""
        try:
            url = f"{self.dataminer_url}inst_load"
            params = {"startRow": 1, "rowCount": 1}
            response = self.session.get(url, params=params, timeout=10)
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão PJM falhou: {e}")
            return False

