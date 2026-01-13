# -*- coding: utf-8 -*-
"""
SPP Provider
============

Provedor de dados do Southwest Power Pool.
https://www.spp.org/

Dados disponíveis:
- Preços LMP
- Geração por fonte (alto percentual eólico)
- Demanda e previsão
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class SPPProvider(BaseProvider):
    """
    Provedor de dados do SPP.
    
    SPP opera o mercado de energia do centro-sul dos EUA,
    com a maior penetração eólica entre os ISOs americanos.
    """
    
    PROVIDER_NAME = "spp"
    
    # URLs da API SPP
    BASE_URL = "https://marketplace.spp.org/web/portal/"
    
    # Hubs de preço SPP
    HUBS = ["SPP", "SPPNORTH", "SPPSOUTH"]
    
    def fetch_prices(
        self,
        region: str = "SPP",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do SPP.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços SPP para {region}")
        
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
            self.logger.error(f"Erro ao buscar preços SPP: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "SPP",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do SPP.
        
        SPP frequentemente tem >50% de penetração eólica.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração SPP de {start_date} a {end_date}")
        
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
            self.logger.error(f"Erro ao buscar geração SPP: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "SPP",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do SPP.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda SPP de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda SPP: {e}")
            return pd.DataFrame()
    
    def fetch_wind_generation(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados específicos de geração eólica do SPP.
        
        SPP é líder em penetração eólica nos EUA.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração eólica SPP de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "wind_mw": None,
                "wind_pct": None,  # Percentual do total
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar eólica SPP: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com SPP."""
        try:
            response = self.session.get(
                "https://www.spp.org/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão SPP falhou: {e}")
            return False

"""
SPP Provider
============

Provedor de dados do Southwest Power Pool.
https://www.spp.org/

Dados disponíveis:
- Preços LMP
- Geração por fonte (alto percentual eólico)
- Demanda e previsão
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class SPPProvider(BaseProvider):
    """
    Provedor de dados do SPP.
    
    SPP opera o mercado de energia do centro-sul dos EUA,
    com a maior penetração eólica entre os ISOs americanos.
    """
    
    PROVIDER_NAME = "spp"
    
    # URLs da API SPP
    BASE_URL = "https://marketplace.spp.org/web/portal/"
    
    # Hubs de preço SPP
    HUBS = ["SPP", "SPPNORTH", "SPPSOUTH"]
    
    def fetch_prices(
        self,
        region: str = "SPP",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do SPP.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços SPP para {region}")
        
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
            self.logger.error(f"Erro ao buscar preços SPP: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "SPP",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do SPP.
        
        SPP frequentemente tem >50% de penetração eólica.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração SPP de {start_date} a {end_date}")
        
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
            self.logger.error(f"Erro ao buscar geração SPP: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "SPP",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do SPP.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda SPP de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda SPP: {e}")
            return pd.DataFrame()
    
    def fetch_wind_generation(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados específicos de geração eólica do SPP.
        
        SPP é líder em penetração eólica nos EUA.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração eólica SPP de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "wind_mw": None,
                "wind_pct": None,  # Percentual do total
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar eólica SPP: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com SPP."""
        try:
            response = self.session.get(
                "https://www.spp.org/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão SPP falhou: {e}")
            return False

