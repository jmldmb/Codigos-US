#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Preços Retail (Varejo por Estado/Setor)
=================================================

Processa e analisa dados de preços de varejo de eletricidade por estado
e setor usando a EIA API.

Fonte: EIA API v2 - electricity/retail-sales

Uso:
    python -m analises.precos_retail.analise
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


class PrecosRetailAnalise(BaseAnalise):
    """
    Análise de preços retail de eletricidade.
    
    Busca e processa dados de preços de varejo por estado e setor
    da EIA API.
    """
    
    NOME = "precos_retail"
    VERSAO = "1.0.0"
    DESCRICAO = "Preços de varejo de eletricidade por estado e setor (EIA API)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'precos_retail'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.setor_nomes = self.config.get('parametros', {}).get('setor_nomes', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        
        # API config
        api_config = self.config.get('parametros', {})
        self.api_key = os.getenv(
            api_config.get('api_key_env', 'EIA_API_KEY'),
            api_config.get('api_key_default', '')
        )
    
    def _fetch_retail_prices(self) -> pd.DataFrame:
        """
        Busca dados de preços retail da API EIA.
        
        Returns:
            DataFrame com dados de preços
        """
        self.logger.info("Buscando dados de preços retail da EIA API...")
        
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://api.eia.gov/v2/')
        endpoint = fonte.get('endpoint', 'electricity/retail-sales/data')
        url = f"{base_url}{endpoint}"
        
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        ano_inicio = periodo.get('inicio', 2024)
        ano_fim = periodo.get('fim', 2024)
        setores = filtros.get('setores', ['RES', 'COM', 'IND', 'ALL'])
        
        params_config = self.config.get('parametros', {})
        page_size = params_config.get('page_size', 5000)
        timeout = params_config.get('timeout', 120)
        
        all_data = []
        
        # Buscar dados para cada setor
        for setor in setores:
            self.logger.info(f"  Buscando setor {setor}...")
            
            offset = 0
            setor_data = []
            
            while True:
                params = {
                    'api_key': self.api_key,
                    'frequency': 'monthly',
                    'data[0]': 'price',
                    'facets[sectorid][]': setor,
                    'start': f'{ano_inicio}-01',
                    'end': f'{ano_fim}-12',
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
                
                setor_data.extend(records)
                total = int(data['response'].get('total', len(setor_data)))
                
                if len(setor_data) >= total:
                    break
                
                offset += len(records)
            
            self.logger.info(f"    {setor}: {len(setor_data)} registros")
            all_data.extend(setor_data)
        
        df = pd.DataFrame(all_data)
        self.logger.info(f"Total de registros obtidos: {len(df)}")
        
        # Verificar quais estados foram retornados (especialmente Texas/ERCOT)
        if not df.empty and 'stateid' in df.columns:
            estados_unicos = df['stateid'].unique()
            self.logger.info(f"Estados encontrados na API: {len(estados_unicos)}")
            if 'TX' in estados_unicos:
                tx_count = len(df[df['stateid'] == 'TX'])
                self.logger.info(f"  [OK] Texas (TX/ERCOT) encontrado: {tx_count} registros")
            else:
                self.logger.warning("  [AVISO] Texas (TX/ERCOT) NAO encontrado nos dados brutos!")
                self.logger.info(f"  Estados disponíveis (primeiros 15): {sorted(estados_unicos)[:15]}")
        
        return df
    
    def _process_data(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Processa dados brutos de preços.
        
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
            'stateid': 'state_code',
            'stateDescription': 'state_name',
            'sectorid': 'setor_code',
            'sectorName': 'setor_name',
            'price': 'preco_cents_kwh',
            'price-units': 'unidade'
        }
        
        df_clean = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        
        # Converter tipos
        if 'preco_cents_kwh' in df_clean.columns:
            df_clean['preco_cents_kwh'] = pd.to_numeric(df_clean['preco_cents_kwh'], errors='coerce')
        
        # Converter período para datetime
        if 'periodo' in df_clean.columns:
            df_clean['periodo'] = pd.to_datetime(df_clean['periodo'] + '-01')
            df_clean['ano'] = df_clean['periodo'].dt.year
            df_clean['mes'] = df_clean['periodo'].dt.month
        
        # Mapear setor para nome legível
        df_clean['setor'] = df_clean['setor_code'].map(self.setor_nomes).fillna('Outros')
        
        # Filtrar dados válidos
        df_clean = df_clean[df_clean['preco_cents_kwh'].notna()].copy()
        
        self.logger.info(f"  Registros após processamento: {len(df_clean)}")
        self.logger.info(f"  Estados: {df_clean['state_code'].nunique()}")
        self.logger.info(f"  Setores: {df_clean['setor'].unique().tolist()}")
        
        # Verificar especificamente o Texas (ERCOT)
        if 'state_code' in df_clean.columns:
            estados_unicos = df_clean['state_code'].unique()
            if 'TX' in estados_unicos:
                tx_data = df_clean[df_clean['state_code'] == 'TX']
                self.logger.info(f"  [OK] Texas (ERCOT): {len(tx_data)} registros")
                if len(tx_data) > 0:
                    self.logger.info(f"    Setores TX: {tx_data['setor'].unique().tolist()}")
                    self.logger.info(f"    Período TX: {tx_data['periodo'].min()} a {tx_data['periodo'].max()}")
                    # Mostrar preço médio do Texas
                    tx_preco_medio = tx_data['preco_cents_kwh'].mean()
                    self.logger.info(f"    Preço médio TX: {tx_preco_medio:.2f} cents/kWh")
            else:
                self.logger.warning(f"  [AVISO] Texas (TX/ERCOT) NAO encontrado apos processamento!")
                self.logger.info(f"    Estados disponíveis (primeiros 15): {sorted(estados_unicos)[:15]}")
        
        # 1. Preços por estado e setor
        precos_estado = df_clean[['periodo', 'state_code', 'state_name', 'setor_code', 
                                  'setor', 'preco_cents_kwh']].copy()
        
        # 2. Preços médios por setor (nacional)
        precos_setor = df_clean.groupby(['periodo', 'setor']).agg({
            'preco_cents_kwh': 'mean'
        }).reset_index()
        
        precos_setor_pivot = precos_setor.pivot(
            index='periodo',
            columns='setor',
            values='preco_cents_kwh'
        )
        
        # 3. Preços médios por estado (todos os setores)
        precos_por_estado = df_clean[df_clean['setor_code'] == 'ALL'].groupby(['state_code', 'state_name']).agg({
            'preco_cents_kwh': ['mean', 'min', 'max', 'std']
        }).round(2)
        precos_por_estado.columns = ['preco_medio', 'preco_min', 'preco_max', 'preco_std']
        precos_por_estado = precos_por_estado.reset_index().sort_values('preco_medio', ascending=False)
        
        # 4. Estatísticas por setor
        stats_setor = df_clean.groupby('setor').agg({
            'preco_cents_kwh': ['mean', 'std', 'min', 'max', 'count']
        }).round(2)
        stats_setor.columns = ['preco_medio', 'preco_std', 'preco_min', 'preco_max', 'num_registros']
        stats_setor = stats_setor.reset_index()
        
        return {
            'por_estado': precos_estado,
            'por_setor': precos_setor_pivot,
            'ranking_estados': precos_por_estado,
            'stats_setor': stats_setor,
            'raw': df_clean
        }
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de preços.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        # Gráfico 1: Evolução de preços por setor
        if 'por_setor' in data and not data['por_setor'].empty:
            df_setor = data['por_setor']
            
            fig, ax = plt.subplots(figsize=(14, 8))
            
            for col in df_setor.columns:
                color = self.cores.get(col, '#888')
                ax.plot(df_setor.index, df_setor[col], 
                       label=col, linewidth=2, marker='o', markersize=4, color=color)
            
            ax.set_xlabel('Mês', fontsize=12)
            ax.set_ylabel('Preço (cents/kWh)', fontsize=12)
            ax.set_title('Evolução dos Preços de Varejo por Setor (Média Nacional)',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'evolucao_por_setor')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 2: Comparativo de setores (barras)
        if 'stats_setor' in data and not data['stats_setor'].empty:
            df_stats = data['stats_setor']
            
            fig, ax = plt.subplots(figsize=(10, 6))
            
            colors = [self.cores.get(s, '#888') for s in df_stats['setor']]
            bars = ax.bar(df_stats['setor'], df_stats['preco_medio'], color=colors, alpha=0.8)
            
            # Adicionar erro (std)
            ax.errorbar(df_stats['setor'], df_stats['preco_medio'], 
                       yerr=df_stats['preco_std'], fmt='none', color='black', capsize=5)
            
            ax.set_xlabel('Setor', fontsize=12)
            ax.set_ylabel('Preço Médio (cents/kWh)', fontsize=12)
            ax.set_title('Preço Médio de Varejo por Setor',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Adicionar valores nas barras
            for bar, val in zip(bars, df_stats['preco_medio']):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                       f'{val:.1f}', ha='center', va='bottom', fontsize=10)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'comparativo_setores')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 3: Top 15 estados mais caros
        if 'ranking_estados' in data and not data['ranking_estados'].empty:
            df_estados = data['ranking_estados'].head(15)
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            colors = plt.cm.RdYlGn_r(np.linspace(0, 1, len(df_estados)))
            bars = ax.barh(df_estados['state_name'], df_estados['preco_medio'], color=colors)
            
            ax.set_xlabel('Preço Médio (cents/kWh)', fontsize=12)
            ax.set_title('Top 15 Estados com Maior Preço de Eletricidade',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='x')
            ax.invert_yaxis()
            
            # Adicionar valores
            for bar, val in zip(bars, df_estados['preco_medio']):
                ax.text(val + 0.3, bar.get_y() + bar.get_height()/2,
                       f'{val:.1f}', ha='left', va='center', fontsize=9)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'ranking_estados')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 4: Top 15 estados mais baratos
        if 'ranking_estados' in data and not data['ranking_estados'].empty:
            df_estados = data['ranking_estados'].tail(15).sort_values('preco_medio')
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            colors = plt.cm.RdYlGn(np.linspace(0, 1, len(df_estados)))
            bars = ax.barh(df_estados['state_name'], df_estados['preco_medio'], color=colors)
            
            ax.set_xlabel('Preço Médio (cents/kWh)', fontsize=12)
            ax.set_title('Top 15 Estados com Menor Preço de Eletricidade',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='x')
            ax.invert_yaxis()
            
            # Adicionar valores
            for bar, val in zip(bars, df_estados['preco_medio']):
                ax.text(val + 0.3, bar.get_y() + bar.get_height()/2,
                       f'{val:.1f}', ha='left', va='center', fontsize=9)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'estados_mais_baratos')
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
        df_raw = self._fetch_retail_prices()
        
        if df_raw.empty:
            self.logger.error("Nenhum dado obtido da API")
            return {'erro': 'Nenhum dado obtido'}
        
        # 2. Processar dados
        data = self._process_data(df_raw)
        
        # 3. Salvar dados
        if 'por_estado' in data:
            self.salvar_dados(data['por_estado'], 'precos_por_estado', ['parquet', 'xlsx'])
        
        if 'por_setor' in data:
            self.salvar_dados(data['por_setor'].reset_index(), 'precos_por_setor', ['parquet', 'xlsx'])
        
        if 'ranking_estados' in data:
            self.salvar_dados(data['ranking_estados'], 'ranking_estados', ['xlsx'])
        
        if 'stats_setor' in data:
            self.salvar_dados(data['stats_setor'], 'estatisticas_setor', ['xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'stats_setor' in data:
            resultados['por_setor'] = data['stats_setor'].to_dict('records')
        
        if 'ranking_estados' in data:
            resultados['resumo'] = {
                'num_estados': len(data['ranking_estados']),
                'estado_mais_caro': data['ranking_estados'].iloc[0]['state_name'],
                'preco_mais_alto': data['ranking_estados'].iloc[0]['preco_medio'],
                'estado_mais_barato': data['ranking_estados'].iloc[-1]['state_name'],
                'preco_mais_baixo': data['ranking_estados'].iloc[-1]['preco_medio']
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Estados analisados: {resultados['resumo']['num_estados']}")
            self.logger.info(f"  Estado mais caro: {resultados['resumo']['estado_mais_caro']} ({resultados['resumo']['preco_mais_alto']:.1f} cents/kWh)")
            self.logger.info(f"  Estado mais barato: {resultados['resumo']['estado_mais_barato']} ({resultados['resumo']['preco_mais_baixo']:.1f} cents/kWh)")
            self.logger.info("")
            self.logger.info("  Preço médio por setor:")
            
            if 'por_setor' in resultados:
                for item in resultados['por_setor']:
                    self.logger.info(f"    {item['setor']}: {item['preco_medio']:.1f} cents/kWh")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = PrecosRetailAnalise()
    analise.run()
