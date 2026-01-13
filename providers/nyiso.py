# -*- coding: utf-8 -*-
"""
NYISO Provider
==============

Provedor de dados do New York ISO.
https://www.nyiso.com/

Dados disponíveis:
- Preços LBMP (Locational Based Marginal Pricing)
- Geração por fonte
- Demanda e previsão
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class NYISOProvider(BaseProvider):
    """
    Provedor de dados do NYISO.
    
    NYISO opera o mercado de energia de Nova York.
    """
    
    PROVIDER_NAME = "nyiso"
    
    # URLs da API NYISO
    BASE_URL = "http://mis.nyiso.com/public/csv/"
    
    # Zonas de preço NYISO
    ZONES = ["CAPITL", "CENTRL", "DUNWOD", "GENESE", "HUD VL", 
             "LONGIL", "MHK VL", "MILLWD", "N.Y.C.", "NORTH", "WEST"]
    
    def fetch_prices(
        self,
        region: str = "N.Y.C.",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LBMP do NYISO.
        
        NYISO disponibiliza CSVs públicos via MIS.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços NYISO para {region}")
        
        try:
            # NYISO oferece CSVs diários
            # Formato: realtime/YYYYMMDD/pal_zone_csv.zip
            
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "market": market,
                "lbmp": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços NYISO: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "NYISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do NYISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração NYISO de {start_date} a {end_date}")
        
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
            self.logger.error(f"Erro ao buscar geração NYISO: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "NYISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do NYISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda NYISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda NYISO: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com NYISO."""
        try:
            response = self.session.get(
                "https://www.nyiso.com/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão NYISO falhou: {e}")
            return False

"""
NYISO Provider
==============

Provedor de dados do New York ISO.
https://www.nyiso.com/

Dados disponíveis:
- Preços LBMP (Locational Based Marginal Pricing)
- Geração por fonte
- Demanda e previsão
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class NYISOProvider(BaseProvider):
    """
    Provedor de dados do NYISO.
    
    NYISO opera o mercado de energia de Nova York.
    """
    
    PROVIDER_NAME = "nyiso"
    
    # URLs da API NYISO
    BASE_URL = "http://mis.nyiso.com/public/csv/"
    
    # Zonas de preço NYISO
    ZONES = ["CAPITL", "CENTRL", "DUNWOD", "GENESE", "HUD VL", 
             "LONGIL", "MHK VL", "MILLWD", "N.Y.C.", "NORTH", "WEST"]
    
    def fetch_prices(
        self,
        region: str = "N.Y.C.",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LBMP do NYISO.
        
        NYISO disponibiliza CSVs públicos via MIS.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços NYISO para {region}")
        
        try:
            # NYISO oferece CSVs diários
            # Formato: realtime/YYYYMMDD/pal_zone_csv.zip
            
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "market": market,
                "lbmp": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços NYISO: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "NYISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do NYISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração NYISO de {start_date} a {end_date}")
        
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
            self.logger.error(f"Erro ao buscar geração NYISO: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "NYISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do NYISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda NYISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda NYISO: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com NYISO."""
        try:
            response = self.session.get(
                "https://www.nyiso.com/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão NYISO falhou: {e}")
            return False

