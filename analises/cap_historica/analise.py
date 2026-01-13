#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Capacidade Histórica por Usina
========================================

Busca e processa dados históricos de capacidade instalada por usina nos EUA
usando a API EIA (operating-generator-capacity).

Fonte: EIA API v2 - Forms EIA-860, EIA-860M

Uso:
    python -m analises.cap_historica.analise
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


class CapacidadeHistoricaAnalise(BaseAnalise):
    """
    Análise de capacidade histórica por usina.
    
    Busca dados da API EIA (operating-generator-capacity) para construir
    série temporal de capacidade instalada por usina, tecnologia e estado.
    """
    
    NOME = "cap_historica"
    VERSAO = "1.0.0"
    DESCRICAO = "Capacidade histórica por usina nos EUA (EIA API)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'cap_historica'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_tecnologia = self.config.get('parametros', {}).get('grupos_tecnologia', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_capacity_data(self) -> pd.DataFrame:
        """
        Busca dados de capacidade da API EIA.
        
        Returns:
            DataFrame com dados de capacidade por gerador
        """
        self.logger.info("Buscando dados de capacidade da API EIA...")
        
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/operating-generator-capacity/data')
        url = f"{base_url}{endpoint}"
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        ano_inicio = periodo.get('inicio', 2020)
        ano_fim = periodo.get('fim', 2024)
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        
        # Buscar dados ano a ano para evitar timeout
        for ano in range(ano_inicio, ano_fim + 1):
            self.logger.info(f"  Buscando ano {ano}...")
            
            offset = 0
            ano_data = []
            
            while True:
                params = {
                    'api_key': self.api_key,
                    'data[0]': 'nameplate-capacity-mw',
                    'start': f'{ano}-01',
                    'end': f'{ano}-12',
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
        Processa dados brutos de capacidade.
        
        IMPORTANTE: Os dados são mensais. Para evitar dupla contagem, pegamos
        apenas o ÚLTIMO MÊS de cada ano como snapshot da capacidade.
        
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
            'period': 'periodo',
            'plantid': 'plant_id',
            'plantName': 'plant_name',
            'generatorid': 'generator_id',
            'stateid': 'state',
            'stateName': 'state_name',
            'technology': 'technology',
            'nameplate-capacity-mw': 'capacity_mw',
            'balancing_authority_code': 'ba_code',
            'status': 'status'
        }
        
        df_clean = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        
        # Converter tipos
        if 'capacity_mw' in df_clean.columns:
            df_clean['capacity_mw'] = pd.to_numeric(df_clean['capacity_mw'], errors='coerce')
        
        # Extrair ano e mês do período
        if 'periodo' in df_clean.columns:
            df_clean['ano'] = df_clean['periodo'].str[:4].astype(int)
            df_clean['mes'] = df_clean['periodo'].str[5:7].astype(int)
        
        # Filtrar apenas status operacional
        if 'status' in df_clean.columns:
            df_clean = df_clean[df_clean['status'] == 'OP'].copy()
        
        # Agrupar tecnologia
        df_clean['tech_group'] = df_clean['technology'].apply(self._group_technology)
        
        # =====================================================================
        # IMPORTANTE: Pegar apenas o ÚLTIMO MÊS de cada ano (snapshot)
        # Isso evita dupla contagem ao somar dados mensais
        # =====================================================================
        self.logger.info("  Selecionando snapshot (último mês de cada ano)...")
        
        # Encontrar o último mês disponível para cada ano
        ultimo_mes_por_ano = df_clean.groupby('ano')['mes'].max().reset_index()
        ultimo_mes_por_ano.columns = ['ano', 'ultimo_mes']
        
        self.logger.info(f"  Últimos meses por ano: {dict(zip(ultimo_mes_por_ano['ano'], ultimo_mes_por_ano['ultimo_mes']))}")
        
        # Filtrar apenas registros do último mês de cada ano
        df_clean = df_clean.merge(ultimo_mes_por_ano, on='ano')
        df_snapshot = df_clean[df_clean['mes'] == df_clean['ultimo_mes']].copy()
        
        self.logger.info(f"  Registros após filtro de snapshot: {len(df_snapshot)} (de {len(df_clean)})")
        
        # 1. Capacidade por usina e ano (soma de geradores da mesma usina)
        cap_by_plant = df_snapshot.groupby(['plant_id', 'plant_name', 'state', 'ano']).agg({
            'capacity_mw': 'sum',
            'tech_group': 'first'
        }).reset_index()
        
        # 2. Capacidade por tecnologia e ano
        cap_by_tech = df_snapshot.groupby(['tech_group', 'ano'])['capacity_mw'].sum().reset_index()
        cap_by_tech_pivot = cap_by_tech.pivot(
            index='ano', 
            columns='tech_group', 
            values='capacity_mw'
        ).fillna(0) / 1000  # Converter para GW
        
        # 3. Capacidade por estado e ano
        cap_by_state = df_snapshot.groupby(['state', 'state_name', 'ano'])['capacity_mw'].sum().reset_index()
        
        # 4. Total nacional por ano
        cap_total = df_snapshot.groupby('ano')['capacity_mw'].sum() / 1000  # GW
        
        return {
            'raw': df_snapshot,
            'by_plant': cap_by_plant,
            'by_tech': cap_by_tech_pivot,
            'by_state': cap_by_state,
            'total': cap_total
        }
    
    def _group_technology(self, tech: str) -> str:
        """
        Mapeia tecnologia detalhada para grupo agregado.
        """
        if pd.isna(tech):
            return 'Other'
        
        for group_name, techs in self.grupos_tecnologia.items():
            if any(t.lower() in str(tech).lower() for t in techs):
                return group_name
        return 'Other'
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de capacidade.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'by_tech' not in data or data['by_tech'].empty:
            return saved_paths
        
        cap_by_tech = data['by_tech']
        
        # Gráfico 1: Área empilhada - Capacidade por tecnologia
        fig, ax = plt.subplots(figsize=(14, 8))
        
        plot_colors = [self.cores.get(c, '#888') for c in cap_by_tech.columns]
        cap_by_tech.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Capacidade Instalada por Tecnologia - EIA API (operating-generator-capacity)',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_por_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Evolução por tecnologia (linhas)
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for col in cap_by_tech.columns:
            color = self.cores.get(col, '#888')
            ax.plot(cap_by_tech.index, cap_by_tech[col], 
                   label=col, linewidth=2.5, marker='o', markersize=6, color=color)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Evolução da Capacidade por Tecnologia',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'evolucao_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Total nacional
        if 'total' in data:
            fig, ax = plt.subplots(figsize=(12, 6))
            
            data['total'].plot(ax=ax, kind='bar', color='#3498db', alpha=0.8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Capacidade Total (GW)', fontsize=12)
            ax.set_title('Capacidade Instalada Total nos EUA',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Adicionar valores no topo das barras
            for i, (idx, val) in enumerate(data['total'].items()):
                ax.annotate(f'{val:.0f}', xy=(i, val), ha='center', va='bottom', fontsize=10)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'capacidade_total')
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
        df_raw = self._fetch_capacity_data()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API")
            return {'erro': 'Nenhum dado obtido'}
        
        # 2. Processar dados
        data = self._process_data(df_raw)
        
        # 3. Salvar dados
        if 'raw' in data:
            # Salvar amostra dos dados brutos (muito grande para salvar tudo)
            self.salvar_dados(data['raw'].head(10000), 'capacidade_raw_sample', ['parquet'])
        
        if 'by_plant' in data:
            self.salvar_dados(data['by_plant'], 'capacidade_por_usina', ['parquet', 'xlsx'])
        
        if 'by_tech' in data:
            self.salvar_dados(data['by_tech'].reset_index(), 'capacidade_por_tecnologia', ['parquet', 'xlsx'])
        
        if 'by_state' in data:
            self.salvar_dados(data['by_state'], 'capacidade_por_estado', ['parquet', 'xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'by_tech' in data:
            cap_by_tech = data['by_tech']
            resultados['capacidade_por_tecnologia'] = cap_by_tech.to_dict()
            
            # Resumo
            ultimo_ano = cap_by_tech.index.max()
            resultados['resumo'] = {
                'periodo': f"{cap_by_tech.index.min()}-{ultimo_ano}",
                'capacidade_total_gw': cap_by_tech.loc[ultimo_ano].sum(),
                'por_tecnologia': cap_by_tech.loc[ultimo_ano].to_dict()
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
            self.logger.info(f"  Capacidade total ({ultimo_ano}): {resultados['resumo']['capacidade_total_gw']:.1f} GW")
            self.logger.info(f"  Número de usinas: {resultados.get('num_usinas', 'N/A')}")
            self.logger.info("")
            self.logger.info("  Por tecnologia:")
            for tech, cap in sorted(resultados['resumo']['por_tecnologia'].items(), 
                                   key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {tech}: {cap:.1f} GW")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CapacidadeHistoricaAnalise()
    analise.run()


"""
ANÁLISE: Capacidade Histórica por Usina
========================================

Busca e processa dados históricos de capacidade instalada por usina nos EUA
usando a API EIA (operating-generator-capacity).

Fonte: EIA API v2 - Forms EIA-860, EIA-860M

Uso:
    python -m analises.cap_historica.analise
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


class CapacidadeHistoricaAnalise(BaseAnalise):
    """
    Análise de capacidade histórica por usina.
    
    Busca dados da API EIA (operating-generator-capacity) para construir
    série temporal de capacidade instalada por usina, tecnologia e estado.
    """
    
    NOME = "cap_historica"
    VERSAO = "1.0.0"
    DESCRICAO = "Capacidade histórica por usina nos EUA (EIA API)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'cap_historica'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_tecnologia = self.config.get('parametros', {}).get('grupos_tecnologia', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_capacity_data(self) -> pd.DataFrame:
        """
        Busca dados de capacidade da API EIA.
        
        Returns:
            DataFrame com dados de capacidade por gerador
        """
        self.logger.info("Buscando dados de capacidade da API EIA...")
        
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/operating-generator-capacity/data')
        url = f"{base_url}{endpoint}"
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        ano_inicio = periodo.get('inicio', 2020)
        ano_fim = periodo.get('fim', 2024)
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        
        # Buscar dados ano a ano para evitar timeout
        for ano in range(ano_inicio, ano_fim + 1):
            self.logger.info(f"  Buscando ano {ano}...")
            
            offset = 0
            ano_data = []
            
            while True:
                params = {
                    'api_key': self.api_key,
                    'data[0]': 'nameplate-capacity-mw',
                    'start': f'{ano}-01',
                    'end': f'{ano}-12',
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
        Processa dados brutos de capacidade.
        
        IMPORTANTE: Os dados são mensais. Para evitar dupla contagem, pegamos
        apenas o ÚLTIMO MÊS de cada ano como snapshot da capacidade.
        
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
            'period': 'periodo',
            'plantid': 'plant_id',
            'plantName': 'plant_name',
            'generatorid': 'generator_id',
            'stateid': 'state',
            'stateName': 'state_name',
            'technology': 'technology',
            'nameplate-capacity-mw': 'capacity_mw',
            'balancing_authority_code': 'ba_code',
            'status': 'status'
        }
        
        df_clean = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        
        # Converter tipos
        if 'capacity_mw' in df_clean.columns:
            df_clean['capacity_mw'] = pd.to_numeric(df_clean['capacity_mw'], errors='coerce')
        
        # Extrair ano e mês do período
        if 'periodo' in df_clean.columns:
            df_clean['ano'] = df_clean['periodo'].str[:4].astype(int)
            df_clean['mes'] = df_clean['periodo'].str[5:7].astype(int)
        
        # Filtrar apenas status operacional
        if 'status' in df_clean.columns:
            df_clean = df_clean[df_clean['status'] == 'OP'].copy()
        
        # Agrupar tecnologia
        df_clean['tech_group'] = df_clean['technology'].apply(self._group_technology)
        
        # =====================================================================
        # IMPORTANTE: Pegar apenas o ÚLTIMO MÊS de cada ano (snapshot)
        # Isso evita dupla contagem ao somar dados mensais
        # =====================================================================
        self.logger.info("  Selecionando snapshot (último mês de cada ano)...")
        
        # Encontrar o último mês disponível para cada ano
        ultimo_mes_por_ano = df_clean.groupby('ano')['mes'].max().reset_index()
        ultimo_mes_por_ano.columns = ['ano', 'ultimo_mes']
        
        self.logger.info(f"  Últimos meses por ano: {dict(zip(ultimo_mes_por_ano['ano'], ultimo_mes_por_ano['ultimo_mes']))}")
        
        # Filtrar apenas registros do último mês de cada ano
        df_clean = df_clean.merge(ultimo_mes_por_ano, on='ano')
        df_snapshot = df_clean[df_clean['mes'] == df_clean['ultimo_mes']].copy()
        
        self.logger.info(f"  Registros após filtro de snapshot: {len(df_snapshot)} (de {len(df_clean)})")
        
        # 1. Capacidade por usina e ano (soma de geradores da mesma usina)
        cap_by_plant = df_snapshot.groupby(['plant_id', 'plant_name', 'state', 'ano']).agg({
            'capacity_mw': 'sum',
            'tech_group': 'first'
        }).reset_index()
        
        # 2. Capacidade por tecnologia e ano
        cap_by_tech = df_snapshot.groupby(['tech_group', 'ano'])['capacity_mw'].sum().reset_index()
        cap_by_tech_pivot = cap_by_tech.pivot(
            index='ano', 
            columns='tech_group', 
            values='capacity_mw'
        ).fillna(0) / 1000  # Converter para GW
        
        # 3. Capacidade por estado e ano
        cap_by_state = df_snapshot.groupby(['state', 'state_name', 'ano'])['capacity_mw'].sum().reset_index()
        
        # 4. Total nacional por ano
        cap_total = df_snapshot.groupby('ano')['capacity_mw'].sum() / 1000  # GW
        
        return {
            'raw': df_snapshot,
            'by_plant': cap_by_plant,
            'by_tech': cap_by_tech_pivot,
            'by_state': cap_by_state,
            'total': cap_total
        }
    
    def _group_technology(self, tech: str) -> str:
        """
        Mapeia tecnologia detalhada para grupo agregado.
        """
        if pd.isna(tech):
            return 'Other'
        
        for group_name, techs in self.grupos_tecnologia.items():
            if any(t.lower() in str(tech).lower() for t in techs):
                return group_name
        return 'Other'
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de capacidade.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'by_tech' not in data or data['by_tech'].empty:
            return saved_paths
        
        cap_by_tech = data['by_tech']
        
        # Gráfico 1: Área empilhada - Capacidade por tecnologia
        fig, ax = plt.subplots(figsize=(14, 8))
        
        plot_colors = [self.cores.get(c, '#888') for c in cap_by_tech.columns]
        cap_by_tech.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Capacidade Instalada por Tecnologia - EIA API (operating-generator-capacity)',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_por_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Evolução por tecnologia (linhas)
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for col in cap_by_tech.columns:
            color = self.cores.get(col, '#888')
            ax.plot(cap_by_tech.index, cap_by_tech[col], 
                   label=col, linewidth=2.5, marker='o', markersize=6, color=color)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Evolução da Capacidade por Tecnologia',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'evolucao_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Total nacional
        if 'total' in data:
            fig, ax = plt.subplots(figsize=(12, 6))
            
            data['total'].plot(ax=ax, kind='bar', color='#3498db', alpha=0.8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Capacidade Total (GW)', fontsize=12)
            ax.set_title('Capacidade Instalada Total nos EUA',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Adicionar valores no topo das barras
            for i, (idx, val) in enumerate(data['total'].items()):
                ax.annotate(f'{val:.0f}', xy=(i, val), ha='center', va='bottom', fontsize=10)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'capacidade_total')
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
        df_raw = self._fetch_capacity_data()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API")
            return {'erro': 'Nenhum dado obtido'}
        
        # 2. Processar dados
        data = self._process_data(df_raw)
        
        # 3. Salvar dados
        if 'raw' in data:
            # Salvar amostra dos dados brutos (muito grande para salvar tudo)
            self.salvar_dados(data['raw'].head(10000), 'capacidade_raw_sample', ['parquet'])
        
        if 'by_plant' in data:
            self.salvar_dados(data['by_plant'], 'capacidade_por_usina', ['parquet', 'xlsx'])
        
        if 'by_tech' in data:
            self.salvar_dados(data['by_tech'].reset_index(), 'capacidade_por_tecnologia', ['parquet', 'xlsx'])
        
        if 'by_state' in data:
            self.salvar_dados(data['by_state'], 'capacidade_por_estado', ['parquet', 'xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'by_tech' in data:
            cap_by_tech = data['by_tech']
            resultados['capacidade_por_tecnologia'] = cap_by_tech.to_dict()
            
            # Resumo
            ultimo_ano = cap_by_tech.index.max()
            resultados['resumo'] = {
                'periodo': f"{cap_by_tech.index.min()}-{ultimo_ano}",
                'capacidade_total_gw': cap_by_tech.loc[ultimo_ano].sum(),
                'por_tecnologia': cap_by_tech.loc[ultimo_ano].to_dict()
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
            self.logger.info(f"  Capacidade total ({ultimo_ano}): {resultados['resumo']['capacidade_total_gw']:.1f} GW")
            self.logger.info(f"  Número de usinas: {resultados.get('num_usinas', 'N/A')}")
            self.logger.info("")
            self.logger.info("  Por tecnologia:")
            for tech, cap in sorted(resultados['resumo']['por_tecnologia'].items(), 
                                   key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {tech}: {cap:.1f} GW")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CapacidadeHistoricaAnalise()
    analise.run()

