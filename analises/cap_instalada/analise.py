#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Capacidade Instalada Histórica
========================================

Computa a série temporal da capacidade instalada nos Estados Unidos
por fonte de energia por ano (1990-2024).

Fonte: EIA - U.S. Energy Information Administration
Endpoint: electricity/state-electricity-profiles/capability

Uso:
    python -m analises.cap_instalada.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List

import requests
import pandas as pd
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class CapacidadeInstaladaAnalise(BaseAnalise):
    """
    Análise de capacidade instalada histórica nos EUA.
    
    Coleta dados da API EIA e processa série temporal de capacidade
    por fonte de energia.
    """
    
    NOME = "cap_instalada"
    VERSAO = "1.0.0"
    DESCRICAO = "Capacidade instalada histórica nos EUA por fonte (1990-2024)"
    
    def __init__(self):
        super().__init__()
        
        # Configurações específicas
        self.api_key = os.environ.get(
            self.config.get('parametros', {}).get('api_key_env', 'EIA_API_KEY'),
            self.config.get('parametros', {}).get('api_key_default', '')
        )
        self.base_url = 'https://api.eia.gov/v2/'
        
        # Cores para gráficos
        self.cores = self.config.get('outputs', {}).get('cores', {})
    
    def _fetch_data(self) -> pd.DataFrame:
        """
        Busca dados de capacidade da API EIA.
        
        Returns:
            DataFrame com dados brutos da API
        """
        filtros = self.config.get('filtros', {})
        parametros = self.config.get('parametros', {})
        
        start_year = filtros.get('periodo', {}).get('inicio', 1990)
        end_year = filtros.get('periodo', {}).get('fim', 2024)
        
        endpoint = 'electricity/state-electricity-profiles/capability/data'
        url = f'{self.base_url}{endpoint}'
        
        all_data = []
        offset = 0
        length = parametros.get('page_size', 5000)
        timeout = parametros.get('timeout', 120)
        
        self.logger.info(f"Buscando dados de capacidade ({start_year}-{end_year})...")
        
        while True:
            params = {
                'api_key': self.api_key,
                'frequency': 'annual',
                'data[0]': 'capability',
                'start': str(start_year),
                'end': str(end_year),
                'sort[0][column]': 'period',
                'sort[0][direction]': 'asc',
                'offset': offset,
                'length': length
            }
            
            response = requests.get(url, params=params, timeout=timeout)
            
            if response.status_code != 200:
                self.logger.error(f"Erro na API: {response.status_code}")
                break
            
            data = response.json()
            
            if 'response' not in data or 'data' not in data['response']:
                break
            
            records = data['response']['data']
            if not records:
                break
            
            all_data.extend(records)
            total = int(data['response'].get('total', len(all_data)))
            
            self.logger.debug(f"  Obtidos {len(all_data)} de {total} registros...")
            
            if len(all_data) >= total:
                break
            
            offset += len(records)
        
        df = pd.DataFrame(all_data) if all_data else pd.DataFrame()
        self.logger.info(f"Total de registros obtidos: {len(df)}")
        
        return df
    
    def _process_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Processa dados aplicando filtros documentados.
        
        IMPORTANTE: Filtros para evitar dupla contagem:
        - stateDescription = "United States" (total nacional)
        - producerTypeDescription = "All sectors" (total produtores)
        - Excluir subtipos (fontes com " - " no nome)
        
        Args:
            df: DataFrame bruto
            
        Returns:
            DataFrame pivotado por ano x fonte
        """
        self.logger.info("Processando dados...")
        filtros = self.config.get('filtros', {})
        
        # Converter capacidade
        df['capability'] = pd.to_numeric(df['capability'], errors='coerce')
        
        # Filtro geográfico
        state_filter = filtros.get('geografico', {}).get('state_description', 'United States')
        self.logger.debug(f"  Filtro geográfico: {state_filter}")
        
        # Filtro produtor
        producer_filter = filtros.get('produtor', {}).get('producer_type_description', 'All sectors')
        self.logger.debug(f"  Filtro produtor: {producer_filter}")
        
        df_filtered = df[
            (df['stateDescription'] == state_filter) & 
            (df['producerTypeDescription'] == producer_filter)
        ].copy()
        
        self.logger.info(f"Registros após filtros: {len(df_filtered)}")
        
        # Renomear colunas
        df_filtered = df_filtered.rename(columns={
            'period': 'year',
            'capability': 'capacity_mw',
            'energySourceDescription': 'source_name',
        })
        
        df_filtered['year'] = pd.to_numeric(df_filtered['year'], errors='coerce')
        
        # Excluir subtipos (evitar dupla contagem)
        if filtros.get('fontes_energia', {}).get('excluir_subtipos', True):
            df_filtered = df_filtered[~df_filtered['source_name'].str.contains(' - ', na=False)]
            self.logger.debug("  Subtipos de fontes excluídos")
        
        # Excluir categoria "All"
        if filtros.get('fontes_energia', {}).get('excluir_total', True):
            df_filtered = df_filtered[df_filtered['source_name'] != 'All']
        
        self.logger.info(f"Fontes identificadas: {df_filtered['source_name'].unique().tolist()}")
        
        # Pivot
        capacity_pivot = df_filtered.pivot(
            index='year',
            columns='source_name',
            values='capacity_mw'
        ).fillna(0).sort_index()
        
        return capacity_pivot
    
    def _validate_data(self, df: pd.DataFrame) -> bool:
        """
        Valida dados processados conforme regras do config.
        
        Args:
            df: DataFrame processado
            
        Returns:
            True se válido, False caso contrário
        """
        validacao = self.config.get('validacao', {})
        valid = True
        
        # Verificar capacidade total 2024
        if 2024 in df.index:
            total_2024_gw = df.loc[2024].sum() / 1000
            min_gw = validacao.get('capacidade_total_2024_min_gw', 0)
            max_gw = validacao.get('capacidade_total_2024_max_gw', float('inf'))
            
            if not (min_gw <= total_2024_gw <= max_gw):
                self.logger.warning(
                    f"Capacidade 2024 ({total_2024_gw:.1f} GW) fora do esperado "
                    f"({min_gw}-{max_gw} GW)"
                )
                valid = False
            else:
                self.logger.info(f"Capacidade 2024: {total_2024_gw:.1f} GW (válido)")
        
        # Verificar anos obrigatórios
        anos_obrigatorios = validacao.get('anos_obrigatorios', [])
        anos_faltantes = [a for a in anos_obrigatorios if a not in df.index]
        
        if anos_faltantes:
            self.logger.warning(f"Anos faltantes: {anos_faltantes}")
            valid = False
        
        return valid
    
    def _create_visualizations(self, df: pd.DataFrame) -> List[Path]:
        """
        Cria gráficos de visualização.
        
        Args:
            df: DataFrame processado
            
        Returns:
            Lista de paths dos gráficos salvos
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        # Ordenar colunas por capacidade no último ano
        last_year = df.index.max()
        col_order = df.loc[last_year].sort_values(ascending=False).index.tolist()
        df_ordered = df[col_order]
        
        plot_colors = [self.cores.get(c, '#888888') for c in col_order]
        
        # Gráfico 1: Área empilhada
        fig, ax = plt.subplots(figsize=(14, 8))
        df_ordered.plot.area(ax=ax, color=plot_colors, alpha=0.85, linewidth=0.5)
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Capacidade Instalada de Geração nos EUA por Fonte (1990-2024)', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1000:,.0f}'))
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_area_empilhada')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Linhas top 8 fontes
        fig, ax = plt.subplots(figsize=(14, 8))
        for i, col in enumerate(col_order[:8]):
            color = self.cores.get(col, f'C{i}')
            ax.plot(df.index, df[col]/1000, label=col, linewidth=2.5,
                   marker='o', markersize=4, color=color)
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Evolução da Capacidade por Fonte nos EUA (Top 8)', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=10)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_evolucao_fontes')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Participação percentual
        fig, ax = plt.subplots(figsize=(14, 8))
        df_pct = df.div(df.sum(axis=1), axis=0) * 100
        df_pct_ordered = df_pct[col_order]
        df_pct_ordered.plot.area(ax=ax, color=plot_colors, alpha=0.85, linewidth=0.5)
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Participação (%)', fontsize=12)
        ax.set_title('Mix de Capacidade Instalada nos EUA - Evolução Percentual', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')
        ax.set_ylim(0, 100)
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_percentual')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 4: Barras comparativas
        fig, ax = plt.subplots(figsize=(12, 8))
        first_year = df.index.min()
        comparison = pd.DataFrame({
            str(first_year): df.loc[first_year] / 1000,
            str(last_year): df.loc[last_year] / 1000
        }).loc[col_order[:10]]
        
        x = range(len(comparison))
        width = 0.35
        ax.bar([i - width/2 for i in x], comparison[str(first_year)], width,
              label=str(first_year), color='#3498db', alpha=0.8)
        ax.bar([i + width/2 for i in x], comparison[str(last_year)], width,
              label=str(last_year), color='#e74c3c', alpha=0.8)
        ax.set_xlabel('Fonte de Energia', fontsize=12)
        ax.set_ylabel('Capacidade (GW)', fontsize=12)
        ax.set_title(f'Comparação de Capacidade: {first_year} vs {last_year}', 
                    fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(comparison.index, rotation=45, ha='right')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_comparacao')
        saved_paths.append(path)
        plt.close()
        
        return saved_paths
    
    def _create_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cria tabela resumo da análise.
        
        Args:
            df: DataFrame processado
            
        Returns:
            DataFrame com resumo
        """
        last_year = df.index.max()
        first_year = df.index.min()
        
        first_values = df.loc[first_year]
        last_values = df.loc[last_year]
        
        variation_pct = []
        for col in df.columns:
            if first_values[col] > 0:
                pct = ((last_values[col] / first_values[col]) - 1) * 100
            else:
                pct = float('inf') if last_values[col] > 0 else 0
            variation_pct.append(pct)
        
        summary = pd.DataFrame({
            'Fonte': df.columns,
            f'Capacidade {first_year} (GW)': (first_values / 1000).round(1).values,
            f'Capacidade {last_year} (GW)': (last_values / 1000).round(1).values,
            'Variação (GW)': ((last_values - first_values) / 1000).round(1).values,
            'Variação (%)': [f'{v:.1f}' if v != float('inf') else 'Novo' for v in variation_pct],
            f'Share {last_year} (%)': ((last_values / last_values.sum()) * 100).round(1).values
        }).sort_values(f'Capacidade {last_year} (GW)', ascending=False)
        
        return summary
    
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise completa.
        
        Returns:
            Dicionário com resultados
        """
        resultados = {}
        
        # 1. Buscar dados
        df_raw = self._fetch_data()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API!")
            return {'erro': 'Sem dados'}
        
        # Salvar dados brutos
        self.salvar_dados(df_raw, 'capacity_raw', ['parquet'])
        
        # 2. Processar dados
        df_processed = self._process_data(df_raw)
        
        # Salvar dados processados
        self.salvar_dados(df_processed.reset_index(), 'capacity_by_source_year', ['parquet', 'xlsx'])
        
        # 3. Validar dados
        self._validate_data(df_processed)
        
        # 4. Criar visualizações
        self._create_visualizations(df_processed)
        
        # 5. Criar resumo
        summary = self._create_summary(df_processed)
        self.salvar_dados(summary, 'resumo_capacidade', ['xlsx'])
        
        # Resultados
        last_year = df_processed.index.max()
        first_year = df_processed.index.min()
        
        resultados['periodo'] = f"{first_year}-{last_year}"
        resultados['total_registros'] = len(df_raw)
        resultados['fontes'] = list(df_processed.columns)
        resultados['capacidade_total_gw'] = {
            str(first_year): df_processed.loc[first_year].sum() / 1000,
            str(last_year): df_processed.loc[last_year].sum() / 1000
        }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("RESUMO:")
        self.logger.info(f"  Período: {first_year} a {last_year}")
        self.logger.info(f"  Fontes: {len(df_processed.columns)}")
        self.logger.info(f"  Capacidade {first_year}: {resultados['capacidade_total_gw'][str(first_year)]:.1f} GW")
        self.logger.info(f"  Capacidade {last_year}: {resultados['capacidade_total_gw'][str(last_year)]:.1f} GW")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CapacidadeInstaladaAnalise()
    analise.run()

# -*- coding: utf-8 -*-
"""
ANÁLISE: Capacidade Instalada Histórica
========================================

Computa a série temporal da capacidade instalada nos Estados Unidos
por fonte de energia por ano (1990-2024).

Fonte: EIA - U.S. Energy Information Administration
Endpoint: electricity/state-electricity-profiles/capability

Uso:
    python -m analises.cap_instalada.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List

import requests
import pandas as pd
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class CapacidadeInstaladaAnalise(BaseAnalise):
    """
    Análise de capacidade instalada histórica nos EUA.
    
    Coleta dados da API EIA e processa série temporal de capacidade
    por fonte de energia.
    """
    
    NOME = "cap_instalada"
    VERSAO = "1.0.0"
    DESCRICAO = "Capacidade instalada histórica nos EUA por fonte (1990-2024)"
    
    def __init__(self):
        super().__init__()
        
        # Configurações específicas
        self.api_key = os.environ.get(
            self.config.get('parametros', {}).get('api_key_env', 'EIA_API_KEY'),
            self.config.get('parametros', {}).get('api_key_default', '')
        )
        self.base_url = 'https://api.eia.gov/v2/'
        
        # Cores para gráficos
        self.cores = self.config.get('outputs', {}).get('cores', {})
    
    def _fetch_data(self) -> pd.DataFrame:
        """
        Busca dados de capacidade da API EIA.
        
        Returns:
            DataFrame com dados brutos da API
        """
        filtros = self.config.get('filtros', {})
        parametros = self.config.get('parametros', {})
        
        start_year = filtros.get('periodo', {}).get('inicio', 1990)
        end_year = filtros.get('periodo', {}).get('fim', 2024)
        
        endpoint = 'electricity/state-electricity-profiles/capability/data'
        url = f'{self.base_url}{endpoint}'
        
        all_data = []
        offset = 0
        length = parametros.get('page_size', 5000)
        timeout = parametros.get('timeout', 120)
        
        self.logger.info(f"Buscando dados de capacidade ({start_year}-{end_year})...")
        
        while True:
            params = {
                'api_key': self.api_key,
                'frequency': 'annual',
                'data[0]': 'capability',
                'start': str(start_year),
                'end': str(end_year),
                'sort[0][column]': 'period',
                'sort[0][direction]': 'asc',
                'offset': offset,
                'length': length
            }
            
            response = requests.get(url, params=params, timeout=timeout)
            
            if response.status_code != 200:
                self.logger.error(f"Erro na API: {response.status_code}")
                break
            
            data = response.json()
            
            if 'response' not in data or 'data' not in data['response']:
                break
            
            records = data['response']['data']
            if not records:
                break
            
            all_data.extend(records)
            total = int(data['response'].get('total', len(all_data)))
            
            self.logger.debug(f"  Obtidos {len(all_data)} de {total} registros...")
            
            if len(all_data) >= total:
                break
            
            offset += len(records)
        
        df = pd.DataFrame(all_data) if all_data else pd.DataFrame()
        self.logger.info(f"Total de registros obtidos: {len(df)}")
        
        return df
    
    def _process_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Processa dados aplicando filtros documentados.
        
        IMPORTANTE: Filtros para evitar dupla contagem:
        - stateDescription = "United States" (total nacional)
        - producerTypeDescription = "All sectors" (total produtores)
        - Excluir subtipos (fontes com " - " no nome)
        
        Args:
            df: DataFrame bruto
            
        Returns:
            DataFrame pivotado por ano x fonte
        """
        self.logger.info("Processando dados...")
        filtros = self.config.get('filtros', {})
        
        # Converter capacidade
        df['capability'] = pd.to_numeric(df['capability'], errors='coerce')
        
        # Filtro geográfico
        state_filter = filtros.get('geografico', {}).get('state_description', 'United States')
        self.logger.debug(f"  Filtro geográfico: {state_filter}")
        
        # Filtro produtor
        producer_filter = filtros.get('produtor', {}).get('producer_type_description', 'All sectors')
        self.logger.debug(f"  Filtro produtor: {producer_filter}")
        
        df_filtered = df[
            (df['stateDescription'] == state_filter) & 
            (df['producerTypeDescription'] == producer_filter)
        ].copy()
        
        self.logger.info(f"Registros após filtros: {len(df_filtered)}")
        
        # Renomear colunas
        df_filtered = df_filtered.rename(columns={
            'period': 'year',
            'capability': 'capacity_mw',
            'energySourceDescription': 'source_name',
        })
        
        df_filtered['year'] = pd.to_numeric(df_filtered['year'], errors='coerce')
        
        # Excluir subtipos (evitar dupla contagem)
        if filtros.get('fontes_energia', {}).get('excluir_subtipos', True):
            df_filtered = df_filtered[~df_filtered['source_name'].str.contains(' - ', na=False)]
            self.logger.debug("  Subtipos de fontes excluídos")
        
        # Excluir categoria "All"
        if filtros.get('fontes_energia', {}).get('excluir_total', True):
            df_filtered = df_filtered[df_filtered['source_name'] != 'All']
        
        self.logger.info(f"Fontes identificadas: {df_filtered['source_name'].unique().tolist()}")
        
        # Pivot
        capacity_pivot = df_filtered.pivot(
            index='year',
            columns='source_name',
            values='capacity_mw'
        ).fillna(0).sort_index()
        
        return capacity_pivot
    
    def _validate_data(self, df: pd.DataFrame) -> bool:
        """
        Valida dados processados conforme regras do config.
        
        Args:
            df: DataFrame processado
            
        Returns:
            True se válido, False caso contrário
        """
        validacao = self.config.get('validacao', {})
        valid = True
        
        # Verificar capacidade total 2024
        if 2024 in df.index:
            total_2024_gw = df.loc[2024].sum() / 1000
            min_gw = validacao.get('capacidade_total_2024_min_gw', 0)
            max_gw = validacao.get('capacidade_total_2024_max_gw', float('inf'))
            
            if not (min_gw <= total_2024_gw <= max_gw):
                self.logger.warning(
                    f"Capacidade 2024 ({total_2024_gw:.1f} GW) fora do esperado "
                    f"({min_gw}-{max_gw} GW)"
                )
                valid = False
            else:
                self.logger.info(f"Capacidade 2024: {total_2024_gw:.1f} GW (válido)")
        
        # Verificar anos obrigatórios
        anos_obrigatorios = validacao.get('anos_obrigatorios', [])
        anos_faltantes = [a for a in anos_obrigatorios if a not in df.index]
        
        if anos_faltantes:
            self.logger.warning(f"Anos faltantes: {anos_faltantes}")
            valid = False
        
        return valid
    
    def _create_visualizations(self, df: pd.DataFrame) -> List[Path]:
        """
        Cria gráficos de visualização.
        
        Args:
            df: DataFrame processado
            
        Returns:
            Lista de paths dos gráficos salvos
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        # Ordenar colunas por capacidade no último ano
        last_year = df.index.max()
        col_order = df.loc[last_year].sort_values(ascending=False).index.tolist()
        df_ordered = df[col_order]
        
        plot_colors = [self.cores.get(c, '#888888') for c in col_order]
        
        # Gráfico 1: Área empilhada
        fig, ax = plt.subplots(figsize=(14, 8))
        df_ordered.plot.area(ax=ax, color=plot_colors, alpha=0.85, linewidth=0.5)
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Capacidade Instalada de Geração nos EUA por Fonte (1990-2024)', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1000:,.0f}'))
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_area_empilhada')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Linhas top 8 fontes
        fig, ax = plt.subplots(figsize=(14, 8))
        for i, col in enumerate(col_order[:8]):
            color = self.cores.get(col, f'C{i}')
            ax.plot(df.index, df[col]/1000, label=col, linewidth=2.5,
                   marker='o', markersize=4, color=color)
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Evolução da Capacidade por Fonte nos EUA (Top 8)', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=10)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_evolucao_fontes')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Participação percentual
        fig, ax = plt.subplots(figsize=(14, 8))
        df_pct = df.div(df.sum(axis=1), axis=0) * 100
        df_pct_ordered = df_pct[col_order]
        df_pct_ordered.plot.area(ax=ax, color=plot_colors, alpha=0.85, linewidth=0.5)
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Participação (%)', fontsize=12)
        ax.set_title('Mix de Capacidade Instalada nos EUA - Evolução Percentual', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')
        ax.set_ylim(0, 100)
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_percentual')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 4: Barras comparativas
        fig, ax = plt.subplots(figsize=(12, 8))
        first_year = df.index.min()
        comparison = pd.DataFrame({
            str(first_year): df.loc[first_year] / 1000,
            str(last_year): df.loc[last_year] / 1000
        }).loc[col_order[:10]]
        
        x = range(len(comparison))
        width = 0.35
        ax.bar([i - width/2 for i in x], comparison[str(first_year)], width,
              label=str(first_year), color='#3498db', alpha=0.8)
        ax.bar([i + width/2 for i in x], comparison[str(last_year)], width,
              label=str(last_year), color='#e74c3c', alpha=0.8)
        ax.set_xlabel('Fonte de Energia', fontsize=12)
        ax.set_ylabel('Capacidade (GW)', fontsize=12)
        ax.set_title(f'Comparação de Capacidade: {first_year} vs {last_year}', 
                    fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(comparison.index, rotation=45, ha='right')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'capacidade_comparacao')
        saved_paths.append(path)
        plt.close()
        
        return saved_paths
    
    def _create_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cria tabela resumo da análise.
        
        Args:
            df: DataFrame processado
            
        Returns:
            DataFrame com resumo
        """
        last_year = df.index.max()
        first_year = df.index.min()
        
        first_values = df.loc[first_year]
        last_values = df.loc[last_year]
        
        variation_pct = []
        for col in df.columns:
            if first_values[col] > 0:
                pct = ((last_values[col] / first_values[col]) - 1) * 100
            else:
                pct = float('inf') if last_values[col] > 0 else 0
            variation_pct.append(pct)
        
        summary = pd.DataFrame({
            'Fonte': df.columns,
            f'Capacidade {first_year} (GW)': (first_values / 1000).round(1).values,
            f'Capacidade {last_year} (GW)': (last_values / 1000).round(1).values,
            'Variação (GW)': ((last_values - first_values) / 1000).round(1).values,
            'Variação (%)': [f'{v:.1f}' if v != float('inf') else 'Novo' for v in variation_pct],
            f'Share {last_year} (%)': ((last_values / last_values.sum()) * 100).round(1).values
        }).sort_values(f'Capacidade {last_year} (GW)', ascending=False)
        
        return summary
    
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise completa.
        
        Returns:
            Dicionário com resultados
        """
        resultados = {}
        
        # 1. Buscar dados
        df_raw = self._fetch_data()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API!")
            return {'erro': 'Sem dados'}
        
        # Salvar dados brutos
        self.salvar_dados(df_raw, 'capacity_raw', ['parquet'])
        
        # 2. Processar dados
        df_processed = self._process_data(df_raw)
        
        # Salvar dados processados
        self.salvar_dados(df_processed.reset_index(), 'capacity_by_source_year', ['parquet', 'xlsx'])
        
        # 3. Validar dados
        self._validate_data(df_processed)
        
        # 4. Criar visualizações
        self._create_visualizations(df_processed)
        
        # 5. Criar resumo
        summary = self._create_summary(df_processed)
        self.salvar_dados(summary, 'resumo_capacidade', ['xlsx'])
        
        # Resultados
        last_year = df_processed.index.max()
        first_year = df_processed.index.min()
        
        resultados['periodo'] = f"{first_year}-{last_year}"
        resultados['total_registros'] = len(df_raw)
        resultados['fontes'] = list(df_processed.columns)
        resultados['capacidade_total_gw'] = {
            str(first_year): df_processed.loc[first_year].sum() / 1000,
            str(last_year): df_processed.loc[last_year].sum() / 1000
        }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("RESUMO:")
        self.logger.info(f"  Período: {first_year} a {last_year}")
        self.logger.info(f"  Fontes: {len(df_processed.columns)}")
        self.logger.info(f"  Capacidade {first_year}: {resultados['capacidade_total_gw'][str(first_year)]:.1f} GW")
        self.logger.info(f"  Capacidade {last_year}: {resultados['capacidade_total_gw'][str(last_year)]:.1f} GW")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CapacidadeInstaladaAnalise()
    analise.run()

