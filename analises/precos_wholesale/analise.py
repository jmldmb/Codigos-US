#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Preços Wholesale (Hub/RTO)
====================================

Processa e analisa dados de preços wholesale de eletricidade por hub/RTO
usando dados do EIA (ICE Electric Data) e Bloomberg API (ERCOT).

Fontes:
- EIA - ICE (Intercontinental Exchange) Data
- Bloomberg API - ERCOT

Uso:
    python -m analises.precos_wholesale.analise
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from io import StringIO

import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class PrecosWholesaleAnalise(BaseAnalise):
    """
    Análise de preços wholesale de eletricidade.
    
    Baixa e processa dados de preços diários por hub do ICE via EIA,
    e dados do ERCOT via Bloomberg API, gerando séries temporais e análises de volatilidade.
    """
    
    NOME = "precos_wholesale"
    VERSAO = "1.0.0"
    DESCRICAO = "Preços wholesale de eletricidade por hub/RTO (EIA ICE Data + Bloomberg ERCOT)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'precos_wholesale'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.hub_to_rto = self.config.get('parametros', {}).get('hub_to_rto', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        
        # Configuração API Bloomberg
        bloomberg_config = self.config.get('parametros', {}).get('bloomberg_api', {})
        self.bloomberg_url = bloomberg_config.get('url', 'http://10.10.60.147/api/')
        self.bloomberg_timeout = bloomberg_config.get('timeout', 60)
        self.ercot_tickers = bloomberg_config.get('ercot_tickers', {})
        self.bloomberg_field = bloomberg_config.get('campo_preco', 'PX_LAST')
    
    def _download_price_data(self, ano: int) -> Optional[Path]:
        """
        Baixa arquivo de preços para um ano específico.
        
        Args:
            ano: Ano dos dados
            
        Returns:
            Path do arquivo baixado ou None se erro
        """
        fonte = self.config.get('fontes', [{}])[0]
        base_url = fonte.get('url', 'https://www.eia.gov/electricity/wholesale/')
        
        # Determinar URL do arquivo
        if ano == 2026:
            url = f"{base_url}xls/ice_electric-{ano}.xlsx"
        else:
            url = f"{base_url}xls/archive/ice_electric-{ano}final.xlsx"
        
        output_path = self.raw_data_dir / f'ice_electric-{ano}.xlsx'
        
        # Verificar se já existe
        if output_path.exists():
            self.logger.info(f"Arquivo já existe: {output_path}")
            return output_path
        
        self.logger.info(f"Baixando dados de {ano}...")
        
        try:
            timeout = self.config.get('parametros', {}).get('timeout', 60)
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(resp.content)
            
            self.logger.info(f"  Salvo: {output_path} ({len(resp.content)/1024:.1f} KB)")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Erro ao baixar dados de {ano}: {e}")
            return None
    
    def _load_price_data(self, anos: List[int]) -> pd.DataFrame:
        """
        Carrega dados de preços para múltiplos anos.
        
        Args:
            anos: Lista de anos
            
        Returns:
            DataFrame consolidado
        """
        all_data = []
        
        for ano in anos:
            file_path = self._download_price_data(ano)
            
            if file_path and file_path.exists():
                try:
                    df = pd.read_excel(file_path, sheet_name=str(ano))
                    
                    # Limpar nomes de colunas
                    df.columns = [c.replace('\n', ' ').strip() for c in df.columns]
                    
                    df['ano_arquivo'] = ano
                    all_data.append(df)
                    self.logger.info(f"  {ano}: {len(df)} registros")
                    
                except Exception as e:
                    self.logger.error(f"Erro ao ler arquivo de {ano}: {e}")
        
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()
    
    def _fetch_ercot_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Busca dados do ERCOT via Bloomberg API.
        
        Args:
            start_date: Data inicial no formato YYYYMMDD
            end_date: Data final no formato YYYYMMDD
            
        Returns:
            DataFrame com dados do ERCOT
        """
        if not self.ercot_tickers:
            self.logger.warning("Nenhum ticker do ERCOT configurado")
            return pd.DataFrame()
        
        self.logger.info("Buscando dados do ERCOT via Bloomberg API...")
        
        all_ercot_data = []
        
        for hub_name, ticker in self.ercot_tickers.items():
            try:
                self.logger.info(f"  Buscando {hub_name} ({ticker})...")
                
                att_values = {
                    "method": "bdh",
                    "start_date": start_date,
                    "end_date": end_date,
                    "tickers": [ticker],
                    "flds": [self.bloomberg_field],
                    "ovrds": []
                }
                
                payload = json.dumps(att_values)
                headers = {"Content-Type": "application/json"}
                
                resp = requests.post(
                    self.bloomberg_url, 
                    headers=headers, 
                    data=payload,
                    timeout=self.bloomberg_timeout
                )
                resp.raise_for_status()
                
                df = pd.read_csv(StringIO(resp.text))
                
                if not df.empty:
                    # Renomear colunas para padronizar
                    if 'date' in df.columns:
                        df['trade_date'] = pd.to_datetime(df['date'])
                    elif 'Date' in df.columns:
                        df['trade_date'] = pd.to_datetime(df['Date'])
                    else:
                        # Tentar primeira coluna como data
                        df['trade_date'] = pd.to_datetime(df.iloc[:, 0])
                    
                    # Identificar coluna de preço
                    price_col = None
                    for col in df.columns:
                        if col.lower() in ['value', 'px_last', 'price', 'close'] or col == self.bloomberg_field:
                            price_col = col
                            break
                    
                    if price_col is None and len(df.columns) > 1:
                        # Usar segunda coluna como preço (geralmente é o valor)
                        price_col = df.columns[1]
                    
                    if price_col and 'trade_date' in df.columns:
                        df_clean = pd.DataFrame({
                            'trade_date': df['trade_date'],
                            'hub': hub_name,
                            'rto': 'ERCOT',
                            'price_avg': pd.to_numeric(df[price_col], errors='coerce'),
                            'price_high': pd.to_numeric(df[price_col], errors='coerce'),  # Mesmo valor se não houver high/low
                            'price_low': pd.to_numeric(df[price_col], errors='coerce'),
                            'volume_mwh': None,
                            'num_trades': None
                        })
                        
                        # Extrair ano e mês
                        df_clean['ano'] = df_clean['trade_date'].dt.year
                        df_clean['mes'] = df_clean['trade_date'].dt.month
                        
                        # Filtrar valores válidos
                        df_clean = df_clean[df_clean['price_avg'].notna()].copy()
                        all_ercot_data.append(df_clean)
                        
                        self.logger.info(f"    {hub_name}: {len(df_clean)} registros")
                
            except Exception as e:
                self.logger.error(f"Erro ao buscar dados do ERCOT ({hub_name}): {e}")
                continue
        
        if all_ercot_data:
            df_ercot = pd.concat(all_ercot_data, ignore_index=True)
            self.logger.info(f"Total de registros do ERCOT: {len(df_ercot)}")
            return df_ercot
        
        return pd.DataFrame()
    
    def _process_ice_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Processa dados do ICE/EIA.
        
        Args:
            df: DataFrame bruto do ICE/EIA
            
        Returns:
            DataFrame processado
        """
        # Renomear colunas
        col_map = {
            'Price hub': 'hub',
            'Trade date': 'trade_date',
            'Delivery start date': 'delivery_start',
            'Delivery  end date': 'delivery_end',
            'High price $/MWh': 'price_high',
            'Low price $/MWh': 'price_low',
            'Wtd avg price $/MWh': 'price_avg',
            'Change': 'change',
            'Daily volume MWh': 'volume_mwh',
            'Number of trades': 'num_trades',
            'Number of counterparties': 'num_counterparties'
        }
        
        df_clean = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        
        # Converter tipos
        for col in ['price_high', 'price_low', 'price_avg', 'change', 
                    'volume_mwh', 'num_trades', 'num_counterparties']:
            if col in df_clean.columns:
                df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
        
        # Converter datas
        if 'trade_date' in df_clean.columns:
            df_clean['trade_date'] = pd.to_datetime(df_clean['trade_date'])
        
        # Mapear hub para RTO
        df_clean['rto'] = df_clean['hub'].map(self.hub_to_rto).fillna('Other')
        
        # Extrair ano e mês
        df_clean['ano'] = df_clean['trade_date'].dt.year
        df_clean['mes'] = df_clean['trade_date'].dt.month
        
        # Filtrar dados válidos
        df_clean = df_clean[df_clean['price_avg'].notna()].copy()
        
        return df_clean
    
    def _process_data(self, df: pd.DataFrame, df_ercot: pd.DataFrame = None) -> Dict[str, pd.DataFrame]:
        """
        Processa dados brutos de preços.
        
        Args:
            df: DataFrame bruto do ICE/EIA
            df_ercot: DataFrame com dados do ERCOT (opcional)
            
        Returns:
            Dicionário com DataFrames processados
        """
        self.logger.info("Processando dados...")
        
        # Processar dados do ICE/EIA
        df_ice = pd.DataFrame()
        if not df.empty:
            df_ice = self._process_ice_data(df)
        
        # Combinar dados do ICE/EIA com ERCOT
        if df_ercot is not None and not df_ercot.empty:
            # Selecionar apenas colunas relevantes do ERCOT que já estão processadas
            ercot_cols = ['trade_date', 'hub', 'rto', 'price_avg', 'price_high', 
                         'price_low', 'volume_mwh', 'num_trades', 'ano', 'mes']
            df_ercot_clean = df_ercot[[c for c in ercot_cols if c in df_ercot.columns]].copy()
            
            if df_ice.empty:
                df_combined = df_ercot_clean
            else:
                # Combinar com ERCOT
                df_combined = pd.concat([df_ice, df_ercot_clean], ignore_index=True)
        else:
            df_combined = df_ice
        
        if df_combined.empty:
            return {}
        
        return self._create_output_dataframes(df_combined)
    
    def _create_output_dataframes(self, df_clean: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Cria os DataFrames de saída a partir dos dados processados.
        
        Args:
            df_clean: DataFrame com todos os dados processados
            
        Returns:
            Dicionário com DataFrames processados
        """
        self.logger.info(f"  Registros após processamento: {len(df_clean)}")
        self.logger.info(f"  Hubs: {df_clean['hub'].unique().tolist()}")
        
        # Verificar se ERCOT está presente
        rtos_unicos = df_clean['rto'].unique()
        
        if 'ERCOT' in rtos_unicos:
            ercot_data = df_clean[df_clean['rto'] == 'ERCOT']
            self.logger.info(f"  [OK] ERCOT nos dados processados: {len(ercot_data)} registros")
            if len(ercot_data) > 0:
                self.logger.info(f"    Hubs ERCOT: {ercot_data['hub'].unique().tolist()}")
                self.logger.info(f"    Periodo ERCOT: {ercot_data['trade_date'].min()} a {ercot_data['trade_date'].max()}")
                ercot_preco_medio = ercot_data['price_avg'].mean()
                self.logger.info(f"    Preco medio ERCOT: ${ercot_preco_medio:.2f}/MWh")
        else:
            self.logger.warning("  [AVISO] ERCOT nao encontrado nos RTOs processados!")
            self.logger.info(f"    RTOs disponiveis: {sorted(rtos_unicos)}")
        
        # 1. Preços diários por hub
        precos_diarios = df_clean[['trade_date', 'hub', 'rto', 'price_avg', 'price_high', 
                                   'price_low', 'volume_mwh', 'num_trades']].copy()
        
        # 2. Preços mensais por RTO (média)
        precos_mensais = df_clean.groupby(['ano', 'mes', 'rto']).agg({
            'price_avg': 'mean',
            'price_high': 'max',
            'price_low': 'min',
            'volume_mwh': 'sum',
            'num_trades': 'sum'
        }).reset_index()
        
        # 3. Estatísticas por RTO
        stats_rto = df_clean.groupby('rto').agg({
            'price_avg': ['mean', 'std', 'min', 'max'],
            'volume_mwh': 'sum',
            'num_trades': 'sum'
        }).round(2)
        stats_rto.columns = ['_'.join(col) for col in stats_rto.columns]
        stats_rto = stats_rto.reset_index()
        
        # 4. Volatilidade (desvio padrão rolling 30 dias)
        volatilidade = df_clean.groupby(['hub', 'trade_date'])['price_avg'].first().unstack(level=0)
        volatilidade = volatilidade.rolling(30).std()
        
        return {
            'diarios': precos_diarios,
            'mensais': precos_mensais,
            'stats': stats_rto,
            'volatilidade': volatilidade,
            'raw': df_clean
        }
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de preços.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'diarios' not in data or data['diarios'].empty:
            return saved_paths
        
        df = data['diarios']
        
        # Gráfico 1: Evolução de preços por RTO
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for rto in df['rto'].unique():
            df_rto = df[df['rto'] == rto].sort_values('trade_date')
            color = self.cores.get(rto, '#888')
            ax.plot(df_rto['trade_date'], df_rto['price_avg'], 
                   label=rto, linewidth=1.5, alpha=0.8, color=color)
        
        ax.set_xlabel('Data', fontsize=12)
        ax.set_ylabel('Preço ($/MWh)', fontsize=12)
        ax.set_title('Evolução dos Preços Wholesale por RTO',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'evolucao_precos')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Boxplot de preços por RTO
        fig, ax = plt.subplots(figsize=(12, 8))
        
        rtos = df['rto'].unique()
        data_box = [df[df['rto'] == rto]['price_avg'].dropna() for rto in rtos]
        
        bp = ax.boxplot(data_box, labels=rtos, patch_artist=True)
        
        # Colorir boxes
        for i, (patch, rto) in enumerate(zip(bp['boxes'], rtos)):
            patch.set_facecolor(self.cores.get(rto, '#888'))
            patch.set_alpha(0.7)
        
        ax.set_xlabel('RTO/Hub', fontsize=12)
        ax.set_ylabel('Preço ($/MWh)', fontsize=12)
        ax.set_title('Distribuição de Preços Wholesale por RTO',
                    fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'boxplot_precos')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: Preços mensais
        if 'mensais' in data and not data['mensais'].empty:
            df_mensal = data['mensais']
            
            fig, ax = plt.subplots(figsize=(14, 8))
            
            for rto in df_mensal['rto'].unique():
                df_rto = df_mensal[df_mensal['rto'] == rto].copy()
                df_rto['periodo'] = pd.to_datetime(df_rto['ano'].astype(str) + '-' + 
                                                   df_rto['mes'].astype(str).str.zfill(2) + '-01')
                df_rto = df_rto.sort_values('periodo')
                
                color = self.cores.get(rto, '#888')
                ax.plot(df_rto['periodo'], df_rto['price_avg'], 
                       label=rto, linewidth=2, marker='o', markersize=4, color=color)
            
            ax.set_xlabel('Mês', fontsize=12)
            ax.set_ylabel('Preço Médio ($/MWh)', fontsize=12)
            ax.set_title('Preços Wholesale Mensais por RTO',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'precos_mensais')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 4: Comparativo de volatilidade
        if 'volatilidade' in data and not data['volatilidade'].empty:
            vol = data['volatilidade']
            
            fig, ax = plt.subplots(figsize=(14, 8))
            
            for col in vol.columns:
                # Para ERCOT, usar o nome do hub diretamente
                if col in self.ercot_tickers.values() or any(col.startswith(h) for h in self.ercot_tickers.keys()):
                    rto = 'ERCOT'
                else:
                    rto = self.hub_to_rto.get(col, 'Other')
                color = self.cores.get(rto, '#888')
                ax.plot(vol.index, vol[col], label=f"{rto} ({col})", 
                       linewidth=1.5, alpha=0.8, color=color)
            
            ax.set_xlabel('Data', fontsize=12)
            ax.set_ylabel('Volatilidade (std 30d)', fontsize=12)
            ax.set_title('Volatilidade de Preços (Desvio Padrão Rolling 30 dias)',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=8)
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'volatilidade')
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
        
        # 1. Carregar dados
        filtros = self.config.get('filtros', {})
        periodo = filtros.get('periodo', {})
        ano_inicio = periodo.get('inicio', 2024)
        ano_fim = periodo.get('fim', 2026)
        
        anos = list(range(ano_inicio, ano_fim + 1))
        self.logger.info(f"Carregando dados para anos: {anos}")
        
        # Carregar dados do ICE/EIA
        df_raw = self._load_price_data(anos)
        
        # Carregar dados do ERCOT via Bloomberg API
        start_date = f"{ano_inicio}0101"
        end_date = f"{ano_fim}1231"
        df_ercot = self._fetch_ercot_data(start_date, end_date)
        
        # 2. Processar dados
        data = self._process_data(df_raw, df_ercot)
        
        if not data:
            self.logger.error("Nenhum dado obtido após processamento")
            return {'erro': 'Nenhum dado obtido'}
        
        # 3. Salvar dados
        if 'diarios' in data:
            self.salvar_dados(data['diarios'], 'precos_diarios', ['parquet', 'xlsx'])
        
        if 'mensais' in data:
            self.salvar_dados(data['mensais'], 'precos_mensais', ['parquet', 'xlsx'])
        
        if 'stats' in data:
            self.salvar_dados(data['stats'], 'estatisticas_rto', ['xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'stats' in data:
            resultados['estatisticas'] = data['stats'].to_dict('records')
        
        if 'diarios' in data:
            resultados['resumo'] = {
                'periodo': f"{data['diarios']['trade_date'].min().strftime('%Y-%m-%d')} a {data['diarios']['trade_date'].max().strftime('%Y-%m-%d')}",
                'num_registros': len(data['diarios']),
                'rtos': data['diarios']['rto'].unique().tolist(),
                'preco_medio_geral': data['diarios']['price_avg'].mean()
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Registros: {resultados['resumo']['num_registros']}")
            self.logger.info(f"  Preço médio geral: ${resultados['resumo']['preco_medio_geral']:.2f}/MWh")
            self.logger.info("")
            self.logger.info("  Preço médio por RTO:")
            
            if 'stats' in data:
                for _, row in data['stats'].iterrows():
                    self.logger.info(f"    {row['rto']}: ${row['price_avg_mean']:.2f}/MWh (std: ${row['price_avg_std']:.2f})")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = PrecosWholesaleAnalise()
    analise.run()
