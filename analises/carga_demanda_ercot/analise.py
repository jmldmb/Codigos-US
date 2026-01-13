#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Carga/Demanda - ERCOT
==============================

Análise de carga/demanda horária do ERCOT incluindo:
- Carga/Demanda horária
- Geração por fonte/combustível
- Balanço de oferta e demanda (carga líquida)
- Intercâmbio

Fonte: EIA API v2

Uso:
    python -m analises.carga_demanda_ercot.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List

import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class CargaDemandaERCOTAnalise(BaseAnalise):
    """
    Análise de carga/demanda do ERCOT.
    """
    
    NOME = "carga_demanda_ercot"
    VERSAO = "1.0.0"
    DESCRICAO = "Carga/Demanda horária do ERCOT com geração por fonte e carga líquida"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'carga_demanda_ercot'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.fuel_types = self.config.get('parametros', {}).get('fuel_types', {})
        self.cores_fontes = self.config.get('outputs', {}).get('cores_fontes', {})
        self.fontes_nao_controlaveis = self.config.get('parametros', {}).get('fontes_nao_controlaveis', ['Solar', 'Wind'])
        
        # RTO específico
        filtros = self.config.get('filtros', {})
        self.rto = filtros.get('rto', 'ERCOT')
        self.rto_code = filtros.get('rto_code', 'ERCO')
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_region_data(self, start: str, end: str) -> pd.DataFrame:
        """Busca dados de região (demanda, geração líquida, intercâmbio)."""
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/rto/region-data/data')
        url = f"{base_url}{endpoint}"
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        offset = 0
        
        while True:
            params = {
                'api_key': self.api_key,
                'frequency': 'hourly',
                'data[0]': 'value',
                'facets[respondent][]': self.rto_code,
                'start': start,
                'end': end,
                'sort[0][column]': 'period',
                'sort[0][direction]': 'asc',
                'offset': offset,
                'length': page_size
            }
            
            try:
                resp = requests.get(url, params=params, timeout=timeout)
                resp.raise_for_status()
                data = resp.json()
            except requests.exceptions.RequestException as e:
                self.logger.error(f"Erro na requisicao para {self.rto}: {e}")
                break
            
            if 'response' not in data or 'data' not in data['response']:
                break
            
            records = data['response']['data']
            if not records:
                break
            
            all_data.extend(records)
            total = int(data['response'].get('total', len(all_data)))
            
            if len(all_data) >= total:
                break
            
            offset += len(records)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"  {self.rto}: {len(df)} registros de region-data")
        
        return df
    
    def _fetch_fuel_type_data(self, start: str, end: str) -> pd.DataFrame:
        """Busca dados de geração por fonte/combustível."""
        fonte = self.config.get('fontes', [{}])[1]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/rto/fuel-type-data/data')
        url = f"{base_url}{endpoint}"
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        offset = 0
        
        while True:
            params = {
                'api_key': self.api_key,
                'frequency': 'hourly',
                'data[0]': 'value',
                'facets[respondent][]': self.rto_code,
                'start': start,
                'end': end,
                'sort[0][column]': 'period',
                'sort[0][direction]': 'asc',
                'offset': offset,
                'length': page_size
            }
            
            try:
                resp = requests.get(url, params=params, timeout=timeout)
                resp.raise_for_status()
                data = resp.json()
            except requests.exceptions.RequestException as e:
                self.logger.error(f"Erro na requisicao fuel-type para {self.rto}: {e}")
                break
            
            if 'response' not in data or 'data' not in data['response']:
                break
            
            records = data['response']['data']
            if not records:
                break
            
            all_data.extend(records)
            total = int(data['response'].get('total', len(all_data)))
            
            if len(all_data) >= total:
                break
            
            offset += len(records)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"  {self.rto}: {len(df)} registros de fuel-type-data")
        
        return df
    
    def _convert_utc_to_local(self, df: pd.DataFrame, col: str = 'period') -> pd.DataFrame:
        """
        Converte timestamps de UTC para hora local do ERCOT (Central Time).
        A API EIA retorna dados em UTC para RTOs.
        """
        df = df.copy()
        # Converter para UTC aware, depois para Central Time
        df[col] = pd.to_datetime(df[col]).dt.tz_localize('UTC').dt.tz_convert('America/Chicago').dt.tz_localize(None)
        return df
    
    def _process_data(self, df_region: pd.DataFrame, df_fuel: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Processa dados brutos."""
        self.logger.info("Processando dados...")
        self.logger.info("  Convertendo timestamps UTC -> Central Time (America/Chicago)")
        
        resultados = {}
        
        # 1. Processar dados de região
        if not df_region.empty:
            df_region_clean = df_region.copy()
            df_region_clean['period'] = pd.to_datetime(df_region_clean['period'])
            # Converter UTC para hora local
            df_region_clean = self._convert_utc_to_local(df_region_clean, 'period')
            df_region_clean['value'] = pd.to_numeric(df_region_clean['value'], errors='coerce')
            
            # Pivotar por tipo
            df_region_pivot = df_region_clean.pivot_table(
                index='period',
                columns='type',
                values='value',
                aggfunc='first'
            ).reset_index()
            
            # Renomear colunas
            col_map = {
                'D': 'demanda_mwh',
                'NG': 'geracao_liquida_mwh',
                'TI': 'intercambio_mwh',
                'DF': 'demanda_prevista_mwh'
            }
            
            for old, new in col_map.items():
                if old in df_region_pivot.columns:
                    df_region_pivot = df_region_pivot.rename(columns={old: new})
            
            resultados['region_data'] = df_region_pivot
        
        # 2. Processar dados de geração por fonte
        if not df_fuel.empty:
            df_fuel_clean = df_fuel.copy()
            df_fuel_clean['period'] = pd.to_datetime(df_fuel_clean['period'])
            # Converter UTC para hora local
            df_fuel_clean = self._convert_utc_to_local(df_fuel_clean, 'period')
            df_fuel_clean['value'] = pd.to_numeric(df_fuel_clean['value'], errors='coerce')
            
            # Mapear códigos de combustível
            if 'fueltype' in df_fuel_clean.columns:
                df_fuel_clean['fonte'] = df_fuel_clean['fueltype'].map(self.fuel_types).fillna('Other')
            
            resultados['geracao_por_fonte'] = df_fuel_clean
        
        # 3. Agregar geração por fonte por período
        if 'geracao_por_fonte' in resultados:
            df_fuel = resultados['geracao_por_fonte']
            df_fuel_agg = df_fuel.groupby(['period', 'fonte'])['value'].sum().reset_index()
            df_fuel_agg.columns = ['period', 'fonte', 'geracao_mwh']
            
            # Pivotar para ter cada fonte como coluna
            df_fuel_pivot = df_fuel_agg.pivot(index='period', columns='fonte', values='geracao_mwh').reset_index()
            df_fuel_pivot = df_fuel_pivot.fillna(0)
            
            resultados['geracao_por_fonte_pivot'] = df_fuel_pivot
        
        # 4. Consolidar tudo e calcular carga líquida
        if 'region_data' in resultados and 'geracao_por_fonte_pivot' in resultados:
            df_consolidado = resultados['region_data'].merge(
                resultados['geracao_por_fonte_pivot'],
                on='period',
                how='outer'
            )
            df_consolidado = df_consolidado.sort_values('period')
            
            # Calcular carga líquida
            if 'demanda_mwh' in df_consolidado.columns:
                geracao_nao_controlavel = 0
                for fonte in self.fontes_nao_controlaveis:
                    if fonte in df_consolidado.columns:
                        geracao_nao_controlavel += df_consolidado[fonte].fillna(0)
                
                df_consolidado['geracao_nao_controlavel_mwh'] = geracao_nao_controlavel
                df_consolidado['carga_liquida_mwh'] = (
                    df_consolidado['demanda_mwh'].fillna(0) - geracao_nao_controlavel
                )
            
            resultados['consolidado'] = df_consolidado
        
        # 5. Agregar diariamente
        if 'consolidado' in resultados:
            df_cons = resultados['consolidado'].copy()
            df_cons['data'] = df_cons['period'].dt.date
            
            # Colunas para agregar
            cols_agg = {
                'demanda_mwh': 'mean',
                'geracao_liquida_mwh': 'mean',
                'intercambio_mwh': 'mean',
                'geracao_nao_controlavel_mwh': 'mean',
                'carga_liquida_mwh': 'mean'
            }
            
            # Adicionar colunas de fontes
            for col in df_cons.columns:
                if col in self.fuel_types.values():
                    cols_agg[col] = 'mean'
            
            df_diario = df_cons.groupby('data').agg(cols_agg).reset_index()
            resultados['diario'] = df_diario
        
        self.logger.info(f"  DataFrames processados: {list(resultados.keys())}")
        
        return resultados
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """Cria visualizações dos dados."""
        self.logger.info("Criando visualizacoes...")
        saved_paths = []
        
        if 'consolidado' not in data or data['consolidado'].empty:
            return saved_paths
        
        df = data['consolidado']
        
        # Gráfico 1: Carga e Geração
        fig, ax = plt.subplots(figsize=(14, 8))
        
        if 'demanda_mwh' in df.columns:
            ax.plot(df['period'], df['demanda_mwh'], label='Demanda', linewidth=2, color='#e74c3c')
        if 'geracao_liquida_mwh' in df.columns:
            ax.plot(df['period'], df['geracao_liquida_mwh'], label='Geracao Liquida', 
                   linewidth=2, color='#3498db')
        if 'carga_liquida_mwh' in df.columns:
            ax.plot(df['period'], df['carga_liquida_mwh'], label='Carga Liquida', 
                   linewidth=1.5, color='#2ecc71', linestyle='--', alpha=0.8)
        
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5, alpha=0.3)
        ax.set_xlabel('Data/Hora', fontsize=12)
        ax.set_ylabel('MWh', fontsize=12)
        ax.set_title(f'{self.rto} - Carga, Geracao e Carga Liquida',
                    fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'carga_geracao')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Geração por fonte (stacked area)
        fonte_cols = [c for c in df.columns if c in self.fuel_types.values()]
        if fonte_cols:
            fig, ax = plt.subplots(figsize=(14, 8))
            
            df_fontes = df[['period'] + fonte_cols].copy()
            df_fontes = df_fontes.set_index('period')
            df_fontes = df_fontes.fillna(0)
            
            # Ordenar fontes por total
            totals = df_fontes.sum().sort_values(ascending=False)
            df_fontes = df_fontes[totals.index]
            
            colors = [self.cores_fontes.get(f, '#95a5a6') for f in df_fontes.columns]
            
            ax.stackplot(df_fontes.index, *[df_fontes[c] for c in df_fontes.columns],
                        labels=df_fontes.columns, colors=colors, alpha=0.7)
            
            ax.set_xlabel('Data/Hora', fontsize=12)
            ax.set_ylabel('Geracao (MWh)', fontsize=12)
            ax.set_title(f'{self.rto} - Geracao por Fonte',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'geracao_por_fonte')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 3: Intercâmbio
        if 'intercambio_mwh' in df.columns:
            fig, ax = plt.subplots(figsize=(14, 8))
            
            ax.fill_between(df['period'], 0, df['intercambio_mwh'], 
                           where=(df['intercambio_mwh'] >= 0),
                           color='#27ae60', alpha=0.5, label='Exportacao')
            ax.fill_between(df['period'], 0, df['intercambio_mwh'],
                           where=(df['intercambio_mwh'] < 0),
                           color='#e74c3c', alpha=0.5, label='Importacao')
            ax.plot(df['period'], df['intercambio_mwh'], color='black', linewidth=1)
            
            ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
            ax.set_xlabel('Data/Hora', fontsize=12)
            ax.set_ylabel('Intercambio (MWh)', fontsize=12)
            ax.set_title(f'{self.rto} - Intercambio (Importacao/Exportacao)',
                        fontsize=14, fontweight='bold')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'intercambio')
            saved_paths.append(path)
            plt.close()
        
        return saved_paths
    
    def executar(self) -> Dict[str, Any]:
        """Executa a análise completa."""
        resultados = {}
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        data_inicio = periodo.get('inicio', '2024-01-01')
        data_fim = periodo.get('fim', '2024-01-31')
        
        # Formatar datas para API
        start = f"{data_inicio}T00"
        end = f"{data_fim}T23"
        
        self.logger.info(f"Buscando dados para {self.rto} ({self.rto_code})")
        self.logger.info(f"Periodo: {start} a {end}")
        
        # Buscar dados
        df_region = self._fetch_region_data(start, end)
        df_fuel = self._fetch_fuel_type_data(start, end)
        
        if df_region.empty:
            self.logger.error("Nenhum dado de regiao obtido")
            return {'erro': 'Nenhum dado de regiao obtido'}
        
        # Processar dados
        data = self._process_data(df_region, df_fuel)
        
        # Salvar dados
        if 'consolidado' in data:
            self.salvar_dados(data['consolidado'], 'carga_demanda_consolidado', ['parquet', 'xlsx'])
        
        if 'geracao_por_fonte' in data:
            self.salvar_dados(data['geracao_por_fonte'], 'geracao_por_fonte', ['parquet', 'xlsx'])
        
        if 'diario' in data:
            self.salvar_dados(data['diario'], 'carga_demanda_diario', ['parquet', 'xlsx'])
        
        # Criar visualizações
        self._create_visualizations(data)
        
        # Preparar resultados
        if 'consolidado' in data:
            df = data['consolidado']
            resultados['resumo'] = {
                'rto': self.rto,
                'periodo': f"{df['period'].min()} a {df['period'].max()}",
                'num_registros': len(df),
                'demanda_media_mwh': df['demanda_mwh'].mean() if 'demanda_mwh' in df.columns else None,
                'geracao_media_mwh': df['geracao_liquida_mwh'].mean() if 'geracao_liquida_mwh' in df.columns else None
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            resumo = resultados['resumo']
            self.logger.info(f"  RTO: {resumo['rto']}")
            self.logger.info(f"  Periodo: {resumo['periodo']}")
            self.logger.info(f"  Registros: {resumo['num_registros']}")
            if resumo['demanda_media_mwh']:
                self.logger.info(f"  Demanda media: {resumo['demanda_media_mwh']:.0f} MWh")
            if resumo['geracao_media_mwh']:
                self.logger.info(f"  Geracao media: {resumo['geracao_media_mwh']:.0f} MWh")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CargaDemandaERCOTAnalise()
    analise.run()


"""
ANÁLISE: Carga/Demanda - ERCOT
==============================

Análise de carga/demanda horária do ERCOT incluindo:
- Carga/Demanda horária
- Geração por fonte/combustível
- Balanço de oferta e demanda (carga líquida)
- Intercâmbio

Fonte: EIA API v2

Uso:
    python -m analises.carga_demanda_ercot.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List

import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class CargaDemandaERCOTAnalise(BaseAnalise):
    """
    Análise de carga/demanda do ERCOT.
    """
    
    NOME = "carga_demanda_ercot"
    VERSAO = "1.0.0"
    DESCRICAO = "Carga/Demanda horária do ERCOT com geração por fonte e carga líquida"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'carga_demanda_ercot'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.fuel_types = self.config.get('parametros', {}).get('fuel_types', {})
        self.cores_fontes = self.config.get('outputs', {}).get('cores_fontes', {})
        self.fontes_nao_controlaveis = self.config.get('parametros', {}).get('fontes_nao_controlaveis', ['Solar', 'Wind'])
        
        # RTO específico
        filtros = self.config.get('filtros', {})
        self.rto = filtros.get('rto', 'ERCOT')
        self.rto_code = filtros.get('rto_code', 'ERCO')
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_region_data(self, start: str, end: str) -> pd.DataFrame:
        """Busca dados de região (demanda, geração líquida, intercâmbio)."""
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/rto/region-data/data')
        url = f"{base_url}{endpoint}"
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        offset = 0
        
        while True:
            params = {
                'api_key': self.api_key,
                'frequency': 'hourly',
                'data[0]': 'value',
                'facets[respondent][]': self.rto_code,
                'start': start,
                'end': end,
                'sort[0][column]': 'period',
                'sort[0][direction]': 'asc',
                'offset': offset,
                'length': page_size
            }
            
            try:
                resp = requests.get(url, params=params, timeout=timeout)
                resp.raise_for_status()
                data = resp.json()
            except requests.exceptions.RequestException as e:
                self.logger.error(f"Erro na requisicao para {self.rto}: {e}")
                break
            
            if 'response' not in data or 'data' not in data['response']:
                break
            
            records = data['response']['data']
            if not records:
                break
            
            all_data.extend(records)
            total = int(data['response'].get('total', len(all_data)))
            
            if len(all_data) >= total:
                break
            
            offset += len(records)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"  {self.rto}: {len(df)} registros de region-data")
        
        return df
    
    def _fetch_fuel_type_data(self, start: str, end: str) -> pd.DataFrame:
        """Busca dados de geração por fonte/combustível."""
        fonte = self.config.get('fontes', [{}])[1]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/rto/fuel-type-data/data')
        url = f"{base_url}{endpoint}"
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        offset = 0
        
        while True:
            params = {
                'api_key': self.api_key,
                'frequency': 'hourly',
                'data[0]': 'value',
                'facets[respondent][]': self.rto_code,
                'start': start,
                'end': end,
                'sort[0][column]': 'period',
                'sort[0][direction]': 'asc',
                'offset': offset,
                'length': page_size
            }
            
            try:
                resp = requests.get(url, params=params, timeout=timeout)
                resp.raise_for_status()
                data = resp.json()
            except requests.exceptions.RequestException as e:
                self.logger.error(f"Erro na requisicao fuel-type para {self.rto}: {e}")
                break
            
            if 'response' not in data or 'data' not in data['response']:
                break
            
            records = data['response']['data']
            if not records:
                break
            
            all_data.extend(records)
            total = int(data['response'].get('total', len(all_data)))
            
            if len(all_data) >= total:
                break
            
            offset += len(records)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"  {self.rto}: {len(df)} registros de fuel-type-data")
        
        return df
    
    def _convert_utc_to_local(self, df: pd.DataFrame, col: str = 'period') -> pd.DataFrame:
        """
        Converte timestamps de UTC para hora local do ERCOT (Central Time).
        A API EIA retorna dados em UTC para RTOs.
        """
        df = df.copy()
        # Converter para UTC aware, depois para Central Time
        df[col] = pd.to_datetime(df[col]).dt.tz_localize('UTC').dt.tz_convert('America/Chicago').dt.tz_localize(None)
        return df
    
    def _process_data(self, df_region: pd.DataFrame, df_fuel: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Processa dados brutos."""
        self.logger.info("Processando dados...")
        self.logger.info("  Convertendo timestamps UTC -> Central Time (America/Chicago)")
        
        resultados = {}
        
        # 1. Processar dados de região
        if not df_region.empty:
            df_region_clean = df_region.copy()
            df_region_clean['period'] = pd.to_datetime(df_region_clean['period'])
            # Converter UTC para hora local
            df_region_clean = self._convert_utc_to_local(df_region_clean, 'period')
            df_region_clean['value'] = pd.to_numeric(df_region_clean['value'], errors='coerce')
            
            # Pivotar por tipo
            df_region_pivot = df_region_clean.pivot_table(
                index='period',
                columns='type',
                values='value',
                aggfunc='first'
            ).reset_index()
            
            # Renomear colunas
            col_map = {
                'D': 'demanda_mwh',
                'NG': 'geracao_liquida_mwh',
                'TI': 'intercambio_mwh',
                'DF': 'demanda_prevista_mwh'
            }
            
            for old, new in col_map.items():
                if old in df_region_pivot.columns:
                    df_region_pivot = df_region_pivot.rename(columns={old: new})
            
            resultados['region_data'] = df_region_pivot
        
        # 2. Processar dados de geração por fonte
        if not df_fuel.empty:
            df_fuel_clean = df_fuel.copy()
            df_fuel_clean['period'] = pd.to_datetime(df_fuel_clean['period'])
            # Converter UTC para hora local
            df_fuel_clean = self._convert_utc_to_local(df_fuel_clean, 'period')
            df_fuel_clean['value'] = pd.to_numeric(df_fuel_clean['value'], errors='coerce')
            
            # Mapear códigos de combustível
            if 'fueltype' in df_fuel_clean.columns:
                df_fuel_clean['fonte'] = df_fuel_clean['fueltype'].map(self.fuel_types).fillna('Other')
            
            resultados['geracao_por_fonte'] = df_fuel_clean
        
        # 3. Agregar geração por fonte por período
        if 'geracao_por_fonte' in resultados:
            df_fuel = resultados['geracao_por_fonte']
            df_fuel_agg = df_fuel.groupby(['period', 'fonte'])['value'].sum().reset_index()
            df_fuel_agg.columns = ['period', 'fonte', 'geracao_mwh']
            
            # Pivotar para ter cada fonte como coluna
            df_fuel_pivot = df_fuel_agg.pivot(index='period', columns='fonte', values='geracao_mwh').reset_index()
            df_fuel_pivot = df_fuel_pivot.fillna(0)
            
            resultados['geracao_por_fonte_pivot'] = df_fuel_pivot
        
        # 4. Consolidar tudo e calcular carga líquida
        if 'region_data' in resultados and 'geracao_por_fonte_pivot' in resultados:
            df_consolidado = resultados['region_data'].merge(
                resultados['geracao_por_fonte_pivot'],
                on='period',
                how='outer'
            )
            df_consolidado = df_consolidado.sort_values('period')
            
            # Calcular carga líquida
            if 'demanda_mwh' in df_consolidado.columns:
                geracao_nao_controlavel = 0
                for fonte in self.fontes_nao_controlaveis:
                    if fonte in df_consolidado.columns:
                        geracao_nao_controlavel += df_consolidado[fonte].fillna(0)
                
                df_consolidado['geracao_nao_controlavel_mwh'] = geracao_nao_controlavel
                df_consolidado['carga_liquida_mwh'] = (
                    df_consolidado['demanda_mwh'].fillna(0) - geracao_nao_controlavel
                )
            
            resultados['consolidado'] = df_consolidado
        
        # 5. Agregar diariamente
        if 'consolidado' in resultados:
            df_cons = resultados['consolidado'].copy()
            df_cons['data'] = df_cons['period'].dt.date
            
            # Colunas para agregar
            cols_agg = {
                'demanda_mwh': 'mean',
                'geracao_liquida_mwh': 'mean',
                'intercambio_mwh': 'mean',
                'geracao_nao_controlavel_mwh': 'mean',
                'carga_liquida_mwh': 'mean'
            }
            
            # Adicionar colunas de fontes
            for col in df_cons.columns:
                if col in self.fuel_types.values():
                    cols_agg[col] = 'mean'
            
            df_diario = df_cons.groupby('data').agg(cols_agg).reset_index()
            resultados['diario'] = df_diario
        
        self.logger.info(f"  DataFrames processados: {list(resultados.keys())}")
        
        return resultados
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """Cria visualizações dos dados."""
        self.logger.info("Criando visualizacoes...")
        saved_paths = []
        
        if 'consolidado' not in data or data['consolidado'].empty:
            return saved_paths
        
        df = data['consolidado']
        
        # Gráfico 1: Carga e Geração
        fig, ax = plt.subplots(figsize=(14, 8))
        
        if 'demanda_mwh' in df.columns:
            ax.plot(df['period'], df['demanda_mwh'], label='Demanda', linewidth=2, color='#e74c3c')
        if 'geracao_liquida_mwh' in df.columns:
            ax.plot(df['period'], df['geracao_liquida_mwh'], label='Geracao Liquida', 
                   linewidth=2, color='#3498db')
        if 'carga_liquida_mwh' in df.columns:
            ax.plot(df['period'], df['carga_liquida_mwh'], label='Carga Liquida', 
                   linewidth=1.5, color='#2ecc71', linestyle='--', alpha=0.8)
        
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5, alpha=0.3)
        ax.set_xlabel('Data/Hora', fontsize=12)
        ax.set_ylabel('MWh', fontsize=12)
        ax.set_title(f'{self.rto} - Carga, Geracao e Carga Liquida',
                    fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'carga_geracao')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Geração por fonte (stacked area)
        fonte_cols = [c for c in df.columns if c in self.fuel_types.values()]
        if fonte_cols:
            fig, ax = plt.subplots(figsize=(14, 8))
            
            df_fontes = df[['period'] + fonte_cols].copy()
            df_fontes = df_fontes.set_index('period')
            df_fontes = df_fontes.fillna(0)
            
            # Ordenar fontes por total
            totals = df_fontes.sum().sort_values(ascending=False)
            df_fontes = df_fontes[totals.index]
            
            colors = [self.cores_fontes.get(f, '#95a5a6') for f in df_fontes.columns]
            
            ax.stackplot(df_fontes.index, *[df_fontes[c] for c in df_fontes.columns],
                        labels=df_fontes.columns, colors=colors, alpha=0.7)
            
            ax.set_xlabel('Data/Hora', fontsize=12)
            ax.set_ylabel('Geracao (MWh)', fontsize=12)
            ax.set_title(f'{self.rto} - Geracao por Fonte',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'geracao_por_fonte')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 3: Intercâmbio
        if 'intercambio_mwh' in df.columns:
            fig, ax = plt.subplots(figsize=(14, 8))
            
            ax.fill_between(df['period'], 0, df['intercambio_mwh'], 
                           where=(df['intercambio_mwh'] >= 0),
                           color='#27ae60', alpha=0.5, label='Exportacao')
            ax.fill_between(df['period'], 0, df['intercambio_mwh'],
                           where=(df['intercambio_mwh'] < 0),
                           color='#e74c3c', alpha=0.5, label='Importacao')
            ax.plot(df['period'], df['intercambio_mwh'], color='black', linewidth=1)
            
            ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
            ax.set_xlabel('Data/Hora', fontsize=12)
            ax.set_ylabel('Intercambio (MWh)', fontsize=12)
            ax.set_title(f'{self.rto} - Intercambio (Importacao/Exportacao)',
                        fontsize=14, fontweight='bold')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'intercambio')
            saved_paths.append(path)
            plt.close()
        
        return saved_paths
    
    def executar(self) -> Dict[str, Any]:
        """Executa a análise completa."""
        resultados = {}
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        data_inicio = periodo.get('inicio', '2024-01-01')
        data_fim = periodo.get('fim', '2024-01-31')
        
        # Formatar datas para API
        start = f"{data_inicio}T00"
        end = f"{data_fim}T23"
        
        self.logger.info(f"Buscando dados para {self.rto} ({self.rto_code})")
        self.logger.info(f"Periodo: {start} a {end}")
        
        # Buscar dados
        df_region = self._fetch_region_data(start, end)
        df_fuel = self._fetch_fuel_type_data(start, end)
        
        if df_region.empty:
            self.logger.error("Nenhum dado de regiao obtido")
            return {'erro': 'Nenhum dado de regiao obtido'}
        
        # Processar dados
        data = self._process_data(df_region, df_fuel)
        
        # Salvar dados
        if 'consolidado' in data:
            self.salvar_dados(data['consolidado'], 'carga_demanda_consolidado', ['parquet', 'xlsx'])
        
        if 'geracao_por_fonte' in data:
            self.salvar_dados(data['geracao_por_fonte'], 'geracao_por_fonte', ['parquet', 'xlsx'])
        
        if 'diario' in data:
            self.salvar_dados(data['diario'], 'carga_demanda_diario', ['parquet', 'xlsx'])
        
        # Criar visualizações
        self._create_visualizations(data)
        
        # Preparar resultados
        if 'consolidado' in data:
            df = data['consolidado']
            resultados['resumo'] = {
                'rto': self.rto,
                'periodo': f"{df['period'].min()} a {df['period'].max()}",
                'num_registros': len(df),
                'demanda_media_mwh': df['demanda_mwh'].mean() if 'demanda_mwh' in df.columns else None,
                'geracao_media_mwh': df['geracao_liquida_mwh'].mean() if 'geracao_liquida_mwh' in df.columns else None
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            resumo = resultados['resumo']
            self.logger.info(f"  RTO: {resumo['rto']}")
            self.logger.info(f"  Periodo: {resumo['periodo']}")
            self.logger.info(f"  Registros: {resumo['num_registros']}")
            if resumo['demanda_media_mwh']:
                self.logger.info(f"  Demanda media: {resumo['demanda_media_mwh']:.0f} MWh")
            if resumo['geracao_media_mwh']:
                self.logger.info(f"  Geracao media: {resumo['geracao_media_mwh']:.0f} MWh")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CargaDemandaERCOTAnalise()
    analise.run()

