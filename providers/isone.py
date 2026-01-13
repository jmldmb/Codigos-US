# -*- coding: utf-8 -*-
"""
ISO-NE Provider
===============

Provedor de dados do ISO New England.
https://www.iso-ne.com/

Dados disponíveis:
- Preços LMP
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


class ISONEProvider(BaseProvider):
    """
    Provedor de dados do ISO-NE.
    
    ISO-NE opera o mercado de energia da Nova Inglaterra.
    """
    
    PROVIDER_NAME = "isone"
    
    # URLs da API ISO-NE
    BASE_URL = "https://webservices.iso-ne.com/api/v1.1/"
    PUBLIC_URL = "https://www.iso-ne.com/isoexpress/"
    
    # Zonas de preço ISO-NE
    ZONES = ["MAINE", "NEWHAMPSHIRE", "VERMONT", "CONNECTICUT", 
             "RHODEISLAND", "SEMASS", "WCMASS", "NEMASSBOST"]
    
    def fetch_prices(
        self,
        region: str = "ISONE",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do ISO-NE.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços ISO-NE para {region}")
        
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
            self.logger.error(f"Erro ao buscar preços ISO-NE: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "ISONE",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do ISO-NE.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração ISO-NE de {start_date} a {end_date}")
        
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
            self.logger.error(f"Erro ao buscar geração ISO-NE: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "ISONE",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do ISO-NE.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda ISO-NE de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda ISO-NE: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com ISO-NE."""
        try:
            response = self.session.get(
                "https://www.iso-ne.com/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão ISO-NE falhou: {e}")
            return False

"""
ISO-NE Provider
===============

Provedor de dados do ISO New England.
https://www.iso-ne.com/

Dados disponíveis:
- Preços LMP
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


class ISONEProvider(BaseProvider):
    """
    Provedor de dados do ISO-NE.
    
    ISO-NE opera o mercado de energia da Nova Inglaterra.
    """
    
    PROVIDER_NAME = "isone"
    
    # URLs da API ISO-NE
    BASE_URL = "https://webservices.iso-ne.com/api/v1.1/"
    PUBLIC_URL = "https://www.iso-ne.com/isoexpress/"
    
    # Zonas de preço ISO-NE
    ZONES = ["MAINE", "NEWHAMPSHIRE", "VERMONT", "CONNECTICUT", 
             "RHODEISLAND", "SEMASS", "WCMASS", "NEMASSBOST"]
    
    def fetch_prices(
        self,
        region: str = "ISONE",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do ISO-NE.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços ISO-NE para {region}")
        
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
            self.logger.error(f"Erro ao buscar preços ISO-NE: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "ISONE",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do ISO-NE.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração ISO-NE de {start_date} a {end_date}")
        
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
            self.logger.error(f"Erro ao buscar geração ISO-NE: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "ISONE",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do ISO-NE.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda ISO-NE de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda ISO-NE: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com ISO-NE."""
        try:
            response = self.session.get(
                "https://www.iso-ne.com/",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão ISO-NE falhou: {e}")
            return False

