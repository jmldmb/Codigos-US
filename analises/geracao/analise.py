#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Geração de Energia por Usina
======================================

Busca e processa dados de geração de energia por usina nos EUA
usando a API EIA (facility-fuel).

Fonte: EIA API v2 - Form EIA-923

Uso:
    python -m analises.geracao.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests
import pandas as pd
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class GeracaoAnalise(BaseAnalise):
    """
    Análise de geração de energia por usina.
    
    Busca dados da API EIA (facility-fuel) para construir
    série temporal de geração por usina, tecnologia e estado.
    """
    
    NOME = "geracao"
    VERSAO = "1.0.0"
    DESCRICAO = "Geração de energia por usina nos EUA (EIA API facility-fuel)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'geracao'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_fonte = self.config.get('parametros', {}).get('grupos_fonte', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_generation_data(self) -> pd.DataFrame:
        """
        Busca dados de geração da API EIA.
        
        Returns:
            DataFrame com dados de geração por usina
        """
        self.logger.info("Buscando dados de geração da API EIA...")
        
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/facility-fuel/data')
        url = f"{base_url}{endpoint}"
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        ano_inicio = periodo.get('inicio', 2020)
        ano_fim = periodo.get('fim', 2024)
        frequencia = filtros.get('frequencia', 'annual')
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        
        # Buscar dados ano a ano
        for ano in range(ano_inicio, ano_fim + 1):
            self.logger.info(f"  Buscando ano {ano}...")
            
            offset = 0
            ano_data = []
            
            while True:
                params = {
                    'api_key': self.api_key,
                    'frequency': frequencia,
                    'data[0]': 'generation',
                    'start': str(ano),
                    'end': str(ano),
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
                    self.logger.error(f"Erro na requisição: {e}")
                    break
                
                if 'response' not in data or 'data' not in data['response']:
                    break
                
                records = data['response']['data']
                if not records:
                    break
                
                ano_data.extend(records)
                total = int(data['response'].get('total', len(ano_data)))
                
                self.logger.debug(f"    {len(ano_data)}/{total} registros")
                
                if len(ano_data) >= total:
                    break
                
                offset += len(records)
            
            self.logger.info(f"    {ano}: {len(ano_data)} registros")
            all_data.extend(ano_data)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"Total de registros obtidos: {len(df)}")
        
        return df
    
    def _process_data(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Processa dados brutos de geração.
        
        Args:
            df: DataFrame bruto da API
            
        Returns:
            Dicionário com DataFrames processados
        """
        self.logger.info("Processando dados...")
        
        if df.empty:
            return {}
        
        # Renomear colunas
        col_map = {
            'period': 'ano',
            'plantCode': 'plant_id',
            'plantName': 'plant_name',
            'state': 'state',
            'stateDescription': 'state_name',
            'fuel2002': 'fuel_code',
            'fuelTypeDescription': 'fuel_name',
            'primeMover': 'prime_mover',
            'generation': 'generation_mwh'
        }
        
        df_clean = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        
        # Converter tipos
        if 'generation_mwh' in df_clean.columns:
            df_clean['generation_mwh'] = pd.to_numeric(df_clean['generation_mwh'], errors='coerce')
        
        if 'ano' in df_clean.columns:
            df_clean['ano'] = pd.to_numeric(df_clean['ano'], errors='coerce').astype(int)
        
        # Filtrar linhas com geração válida
        df_clean = df_clean[df_clean['generation_mwh'].notna() & (df_clean['generation_mwh'] != 0)].copy()
        
        # =====================================================================
        # IMPORTANTE: Filtrar totais agregados que causariam dupla contagem
        # - fuel_code = 'ALL': total de todos os combustíveis
        # - prime_mover = 'ALL': total de todos os motores primários
        # =====================================================================
        registros_antes = len(df_clean)
        
        if 'fuel_code' in df_clean.columns:
            df_clean = df_clean[df_clean['fuel_code'] != 'ALL'].copy()
        
        if 'prime_mover' in df_clean.columns:
            df_clean = df_clean[df_clean['prime_mover'] != 'ALL'].copy()
        
        self.logger.info(f"  Filtrados {registros_antes - len(df_clean)} registros agregados (ALL)")
        
        # Agrupar fonte
        df_clean['fonte_group'] = df_clean['fuel_code'].apply(self._group_fonte)
        
        # 1. Geração por usina e ano
        gen_by_plant = df_clean.groupby(['plant_id', 'plant_name', 'state', 'ano']).agg({
            'generation_mwh': 'sum',
            'fonte_group': 'first'
        }).reset_index()
        
        # 2. Geração por fonte e ano
        gen_by_fonte = df_clean.groupby(['fonte_group', 'ano'])['generation_mwh'].sum().reset_index()
        gen_by_fonte_pivot = gen_by_fonte.pivot(
            index='ano', 
            columns='fonte_group', 
            values='generation_mwh'
        ).fillna(0) / 1e6  # Converter para TWh
        
        # 3. Geração por estado e ano
        gen_by_state = df_clean.groupby(['state', 'state_name', 'ano'])['generation_mwh'].sum().reset_index()
        
        # 4. Total nacional por ano
        gen_total = df_clean.groupby('ano')['generation_mwh'].sum() / 1e6  # TWh
        
        return {
            'raw': df_clean,
            'by_plant': gen_by_plant,
            'by_fonte': gen_by_fonte_pivot,
            'by_state': gen_by_state,
            'total': gen_total
        }
    
    def _group_fonte(self, fuel_code: str) -> str:
        """
        Mapeia código de combustível para grupo agregado.
        """
        if pd.isna(fuel_code):
            return 'Other'
        
        fuel_code = str(fuel_code).upper()
        
        for group_name, codes in self.grupos_fonte.items():
            if any(str(c).upper() in fuel_code or fuel_code in str(c).upper() for c in codes):
                return group_name
        return 'Other'
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de geração.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'by_fonte' not in data or data['by_fonte'].empty:
            return saved_paths
        
        gen_by_fonte = data['by_fonte']
        
        # Gráfico 1: Área empilhada - Geração por fonte
        fig, ax = plt.subplots(figsize=(14, 8))
        
        plot_colors = [self.cores.get(c, '#888') for c in gen_by_fonte.columns]
        gen_by_fonte.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Geração (TWh)', fontsize=12)
        ax.set_title('Geração de Energia por Fonte - EIA API (facility-fuel)',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'geracao_por_fonte')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Evolução por fonte (linhas)
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for col in gen_by_fonte.columns:
            color = self.cores.get(col, '#888')
            ax.plot(gen_by_fonte.index, gen_by_fonte[col], 
                   label=col, linewidth=2.5, marker='o', markersize=6, color=color)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Geração (TWh)', fontsize=12)
        ax.set_title('Evolução da Geração por Fonte',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'evolucao_fonte')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Total nacional
        if 'total' in data:
            fig, ax = plt.subplots(figsize=(12, 6))
            
            data['total'].plot(ax=ax, kind='bar', color='#27ae60', alpha=0.8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Geração Total (TWh)', fontsize=12)
            ax.set_title('Geração Total nos EUA',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Adicionar valores no topo das barras
            for i, (idx, val) in enumerate(data['total'].items()):
                ax.annotate(f'{val:.0f}', xy=(i, val), ha='center', va='bottom', fontsize=10)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'geracao_total')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 4: Mix percentual
        fig, ax = plt.subplots(figsize=(14, 8))
        
        gen_pct = gen_by_fonte.div(gen_by_fonte.sum(axis=1), axis=0) * 100
        gen_pct.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Participação (%)', fontsize=12)
        ax.set_title('Mix de Geração - Evolução Percentual',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 100)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'mix_percentual')
        saved_paths.append(path)
        plt.close()
        
        return saved_paths
    
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise completa.
        
        Returns:
            Dicionário com resultados
        """
        resultados = {}
        
        # 1. Buscar dados
        df_raw = self._fetch_generation_data()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API")
            return {'erro': 'Nenhum dado obtido'}
        
        # 2. Processar dados
        data = self._process_data(df_raw)
        
        # 3. Salvar dados
        if 'raw' in data:
            # Salvar dados brutos (pode ser grande)
            self.salvar_dados(data['raw'], 'geracao_raw', ['parquet'])
        
        if 'by_plant' in data:
            self.salvar_dados(data['by_plant'], 'geracao_por_usina', ['parquet', 'xlsx'])
        
        if 'by_fonte' in data:
            self.salvar_dados(data['by_fonte'].reset_index(), 'geracao_por_fonte', ['parquet', 'xlsx'])
        
        if 'by_state' in data:
            self.salvar_dados(data['by_state'], 'geracao_por_estado', ['parquet', 'xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'by_fonte' in data:
            gen_by_fonte = data['by_fonte']
            resultados['geracao_por_fonte'] = gen_by_fonte.to_dict()
            
            # Resumo
            ultimo_ano = gen_by_fonte.index.max()
            resultados['resumo'] = {
                'periodo': f"{gen_by_fonte.index.min()}-{ultimo_ano}",
                'geracao_total_twh': gen_by_fonte.loc[ultimo_ano].sum(),
                'por_fonte': gen_by_fonte.loc[ultimo_ano].to_dict()
            }
        
        if 'by_plant' in data:
            resultados['num_usinas'] = data['by_plant']['plant_id'].nunique()
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Geração total ({ultimo_ano}): {resultados['resumo']['geracao_total_twh']:.1f} TWh")
            self.logger.info(f"  Número de usinas: {resultados.get('num_usinas', 'N/A')}")
            self.logger.info("")
            self.logger.info("  Por fonte:")
            for fonte, gen in sorted(resultados['resumo']['por_fonte'].items(), 
                                    key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {fonte}: {gen:.1f} TWh")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = GeracaoAnalise()
    analise.run()


"""
ANÁLISE: Geração de Energia por Usina
======================================

Busca e processa dados de geração de energia por usina nos EUA
usando a API EIA (facility-fuel).

Fonte: EIA API v2 - Form EIA-923

Uso:
    python -m analises.geracao.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests
import pandas as pd
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class GeracaoAnalise(BaseAnalise):
    """
    Análise de geração de energia por usina.
    
    Busca dados da API EIA (facility-fuel) para construir
    série temporal de geração por usina, tecnologia e estado.
    """
    
    NOME = "geracao"
    VERSAO = "1.0.0"
    DESCRICAO = "Geração de energia por usina nos EUA (EIA API facility-fuel)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'geracao'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_fonte = self.config.get('parametros', {}).get('grupos_fonte', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_generation_data(self) -> pd.DataFrame:
        """
        Busca dados de geração da API EIA.
        
        Returns:
            DataFrame com dados de geração por usina
        """
        self.logger.info("Buscando dados de geração da API EIA...")
        
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/facility-fuel/data')
        url = f"{base_url}{endpoint}"
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        ano_inicio = periodo.get('inicio', 2020)
        ano_fim = periodo.get('fim', 2024)
        frequencia = filtros.get('frequencia', 'annual')
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        
        # Buscar dados ano a ano
        for ano in range(ano_inicio, ano_fim + 1):
            self.logger.info(f"  Buscando ano {ano}...")
            
            offset = 0
            ano_data = []
            
            while True:
                params = {
                    'api_key': self.api_key,
                    'frequency': frequencia,
                    'data[0]': 'generation',
                    'start': str(ano),
                    'end': str(ano),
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
                    self.logger.error(f"Erro na requisição: {e}")
                    break
                
                if 'response' not in data or 'data' not in data['response']:
                    break
                
                records = data['response']['data']
                if not records:
                    break
                
                ano_data.extend(records)
                total = int(data['response'].get('total', len(ano_data)))
                
                self.logger.debug(f"    {len(ano_data)}/{total} registros")
                
                if len(ano_data) >= total:
                    break
                
                offset += len(records)
            
            self.logger.info(f"    {ano}: {len(ano_data)} registros")
            all_data.extend(ano_data)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"Total de registros obtidos: {len(df)}")
        
        return df
    
    def _process_data(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Processa dados brutos de geração.
        
        Args:
            df: DataFrame bruto da API
            
        Returns:
            Dicionário com DataFrames processados
        """
        self.logger.info("Processando dados...")
        
        if df.empty:
            return {}
        
        # Renomear colunas
        col_map = {
            'period': 'ano',
            'plantCode': 'plant_id',
            'plantName': 'plant_name',
            'state': 'state',
            'stateDescription': 'state_name',
            'fuel2002': 'fuel_code',
            'fuelTypeDescription': 'fuel_name',
            'primeMover': 'prime_mover',
            'generation': 'generation_mwh'
        }
        
        df_clean = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        
        # Converter tipos
        if 'generation_mwh' in df_clean.columns:
            df_clean['generation_mwh'] = pd.to_numeric(df_clean['generation_mwh'], errors='coerce')
        
        if 'ano' in df_clean.columns:
            df_clean['ano'] = pd.to_numeric(df_clean['ano'], errors='coerce').astype(int)
        
        # Filtrar linhas com geração válida
        df_clean = df_clean[df_clean['generation_mwh'].notna() & (df_clean['generation_mwh'] != 0)].copy()
        
        # =====================================================================
        # IMPORTANTE: Filtrar totais agregados que causariam dupla contagem
        # - fuel_code = 'ALL': total de todos os combustíveis
        # - prime_mover = 'ALL': total de todos os motores primários
        # =====================================================================
        registros_antes = len(df_clean)
        
        if 'fuel_code' in df_clean.columns:
            df_clean = df_clean[df_clean['fuel_code'] != 'ALL'].copy()
        
        if 'prime_mover' in df_clean.columns:
            df_clean = df_clean[df_clean['prime_mover'] != 'ALL'].copy()
        
        self.logger.info(f"  Filtrados {registros_antes - len(df_clean)} registros agregados (ALL)")
        
        # Agrupar fonte
        df_clean['fonte_group'] = df_clean['fuel_code'].apply(self._group_fonte)
        
        # 1. Geração por usina e ano
        gen_by_plant = df_clean.groupby(['plant_id', 'plant_name', 'state', 'ano']).agg({
            'generation_mwh': 'sum',
            'fonte_group': 'first'
        }).reset_index()
        
        # 2. Geração por fonte e ano
        gen_by_fonte = df_clean.groupby(['fonte_group', 'ano'])['generation_mwh'].sum().reset_index()
        gen_by_fonte_pivot = gen_by_fonte.pivot(
            index='ano', 
            columns='fonte_group', 
            values='generation_mwh'
        ).fillna(0) / 1e6  # Converter para TWh
        
        # 3. Geração por estado e ano
        gen_by_state = df_clean.groupby(['state', 'state_name', 'ano'])['generation_mwh'].sum().reset_index()
        
        # 4. Total nacional por ano
        gen_total = df_clean.groupby('ano')['generation_mwh'].sum() / 1e6  # TWh
        
        return {
            'raw': df_clean,
            'by_plant': gen_by_plant,
            'by_fonte': gen_by_fonte_pivot,
            'by_state': gen_by_state,
            'total': gen_total
        }
    
    def _group_fonte(self, fuel_code: str) -> str:
        """
        Mapeia código de combustível para grupo agregado.
        """
        if pd.isna(fuel_code):
            return 'Other'
        
        fuel_code = str(fuel_code).upper()
        
        for group_name, codes in self.grupos_fonte.items():
            if any(str(c).upper() in fuel_code or fuel_code in str(c).upper() for c in codes):
                return group_name
        return 'Other'
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de geração.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'by_fonte' not in data or data['by_fonte'].empty:
            return saved_paths
        
        gen_by_fonte = data['by_fonte']
        
        # Gráfico 1: Área empilhada - Geração por fonte
        fig, ax = plt.subplots(figsize=(14, 8))
        
        plot_colors = [self.cores.get(c, '#888') for c in gen_by_fonte.columns]
        gen_by_fonte.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Geração (TWh)', fontsize=12)
        ax.set_title('Geração de Energia por Fonte - EIA API (facility-fuel)',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'geracao_por_fonte')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Evolução por fonte (linhas)
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for col in gen_by_fonte.columns:
            color = self.cores.get(col, '#888')
            ax.plot(gen_by_fonte.index, gen_by_fonte[col], 
                   label=col, linewidth=2.5, marker='o', markersize=6, color=color)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Geração (TWh)', fontsize=12)
        ax.set_title('Evolução da Geração por Fonte',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'evolucao_fonte')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Total nacional
        if 'total' in data:
            fig, ax = plt.subplots(figsize=(12, 6))
            
            data['total'].plot(ax=ax, kind='bar', color='#27ae60', alpha=0.8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Geração Total (TWh)', fontsize=12)
            ax.set_title('Geração Total nos EUA',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Adicionar valores no topo das barras
            for i, (idx, val) in enumerate(data['total'].items()):
                ax.annotate(f'{val:.0f}', xy=(i, val), ha='center', va='bottom', fontsize=10)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'geracao_total')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 4: Mix percentual
        fig, ax = plt.subplots(figsize=(14, 8))
        
        gen_pct = gen_by_fonte.div(gen_by_fonte.sum(axis=1), axis=0) * 100
        gen_pct.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Participação (%)', fontsize=12)
        ax.set_title('Mix de Geração - Evolução Percentual',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 100)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'mix_percentual')
        saved_paths.append(path)
        plt.close()
        
        return saved_paths
    
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise completa.
        
        Returns:
            Dicionário com resultados
        """
        resultados = {}
        
        # 1. Buscar dados
        df_raw = self._fetch_generation_data()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API")
            return {'erro': 'Nenhum dado obtido'}
        
        # 2. Processar dados
        data = self._process_data(df_raw)
        
        # 3. Salvar dados
        if 'raw' in data:
            # Salvar dados brutos (pode ser grande)
            self.salvar_dados(data['raw'], 'geracao_raw', ['parquet'])
        
        if 'by_plant' in data:
            self.salvar_dados(data['by_plant'], 'geracao_por_usina', ['parquet', 'xlsx'])
        
        if 'by_fonte' in data:
            self.salvar_dados(data['by_fonte'].reset_index(), 'geracao_por_fonte', ['parquet', 'xlsx'])
        
        if 'by_state' in data:
            self.salvar_dados(data['by_state'], 'geracao_por_estado', ['parquet', 'xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'by_fonte' in data:
            gen_by_fonte = data['by_fonte']
            resultados['geracao_por_fonte'] = gen_by_fonte.to_dict()
            
            # Resumo
            ultimo_ano = gen_by_fonte.index.max()
            resultados['resumo'] = {
                'periodo': f"{gen_by_fonte.index.min()}-{ultimo_ano}",
                'geracao_total_twh': gen_by_fonte.loc[ultimo_ano].sum(),
                'por_fonte': gen_by_fonte.loc[ultimo_ano].to_dict()
            }
        
        if 'by_plant' in data:
            resultados['num_usinas'] = data['by_plant']['plant_id'].nunique()
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Geração total ({ultimo_ano}): {resultados['resumo']['geracao_total_twh']:.1f} TWh")
            self.logger.info(f"  Número de usinas: {resultados.get('num_usinas', 'N/A')}")
            self.logger.info("")
            self.logger.info("  Por fonte:")
            for fonte, gen in sorted(resultados['resumo']['por_fonte'].items(), 
                                    key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {fonte}: {gen:.1f} TWh")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = GeracaoAnalise()
    analise.run()

