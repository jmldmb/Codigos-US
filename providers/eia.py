# -*- coding: utf-8 -*-
"""
EIA Provider
============

Provedor de dados da U.S. Energy Information Administration.
https://www.eia.gov/opendata/

API v2 Documentation: https://www.eia.gov/opendata/documentation.php

Dados disponíveis:
- Geração por fonte e região (horária)
- Demanda por região (horária)
- Intercâmbio entre regiões (horária)
- Preços de eletricidade (mensal)
- Capacidade instalada (anual)
- Estoques de combustíveis
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class EIAProvider(BaseProvider):
    """
    Provedor de dados da EIA (Energy Information Administration).
    
    A EIA oferece dados agregados do setor elétrico americano,
    incluindo geração, demanda, preços e capacidade.
    
    Para obter API key: https://www.eia.gov/opendata/register.php
    """
    
    PROVIDER_NAME = "eia"
    
    # Mapeamento de regiões EIA para códigos (respondent)
    REGION_CODES = {
        "pjm": "PJM",
        "ercot": "ERCO",
        "caiso": "CISO",
        "miso": "MISO",
        "nyiso": "NYIS",
        "isone": "ISNE",
        "spp": "SWPP",
        "us": "US48",  # Continental US
        # Regiões adicionais
        "bpat": "BPAT",  # Bonneville Power
        "aeci": "AECI",  # Associated Electric Cooperative
        "avp": "AVA",    # Avista
        "nevp": "NEVP",  # Nevada Power
        "pace": "PACE",  # PacifiCorp East
        "pacw": "PACW",  # PacifiCorp West
        "psco": "PSCO",  # Public Service Colorado
        "wacm": "WACM",  # Western Area Power
    }
    
    # Mapeamento de tipos de combustível
    FUEL_TYPES = {
        "coal": "COL",
        "natural_gas": "NG",
        "nuclear": "NUC",
        "hydro": "WAT",
        "wind": "WND",
        "solar": "SUN",
        "petroleum": "PET",
        "other": "OTH",
        "all": "ALL"
    }
    
    # Endpoints principais da API v2
    ENDPOINTS = {
        "fuel_type_generation": "electricity/rto/fuel-type-data",
        "region_data": "electricity/rto/region-data",
        "interchange": "electricity/rto/interchange-data",
        "retail_sales": "electricity/retail-sales",
        "state_profiles": "electricity/state-electricity-profiles",
        "operating_data": "electricity/operating-generator-capacity",
        "natural_gas_storage": "natural-gas/stor/sum",
    }
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Headers específicos para API EIA."""
        headers = super()._get_default_headers()
        if self.api_key:
            headers["X-Api-Key"] = self.api_key
        return headers
    
    def _build_api_params(
        self, 
        facets: Dict = None, 
        frequency: str = "hourly",
        start: str = None,
        end: str = None,
        length: int = 5000,
        offset: int = 0,
        sort_column: str = "period",
        sort_direction: str = "desc"
    ) -> Dict:
        """
        Constrói parâmetros para a API EIA v2.
        """
        params = {
            "api_key": self.api_key,
            "frequency": frequency,
            "start": start,
            "end": end,
            "sort[0][column]": sort_column,
            "sort[0][direction]": sort_direction,
            "offset": offset,
            "length": length
        }
        
        # Adicionar facets
        if facets:
            for key, values in facets.items():
                if isinstance(values, list):
                    for i, v in enumerate(values):
                        params[f"facets[{key}][{i}]"] = v
                else:
                    params[f"facets[{key}][0]"] = values
        
        # Remover None values
        params = {k: v for k, v in params.items() if v is not None}
        
        return params
    
    def _fetch_data(
        self,
        endpoint: str,
        facets: Dict = None,
        frequency: str = "hourly",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        max_records: int = 5000
    ) -> pd.DataFrame:
        """
        Método genérico para buscar dados da API EIA.
        
        Args:
            endpoint: Endpoint da API
            facets: Filtros
            frequency: Frequência dos dados
            start_date: Data inicial
            end_date: Data final
            max_records: Máximo de registros
            
        Returns:
            DataFrame com os dados
        """
        if end_date is None:
            end_date = date.today()
        if start_date is None:
            start_date = end_date - timedelta(days=7)
        
        # Formatar datas
        if frequency == "hourly":
            start_str = pd.to_datetime(start_date).strftime("%Y-%m-%dT00")
            end_str = pd.to_datetime(end_date).strftime("%Y-%m-%dT23")
        else:
            start_str = pd.to_datetime(start_date).strftime("%Y-%m")
            end_str = pd.to_datetime(end_date).strftime("%Y-%m")
        
        params = self._build_api_params(
            facets=facets,
            frequency=frequency,
            start=start_str,
            end=end_str,
            length=max_records
        )
        
        url = f"{endpoint}/data"
        
        try:
            response = self._make_request(url, params=params)
            data = response.json()
            
            if "response" in data and "data" in data["response"]:
                df = pd.DataFrame(data["response"]["data"])
                
                # Log info
                total = data["response"].get("total", len(df))
                self.logger.info(f"EIA: {len(df)} registros obtidos (total disponível: {total})")
                
                return df
            
            self.logger.warning(f"Resposta vazia da EIA para {endpoint}")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar dados EIA ({endpoint}): {e}")
            return pd.DataFrame()
    
    # ================================================================
    # MÉTODOS PRINCIPAIS
    # ================================================================
    
    def fetch_generation(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração de energia por fonte.
        
        Args:
            region: Código da região (pjm, ercot, caiso, miso, nyiso, isone, spp, us)
            start_date: Data inicial
            end_date: Data final (default: hoje)
            fuel_type: Tipo de combustível (coal, natural_gas, nuclear, hydro, wind, solar, other)
            frequency: Frequência ('hourly', 'local-hourly')
            
        Returns:
            DataFrame com geração por fonte
            
        Colunas retornadas:
            - datetime: Timestamp
            - region_code: Código da região
            - region_name: Nome da região
            - fuel_type: Código do combustível
            - fuel_name: Nome do combustível
            - generation_mwh: Geração em MWh
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {"respondent": [region_code]}
        if fuel_type:
            fuel_code = self.FUEL_TYPES.get(fuel_type.lower(), fuel_type.upper())
            facets["fueltype"] = [fuel_code]
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["fuel_type_generation"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df = self._standardize_generation_columns(df)
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_demand(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda/carga.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final
            frequency: Frequência ('hourly', 'local-hourly')
            
        Returns:
            DataFrame com demanda
            
        Colunas retornadas:
            - datetime: Timestamp
            - region_code: Código da região  
            - region_name: Nome da região
            - demand_mw: Demanda em MW
            - type: D (demand), NG (net generation), TI (total interchange)
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {
            "respondent": [region_code],
            "type": ["D"]  # D = Demand
        }
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df = self._standardize_demand_columns(df)
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_prices(
        self,
        region: str = None,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        sector: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços de eletricidade (retail).
        
        Nota: EIA fornece preços de varejo mensais, não preços wholesale horários.
        Para preços LMP horários, use os provedores específicos dos ISOs.
        
        Args:
            region: Estado (ex: 'TX', 'CA', 'NY') ou None para todos
            start_date: Data inicial
            end_date: Data final
            sector: Setor ('RES' residencial, 'COM' comercial, 'IND' industrial, 'ALL' total)
            
        Returns:
            DataFrame com preços
        """
        facets = {}
        if region:
            facets["stateid"] = [region.upper()]
        if sector:
            facets["sectorid"] = [sector.upper()]
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["retail_sales"],
            facets=facets,
            frequency="monthly",
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_interchange(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de intercâmbio entre regiões.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final
            frequency: Frequência
            
        Returns:
            DataFrame com intercâmbio (positivo = exportação, negativo = importação)
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {"fromba": [region_code]}
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["interchange"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_net_generation(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração líquida (net generation).
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            DataFrame com geração líquida
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {
            "respondent": [region_code],
            "type": ["NG"]  # NG = Net Generation
        }
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_all_regions_demand(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly"
    ) -> pd.DataFrame:
        """
        Captura demanda de TODAS as regiões de uma vez.
        
        Útil para ter uma visão geral do sistema americano.
        """
        facets = {"type": ["D"]}  # Apenas demanda
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date,
            max_records=10000  # Mais registros para cobrir todas as regiões
        )
        
        if not df.empty:
            df = self._standardize_demand_columns(df)
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_all_fuel_mix(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly"
    ) -> pd.DataFrame:
        """
        Captura mix completo de combustíveis para uma região.
        
        Retorna dados de todas as fontes de geração.
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {"respondent": [region_code]}
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["fuel_type_generation"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date,
            max_records=10000
        )
        
        if not df.empty:
            df = self._standardize_generation_columns(df)
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_capacity(
        self,
        state: str = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de capacidade instalada.
        
        Args:
            state: Estado (ex: 'TX', 'CA') ou None para todos
            fuel_type: Tipo de combustível
            
        Returns:
            DataFrame com capacidade
        """
        facets = {}
        if state:
            facets["stateid"] = [state.upper()]
        
        df = self._fetch_data(
            endpoint=f"{self.ENDPOINTS['state_profiles']}/source-disposition",
            facets=facets,
            frequency="annual"
        )
        
        if not df.empty:
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    # ================================================================
    # MÉTODOS AUXILIARES
    # ================================================================
    
    def _standardize_generation_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza nomes de colunas de geração."""
        column_mapping = {
            "period": "datetime",
            "respondent": "region_code",
            "respondent-name": "region_name",
            "fueltype": "fuel_type",
            "type-name": "fuel_name",
            "value": "generation_mwh"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
        
        return df
    
    def _standardize_demand_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza nomes de colunas de demanda."""
        column_mapping = {
            "period": "datetime",
            "respondent": "region_code",
            "respondent-name": "region_name",
            "value": "demand_mw",
            "type": "data_type"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
        
        return df
    
    def list_available_regions(self) -> pd.DataFrame:
        """
        Lista todas as regiões/respondents disponíveis na API.
        """
        # Buscar sem filtro de região para ver todas
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets={"type": ["D"]},
            frequency="hourly",
            max_records=100
        )
        
        if not df.empty and "respondent" in df.columns:
            return df[["respondent", "respondent-name"]].drop_duplicates()
        
        return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com a API EIA."""
        try:
            test_url = f"{self.base_url.rstrip('/')}/{self.ENDPOINTS['fuel_type_generation']}/data"
            params = {"api_key": self.api_key, "length": 1}
            
            response = self.session.get(test_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "response" in data:
                    self.logger.info("Conexão EIA OK")
                    return True
            
            self.logger.warning(f"EIA retornou status {response.status_code}")
            return False
            
        except Exception as e:
            self.logger.error(f"Teste de conexão EIA falhou: {e}")
            return False
    
    def get_api_info(self) -> Dict:
        """
        Retorna informações sobre a API e endpoints disponíveis.
        """
        return {
            "provider": "U.S. Energy Information Administration",
            "api_version": "v2",
            "base_url": self.base_url,
            "registration": "https://www.eia.gov/opendata/register.php",
            "documentation": "https://www.eia.gov/opendata/documentation.php",
            "endpoints": self.ENDPOINTS,
            "regions": self.REGION_CODES,
            "fuel_types": self.FUEL_TYPES
        }

EIA Provider
============

Provedor de dados da U.S. Energy Information Administration.
https://www.eia.gov/opendata/

API v2 Documentation: https://www.eia.gov/opendata/documentation.php

Dados disponíveis:
- Geração por fonte e região (horária)
- Demanda por região (horária)
- Intercâmbio entre regiões (horária)
- Preços de eletricidade (mensal)
- Capacidade instalada (anual)
- Estoques de combustíveis
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class EIAProvider(BaseProvider):
    """
    Provedor de dados da EIA (Energy Information Administration).
    
    A EIA oferece dados agregados do setor elétrico americano,
    incluindo geração, demanda, preços e capacidade.
    
    Para obter API key: https://www.eia.gov/opendata/register.php
    """
    
    PROVIDER_NAME = "eia"
    
    # Mapeamento de regiões EIA para códigos (respondent)
    REGION_CODES = {
        "pjm": "PJM",
        "ercot": "ERCO",
        "caiso": "CISO",
        "miso": "MISO",
        "nyiso": "NYIS",
        "isone": "ISNE",
        "spp": "SWPP",
        "us": "US48",  # Continental US
        # Regiões adicionais
        "bpat": "BPAT",  # Bonneville Power
        "aeci": "AECI",  # Associated Electric Cooperative
        "avp": "AVA",    # Avista
        "nevp": "NEVP",  # Nevada Power
        "pace": "PACE",  # PacifiCorp East
        "pacw": "PACW",  # PacifiCorp West
        "psco": "PSCO",  # Public Service Colorado
        "wacm": "WACM",  # Western Area Power
    }
    
    # Mapeamento de tipos de combustível
    FUEL_TYPES = {
        "coal": "COL",
        "natural_gas": "NG",
        "nuclear": "NUC",
        "hydro": "WAT",
        "wind": "WND",
        "solar": "SUN",
        "petroleum": "PET",
        "other": "OTH",
        "all": "ALL"
    }
    
    # Endpoints principais da API v2
    ENDPOINTS = {
        "fuel_type_generation": "electricity/rto/fuel-type-data",
        "region_data": "electricity/rto/region-data",
        "interchange": "electricity/rto/interchange-data",
        "retail_sales": "electricity/retail-sales",
        "state_profiles": "electricity/state-electricity-profiles",
        "operating_data": "electricity/operating-generator-capacity",
        "natural_gas_storage": "natural-gas/stor/sum",
    }
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Headers específicos para API EIA."""
        headers = super()._get_default_headers()
        if self.api_key:
            headers["X-Api-Key"] = self.api_key
        return headers
    
    def _build_api_params(
        self, 
        facets: Dict = None, 
        frequency: str = "hourly",
        start: str = None,
        end: str = None,
        length: int = 5000,
        offset: int = 0,
        sort_column: str = "period",
        sort_direction: str = "desc"
    ) -> Dict:
        """
        Constrói parâmetros para a API EIA v2.
        """
        params = {
            "api_key": self.api_key,
            "frequency": frequency,
            "start": start,
            "end": end,
            "sort[0][column]": sort_column,
            "sort[0][direction]": sort_direction,
            "offset": offset,
            "length": length
        }
        
        # Adicionar facets
        if facets:
            for key, values in facets.items():
                if isinstance(values, list):
                    for i, v in enumerate(values):
                        params[f"facets[{key}][{i}]"] = v
                else:
                    params[f"facets[{key}][0]"] = values
        
        # Remover None values
        params = {k: v for k, v in params.items() if v is not None}
        
        return params
    
    def _fetch_data(
        self,
        endpoint: str,
        facets: Dict = None,
        frequency: str = "hourly",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        max_records: int = 5000
    ) -> pd.DataFrame:
        """
        Método genérico para buscar dados da API EIA.
        
        Args:
            endpoint: Endpoint da API
            facets: Filtros
            frequency: Frequência dos dados
            start_date: Data inicial
            end_date: Data final
            max_records: Máximo de registros
            
        Returns:
            DataFrame com os dados
        """
        if end_date is None:
            end_date = date.today()
        if start_date is None:
            start_date = end_date - timedelta(days=7)
        
        # Formatar datas
        if frequency == "hourly":
            start_str = pd.to_datetime(start_date).strftime("%Y-%m-%dT00")
            end_str = pd.to_datetime(end_date).strftime("%Y-%m-%dT23")
        else:
            start_str = pd.to_datetime(start_date).strftime("%Y-%m")
            end_str = pd.to_datetime(end_date).strftime("%Y-%m")
        
        params = self._build_api_params(
            facets=facets,
            frequency=frequency,
            start=start_str,
            end=end_str,
            length=max_records
        )
        
        url = f"{endpoint}/data"
        
        try:
            response = self._make_request(url, params=params)
            data = response.json()
            
            if "response" in data and "data" in data["response"]:
                df = pd.DataFrame(data["response"]["data"])
                
                # Log info
                total = data["response"].get("total", len(df))
                self.logger.info(f"EIA: {len(df)} registros obtidos (total disponível: {total})")
                
                return df
            
            self.logger.warning(f"Resposta vazia da EIA para {endpoint}")
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar dados EIA ({endpoint}): {e}")
            return pd.DataFrame()
    
    # ================================================================
    # MÉTODOS PRINCIPAIS
    # ================================================================
    
    def fetch_generation(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração de energia por fonte.
        
        Args:
            region: Código da região (pjm, ercot, caiso, miso, nyiso, isone, spp, us)
            start_date: Data inicial
            end_date: Data final (default: hoje)
            fuel_type: Tipo de combustível (coal, natural_gas, nuclear, hydro, wind, solar, other)
            frequency: Frequência ('hourly', 'local-hourly')
            
        Returns:
            DataFrame com geração por fonte
            
        Colunas retornadas:
            - datetime: Timestamp
            - region_code: Código da região
            - region_name: Nome da região
            - fuel_type: Código do combustível
            - fuel_name: Nome do combustível
            - generation_mwh: Geração em MWh
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {"respondent": [region_code]}
        if fuel_type:
            fuel_code = self.FUEL_TYPES.get(fuel_type.lower(), fuel_type.upper())
            facets["fueltype"] = [fuel_code]
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["fuel_type_generation"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df = self._standardize_generation_columns(df)
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_demand(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda/carga.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final
            frequency: Frequência ('hourly', 'local-hourly')
            
        Returns:
            DataFrame com demanda
            
        Colunas retornadas:
            - datetime: Timestamp
            - region_code: Código da região  
            - region_name: Nome da região
            - demand_mw: Demanda em MW
            - type: D (demand), NG (net generation), TI (total interchange)
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {
            "respondent": [region_code],
            "type": ["D"]  # D = Demand
        }
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df = self._standardize_demand_columns(df)
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_prices(
        self,
        region: str = None,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        sector: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços de eletricidade (retail).
        
        Nota: EIA fornece preços de varejo mensais, não preços wholesale horários.
        Para preços LMP horários, use os provedores específicos dos ISOs.
        
        Args:
            region: Estado (ex: 'TX', 'CA', 'NY') ou None para todos
            start_date: Data inicial
            end_date: Data final
            sector: Setor ('RES' residencial, 'COM' comercial, 'IND' industrial, 'ALL' total)
            
        Returns:
            DataFrame com preços
        """
        facets = {}
        if region:
            facets["stateid"] = [region.upper()]
        if sector:
            facets["sectorid"] = [sector.upper()]
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["retail_sales"],
            facets=facets,
            frequency="monthly",
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_interchange(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de intercâmbio entre regiões.
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final
            frequency: Frequência
            
        Returns:
            DataFrame com intercâmbio (positivo = exportação, negativo = importação)
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {"fromba": [region_code]}
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["interchange"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_net_generation(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração líquida (net generation).
        
        Args:
            region: Código da região
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            DataFrame com geração líquida
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {
            "respondent": [region_code],
            "type": ["NG"]  # NG = Net Generation
        }
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date
        )
        
        if not df.empty:
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_all_regions_demand(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly"
    ) -> pd.DataFrame:
        """
        Captura demanda de TODAS as regiões de uma vez.
        
        Útil para ter uma visão geral do sistema americano.
        """
        facets = {"type": ["D"]}  # Apenas demanda
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date,
            max_records=10000  # Mais registros para cobrir todas as regiões
        )
        
        if not df.empty:
            df = self._standardize_demand_columns(df)
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_all_fuel_mix(
        self,
        region: str,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        frequency: str = "hourly"
    ) -> pd.DataFrame:
        """
        Captura mix completo de combustíveis para uma região.
        
        Retorna dados de todas as fontes de geração.
        """
        region_code = self.REGION_CODES.get(region.lower(), region.upper())
        
        facets = {"respondent": [region_code]}
        
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["fuel_type_generation"],
            facets=facets,
            frequency=frequency,
            start_date=start_date,
            end_date=end_date,
            max_records=10000
        )
        
        if not df.empty:
            df = self._standardize_generation_columns(df)
            df["region"] = region
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    def fetch_capacity(
        self,
        state: str = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de capacidade instalada.
        
        Args:
            state: Estado (ex: 'TX', 'CA') ou None para todos
            fuel_type: Tipo de combustível
            
        Returns:
            DataFrame com capacidade
        """
        facets = {}
        if state:
            facets["stateid"] = [state.upper()]
        
        df = self._fetch_data(
            endpoint=f"{self.ENDPOINTS['state_profiles']}/source-disposition",
            facets=facets,
            frequency="annual"
        )
        
        if not df.empty:
            df["provider"] = self.PROVIDER_NAME
        
        return df
    
    # ================================================================
    # MÉTODOS AUXILIARES
    # ================================================================
    
    def _standardize_generation_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza nomes de colunas de geração."""
        column_mapping = {
            "period": "datetime",
            "respondent": "region_code",
            "respondent-name": "region_name",
            "fueltype": "fuel_type",
            "type-name": "fuel_name",
            "value": "generation_mwh"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
        
        return df
    
    def _standardize_demand_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza nomes de colunas de demanda."""
        column_mapping = {
            "period": "datetime",
            "respondent": "region_code",
            "respondent-name": "region_name",
            "value": "demand_mw",
            "type": "data_type"
        }
        
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
        
        return df
    
    def list_available_regions(self) -> pd.DataFrame:
        """
        Lista todas as regiões/respondents disponíveis na API.
        """
        # Buscar sem filtro de região para ver todas
        df = self._fetch_data(
            endpoint=self.ENDPOINTS["region_data"],
            facets={"type": ["D"]},
            frequency="hourly",
            max_records=100
        )
        
        if not df.empty and "respondent" in df.columns:
            return df[["respondent", "respondent-name"]].drop_duplicates()
        
        return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com a API EIA."""
        try:
            test_url = f"{self.base_url.rstrip('/')}/{self.ENDPOINTS['fuel_type_generation']}/data"
            params = {"api_key": self.api_key, "length": 1}
            
            response = self.session.get(test_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "response" in data:
                    self.logger.info("Conexão EIA OK")
                    return True
            
            self.logger.warning(f"EIA retornou status {response.status_code}")
            return False
            
        except Exception as e:
            self.logger.error(f"Teste de conexão EIA falhou: {e}")
            return False
    
    def get_api_info(self) -> Dict:
        """
        Retorna informações sobre a API e endpoints disponíveis.
        """
        return {
            "provider": "U.S. Energy Information Administration",
            "api_version": "v2",
            "base_url": self.base_url,
            "registration": "https://www.eia.gov/opendata/register.php",
            "documentation": "https://www.eia.gov/opendata/documentation.php",
            "endpoints": self.ENDPOINTS,
            "regions": self.REGION_CODES,
            "fuel_types": self.FUEL_TYPES
        }
