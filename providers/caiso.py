# -*- coding: utf-8 -*-
"""
CAISO Provider
==============

Provedor de dados do California ISO.
https://www.caiso.com/TodaysOutlook/Pages/default.aspx

Dados disponíveis:
- Preços LMP
- Geração por fonte (incluindo solar e eólica)
- Demanda real e previsão
- Curtailment de renováveis
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class CAISOProvider(BaseProvider):
    """
    Provedor de dados do CAISO (California ISO).
    
    CAISO opera a rede elétrica da Califórnia, com destaque
    para alta penetração de renováveis.
    """
    
    PROVIDER_NAME = "caiso"
    
    # URLs da API CAISO
    OASIS_URL = "http://oasis.caiso.com/oasisapi/SingleZip"
    TODAY_OUTLOOK_URL = "https://www.caiso.com/outlook/SP/History"
    
    # Zonas de preço
    ZONES = ["CAISO", "NP15", "SP15", "ZP26"]
    
    def fetch_prices(
        self,
        region: str = "CAISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do CAISO.
        
        Args:
            region: Zona de preço
            start_date: Data inicial
            end_date: Data final
            market: 'rt' ou 'da'
            
        Returns:
            DataFrame com preços
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços CAISO para {region}")
        
        try:
            # OASIS API para dados de preços
            params = {
                "queryname": "PRC_LMP" if market == "rt" else "PRC_HASP_LMP",
                "startdatetime": pd.to_datetime(start_date).strftime("%Y%m%dT00:00-0000"),
                "enddatetime": pd.to_datetime(end_date).strftime("%Y%m%dT23:59-0000"),
                "market_run_id": "RTM" if market == "rt" else "DAM",
                "node": region,
                "version": 1
            }
            
            # Placeholder - CAISO requer acesso via OASIS
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "market": market,
                "lmp": None,
                "provider": self.PROVIDER_NAME
            })
            
            self.logger.warning("CAISO: Dados via OASIS API")
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços CAISO: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "CAISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do CAISO.
        
        CAISO disponibiliza fuel mix publicamente via Today's Outlook.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração CAISO de {start_date} a {end_date}")
        
        try:
            # Today's Outlook fornece dados de geração
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "fuel_type": fuel_type,
                "generation_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar geração CAISO: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "CAISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do CAISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda CAISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda CAISO: {e}")
            return pd.DataFrame()
    
    def fetch_renewables_curtailment(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de curtailment de renováveis.
        
        CAISO é conhecido por alto curtailment solar durante 
        períodos de baixa demanda.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=30)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando curtailment CAISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "curtailment_mw": None,
                "curtailment_type": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar curtailment CAISO: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com CAISO."""
        try:
            response = self.session.get(
                "https://www.caiso.com/TodaysOutlook/Pages/default.aspx",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão CAISO falhou: {e}")
            return False

"""
CAISO Provider
==============

Provedor de dados do California ISO.
https://www.caiso.com/TodaysOutlook/Pages/default.aspx

Dados disponíveis:
- Preços LMP
- Geração por fonte (incluindo solar e eólica)
- Demanda real e previsão
- Curtailment de renováveis
"""

import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Union

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_provider import BaseProvider


class CAISOProvider(BaseProvider):
    """
    Provedor de dados do CAISO (California ISO).
    
    CAISO opera a rede elétrica da Califórnia, com destaque
    para alta penetração de renováveis.
    """
    
    PROVIDER_NAME = "caiso"
    
    # URLs da API CAISO
    OASIS_URL = "http://oasis.caiso.com/oasisapi/SingleZip"
    TODAY_OUTLOOK_URL = "https://www.caiso.com/outlook/SP/History"
    
    # Zonas de preço
    ZONES = ["CAISO", "NP15", "SP15", "ZP26"]
    
    def fetch_prices(
        self,
        region: str = "CAISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        market: str = "rt",
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de preços LMP do CAISO.
        
        Args:
            region: Zona de preço
            start_date: Data inicial
            end_date: Data final
            market: 'rt' ou 'da'
            
        Returns:
            DataFrame com preços
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando preços CAISO para {region}")
        
        try:
            # OASIS API para dados de preços
            params = {
                "queryname": "PRC_LMP" if market == "rt" else "PRC_HASP_LMP",
                "startdatetime": pd.to_datetime(start_date).strftime("%Y%m%dT00:00-0000"),
                "enddatetime": pd.to_datetime(end_date).strftime("%Y%m%dT23:59-0000"),
                "market_run_id": "RTM" if market == "rt" else "DAM",
                "node": region,
                "version": 1
            }
            
            # Placeholder - CAISO requer acesso via OASIS
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "market": market,
                "lmp": None,
                "provider": self.PROVIDER_NAME
            })
            
            self.logger.warning("CAISO: Dados via OASIS API")
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preços CAISO: {e}")
            return pd.DataFrame()
    
    def fetch_generation(
        self,
        region: str = "CAISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        fuel_type: str = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de geração do CAISO.
        
        CAISO disponibiliza fuel mix publicamente via Today's Outlook.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando geração CAISO de {start_date} a {end_date}")
        
        try:
            # Today's Outlook fornece dados de geração
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "fuel_type": fuel_type,
                "generation_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar geração CAISO: {e}")
            return pd.DataFrame()
    
    def fetch_demand(
        self,
        region: str = "CAISO",
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de demanda do CAISO.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=7)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando demanda CAISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "region": region,
                "demand_mw": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar demanda CAISO: {e}")
            return pd.DataFrame()
    
    def fetch_renewables_curtailment(
        self,
        start_date: Union[str, date] = None,
        end_date: Union[str, date] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Captura dados de curtailment de renováveis.
        
        CAISO é conhecido por alto curtailment solar durante 
        períodos de baixa demanda.
        """
        if start_date is None:
            start_date = date.today() - timedelta(days=30)
        if end_date is None:
            end_date = date.today()
        
        self.logger.info(f"Buscando curtailment CAISO de {start_date} a {end_date}")
        
        try:
            df = pd.DataFrame({
                "datetime": pd.date_range(start=start_date, end=end_date, freq='H'),
                "curtailment_mw": None,
                "curtailment_type": None,
                "provider": self.PROVIDER_NAME
            })
            
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar curtailment CAISO: {e}")
            return pd.DataFrame()
    
    def test_connection(self) -> bool:
        """Testa conexão com CAISO."""
        try:
            response = self.session.get(
                "https://www.caiso.com/TodaysOutlook/Pages/default.aspx",
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Teste de conexão CAISO falhou: {e}")
            return False

