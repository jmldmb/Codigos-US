# -*- coding: utf-8 -*-
"""
MISO Provider
=============

Provedor de dados do Midcontinent ISO.
https://www.misoenergy.org/

Dados disponíveis:
- Preços LMP
- Geração por fonte
- Demanda e previsão
- Dados de eólica
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class MISOProvider(BaseProvider):
    """
    Provedor de dados do MISO.
    
    MISO opera o mercado de energia do centro-norte dos EUA,
    com significativa geração eólica.
    """
    
    PROVIDER_NAME = "miso"
    
    # URLs da API MISO
    BASE_URL = "https://api.misoenergy.org/MISORTWDDataBroker/DataBrokerServices.asmx"
    PUBLIC_URL = "https://www.misoenergy.org/markets-and-operations/real-time--market-data/market-reports/"
    
    # Hubs de preço MISO
    HUBS = ["MISO", "MINN.HUB", "MICHIGAN.HUB", "ARKANSAS.HUB", 
            "INDIANA.HUB", "LOUISIANA.HUB", "TEXAS.HUB"]
    
    def fetch_prices(
        self,
        region: str = "MISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do MISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços MISO para {region}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "market": market,
                "lmp": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços MISO: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "MISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do MISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração MISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "fuel_type": fuel_type,
                "generation_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar geração MISO: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "MISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do MISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda MISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda MISO: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com MISO."""
        try:
            response = self.session.get(
                "https://www.misoenergy.org/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão MISO falhou: {e}")
            return False

"""
MISO Provider
=============

Provedor de dados do Midcontinent ISO.
https://www.misoenergy.org/

Dados disponíveis:
- Preços LMP
- Geração por fonte
- Demanda e previsão
- Dados de eólica
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class MISOProvider(BaseProvider):
    """
    Provedor de dados do MISO.
    
    MISO opera o mercado de energia do centro-norte dos EUA,
    com significativa geração eólica.
    """
    
    PROVIDER_NAME = "miso"
    
    # URLs da API MISO
    BASE_URL = "https://api.misoenergy.org/MISORTWDDataBroker/DataBrokerServices.asmx"
    PUBLIC_URL = "https://www.misoenergy.org/markets-and-operations/real-time--market-data/market-reports/"
    
    # Hubs de preço MISO
    HUBS = ["MISO", "MINN.HUB", "MICHIGAN.HUB", "ARKANSAS.HUB", 
            "INDIANA.HUB", "LOUISIANA.HUB", "TEXAS.HUB"]
    
    def fetch_prices(
        self,
        region: str = "MISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do MISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços MISO para {region}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "market": market,
                "lmp": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços MISO: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "MISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do MISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração MISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "fuel_type": fuel_type,
                "generation_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar geração MISO: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "MISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do MISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda MISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda MISO: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com MISO."""
        try:
            response = self.session.get(
                "https://www.misoenergy.org/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão MISO falhou: {e}")
            return False

