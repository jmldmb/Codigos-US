#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Spark Spread
======================

Calcula e analisa o spark spread (margem bruta teórica de usinas a gás natural)
usando preços de eletricidade (wholesale) e preços de gás natural.

Fórmula: Spark Spread = Preço Eletricidade ($/MWh) - (Preço Gás ($/MMBtu) / (Eficiência × 0.293))

Fonte: 
- Preços de eletricidade: precos_wholesale
- Preços de gás natural: EIA Henry Hub

Uso:
    python -m analises.spark_spread.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class SparkSpreadAnalise(BaseAnalise):
    """
    Análise de spark spread.
    
    Calcula a margem bruta teórica de usinas termoelétricas a gás natural
    usando preços de eletricidade e gás natural.
    """
    
    NOME = "spark_spread"
    VERSAO = "1.0.0"
    DESCRICAO = "Spark spread (margem bruta teórica de usinas a gás natural)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'spark_spread'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.eficiencias = self.config.get('parametros', {}).get('eficiencias', {})
        self.hub_to_ng_hub = self.config.get('parametros', {}).get('hub_to_ng_hub', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
    
    def _load_electricity_prices(self) -> pd.DataFrame:
        """
        Carrega dados de preços de eletricidade de precos_wholesale.
        
        Returns:
            DataFrame com preços de eletricidade
        """
        self.logger.info("Carregando preços de eletricidade de precos_wholesale...")
        
        fonte = self.config.get('fontes', [{}])[0]
        arquivo = fonte.get('arquivo', 'precos_diarios.parquet')
        
        # Caminho para dados de precos_wholesale
        precos_path = ROOT_DIR / 'output' / 'precos_wholesale' / 'data' / arquivo
        
        if not precos_path.exists():
            self.logger.error(f"Arquivo não encontrado: {precos_path}")
            self.logger.info("Execute primeiro: python -m analises.precos_wholesale.analise")
            return pd.DataFrame()
        
        df = pd.read_parquet(precos_path)
        self.logger.info(f"  Carregados {len(df)} registros de preços de eletricidade")
        self.logger.info(f"  Período: {df['trade_date'].min()} a {df['trade_date'].max()}")
        
        return df
    
    def _download_ng_prices(self) -> Optional[Path]:
        """
        Baixa dados de preços de gás natural (Henry Hub).
        
        Returns:
            Path do arquivo baixado ou None se erro
        """
        fonte = self.config.get('fontes', [{}])[1]
        url = fonte.get('url', 'https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm')
        
        # URL do arquivo Excel
        file_url = 'https://www.eia.gov/dnav/ng/xls/NG_PRI_FUT_S1_D.xls'
        output_path = self.raw_data_dir / 'ng_henry_hub_daily.xls'
        
        # Verificar se já existe
        if output_path.exists():
            self.logger.info(f"Arquivo já existe: {output_path}")
            return output_path
        
        self.logger.info("Baixando dados de preços de gás natural (Henry Hub)...")
        
        try:
            timeout = self.config.get('parametros', {}).get('timeout', 60)
            resp = requests.get(file_url, timeout=timeout)
            resp.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(resp.content)
            
            self.logger.info(f"  Salvo: {output_path} ({len(resp.content)/1024:.1f} KB)")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Erro ao baixar dados de gás natural: {e}")
            return None
    
    def _load_ng_prices(self) -> pd.DataFrame:
        """
        Carrega dados de preços de gás natural.
        
        Returns:
            DataFrame com preços de gás natural
        """
        file_path = self._download_ng_prices()
        
        if not file_path or not file_path.exists():
            return pd.DataFrame()
        
        self.logger.info("Carregando dados de preços de gás natural...")
        
        try:
            # Ler sheet "Data 1"
            df = pd.read_excel(file_path, sheet_name='Data 1', engine='xlrd')
            
            # Encontrar linha de cabeçalho (contém "Date")
            header_row = None
            for i, row in df.iterrows():
                if 'Date' in str(row.values):
                    header_row = i
                    break
            
            if header_row is None:
                self.logger.error("Não foi possível encontrar cabeçalho no arquivo")
                return pd.DataFrame()
            
            # Reler com cabeçalho correto
            df = pd.read_excel(file_path, sheet_name='Data 1', engine='xlrd', 
                             header=header_row, skiprows=header_row)
            
            # Limpar colunas
            df.columns = [str(c).strip() for c in df.columns]
            
            # Encontrar coluna de data e preço
            date_col = None
            price_col = None
            
            for col in df.columns:
                if 'Date' in col or 'date' in col.lower():
                    date_col = col
                if 'Spot Price' in col or 'Price' in col:
                    price_col = col
            
            if date_col is None or price_col is None:
                self.logger.error(f"Colunas não encontradas. Disponíveis: {df.columns.tolist()}")
                return pd.DataFrame()
            
            # Selecionar e limpar dados
            df_clean = df[[date_col, price_col]].copy()
            df_clean.columns = ['date', 'ng_price_usd_mmbtu']
            
            # Converter tipos
            df_clean['date'] = pd.to_datetime(df_clean['date'], errors='coerce')
            df_clean['ng_price_usd_mmbtu'] = pd.to_numeric(df_clean['ng_price_usd_mmbtu'], errors='coerce')
            
            # Filtrar dados válidos
            df_clean = df_clean[df_clean['date'].notna() & df_clean['ng_price_usd_mmbtu'].notna()].copy()
            df_clean = df_clean.sort_values('date')
            
            self.logger.info(f"  Carregados {len(df_clean)} registros de preços de gás natural")
            self.logger.info(f"  Período: {df_clean['date'].min()} a {df_clean['date'].max()}")
            
            return df_clean
            
        except Exception as e:
            self.logger.error(f"Erro ao ler arquivo de gás natural: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return pd.DataFrame()
    
    def _calculate_spark_spread(self, df_electricity: pd.DataFrame, 
                                df_ng: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Calcula spark spread para diferentes eficiências.
        
        Args:
            df_electricity: DataFrame com preços de eletricidade
            df_ng: DataFrame com preços de gás natural
            
        Returns:
            Dicionário com DataFrames de spark spread
        """
        self.logger.info("Calculando spark spread...")
        
        if df_electricity.empty or df_ng.empty:
            return {}
        
        # Preparar dados de eletricidade
        df_elec = df_electricity[['trade_date', 'hub', 'rto', 'price_avg']].copy()
        df_elec = df_elec.rename(columns={'trade_date': 'date', 'price_avg': 'elec_price_usd_mwh'})
        
        # Preparar dados de gás natural
        df_ng_clean = df_ng[['date', 'ng_price_usd_mmbtu']].copy()
        
        # Fazer merge por data
        df_merged = df_elec.merge(df_ng_clean, on='date', how='inner')
        
        if df_merged.empty:
            self.logger.warning("Nenhum overlap entre datas de eletricidade e gás natural")
            return {}
        
        self.logger.info(f"  Registros após merge: {len(df_merged)}")
        
        # Calcular spark spread para cada eficiência
        resultados = {}
        
        for eficiencia_nome, eficiencia_valor in self.eficiencias.items():
            # Fórmula: Spark Spread = Preço Eletricidade - (Preço Gás / (Eficiência × 0.293))
            # 0.293 é a conversão MMBtu para MWh (assumindo eficiência 100%)
            # Para eficiência η: 1 MMBtu gera η × 0.293 MWh
            # Custo gás por MWh = Preço_gás / (η × 0.293)
            
            df_ss = df_merged.copy()
            df_ss['custo_gas_mwh'] = df_ss['ng_price_usd_mmbtu'] / (eficiencia_valor * 0.293)
            df_ss['spark_spread'] = df_ss['elec_price_usd_mwh'] - df_ss['custo_gas_mwh']
            df_ss['eficiencia'] = eficiencia_nome
            df_ss['eficiencia_valor'] = eficiencia_valor
            
            resultados[eficiencia_nome] = df_ss
        
        # Consolidar todos os resultados
        df_all = pd.concat(resultados.values(), ignore_index=True)
        
        return {
            'diario': df_all,
            'por_eficiencia': resultados,
            'raw_merged': df_merged
        }
    
    def _process_data(self, data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Processa dados de spark spread.
        
        Args:
            data: Dicionário com DataFrames de spark spread
            
        Returns:
            Dicionário com DataFrames processados
        """
        self.logger.info("Processando dados de spark spread...")
        
        if 'diario' not in data or data['diario'].empty:
            return {}
        
        df = data['diario']
        
        # Extrair ano e mês
        df['ano'] = df['date'].dt.year
        df['mes'] = df['date'].dt.month
        
        # Agregar mensalmente
        df_mensal = df.groupby(['ano', 'mes', 'rto', 'eficiencia']).agg({
            'spark_spread': ['mean', 'std', 'min', 'max'],
            'elec_price_usd_mwh': 'mean',
            'ng_price_usd_mmbtu': 'mean',
            'custo_gas_mwh': 'mean'
        }).round(2)
        df_mensal.columns = ['_'.join(col) if col[1] else col[0] for col in df_mensal.columns]
        df_mensal = df_mensal.reset_index()
        
        # Estatísticas por RTO e eficiência
        df_stats = df.groupby(['rto', 'eficiencia']).agg({
            'spark_spread': ['mean', 'std', 'min', 'max', 'count']
        }).round(2)
        df_stats.columns = ['_'.join(col) for col in df_stats.columns]
        df_stats = df_stats.reset_index()
        
        return {
            'diario': df,
            'mensal': df_mensal,
            'stats': df_stats,
            'raw': data.get('raw_merged', pd.DataFrame())
        }
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de spark spread.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'diario' not in data or data['diario'].empty:
            return saved_paths
        
        df = data['diario']
        
        # Gráfico 1: Evolução de spark spread por RTO (eficiencia média)
        df_media = df[df['eficiencia'] == 'media'].copy()
        
        if not df_media.empty:
            fig, ax = plt.subplots(figsize=(14, 8))
            
            for rto in df_media['rto'].unique():
                df_rto = df_media[df_media['rto'] == rto].sort_values('date')
                color = self.cores.get(rto, '#888')
                ax.plot(df_rto['date'], df_rto['spark_spread'], 
                       label=rto, linewidth=1.5, alpha=0.8, color=color)
            
            ax.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
            ax.set_xlabel('Data', fontsize=12)
            ax.set_ylabel('Spark Spread ($/MWh)', fontsize=12)
            ax.set_title('Evolução do Spark Spread por RTO (Eficiência Média)',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'evolucao_spark_spread')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 2: Comparativo de eficiências (CC vs CT)
        if 'por_eficiencia' in data:
            eficiencias_comp = ['combined_cycle', 'combustion_turbine']
            if all(ef in data['por_eficiencia'] for ef in eficiencias_comp):
                fig, ax = plt.subplots(figsize=(14, 8))
                
                for ef in eficiencias_comp:
                    df_ef = data['por_eficiencia'][ef].groupby('date')['spark_spread'].mean().reset_index()
                    df_ef = df_ef.sort_values('date')
                    
                    label = 'Ciclo Combinado (50%)' if ef == 'combined_cycle' else 'Turbina Combustão (35%)'
                    ax.plot(df_ef['date'], df_ef['spark_spread'], 
                           label=label, linewidth=2, alpha=0.8)
                
                ax.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
                ax.set_xlabel('Data', fontsize=12)
                ax.set_ylabel('Spark Spread Médio ($/MWh)', fontsize=12)
                ax.set_title('Comparativo de Spark Spread: Ciclo Combinado vs Turbina de Combustão',
                            fontsize=14, fontweight='bold')
                ax.legend()
                ax.grid(True, alpha=0.3)
                
                plt.tight_layout()
                path = self.salvar_grafico(fig, 'comparativo_eficiencias')
                saved_paths.append(path)
                plt.close()
        
        # Gráfico 3: Heatmap mensal por RTO
        if 'mensal' in data and not data['mensal'].empty:
            df_mensal = data['mensal']
            df_media_mensal = df_mensal[df_mensal['eficiencia'] == 'media'].copy()
            
            if not df_media_mensal.empty:
                # Criar pivot table
                df_pivot = df_media_mensal.pivot_table(
                    index='rto',
                    columns=['ano', 'mes'],
                    values='spark_spread_mean',
                    aggfunc='mean'
                )
                
                fig, ax = plt.subplots(figsize=(16, 8))
                
                im = ax.imshow(df_pivot.values, aspect='auto', cmap='RdYlGn', 
                              interpolation='nearest')
                
                ax.set_xticks(range(len(df_pivot.columns)))
                ax.set_xticklabels([f'{c[0]}-{c[1]:02d}' for c in df_pivot.columns], 
                                  rotation=45, ha='right', fontsize=8)
                ax.set_yticks(range(len(df_pivot.index)))
                ax.set_yticklabels(df_pivot.index, fontsize=10)
                
                ax.set_xlabel('Período (Ano-Mês)', fontsize=12)
                ax.set_ylabel('RTO', fontsize=12)
                ax.set_title('Heatmap de Spark Spread por RTO e Período',
                            fontsize=14, fontweight='bold')
                
                plt.colorbar(im, ax=ax, label='Spark Spread ($/MWh)')
                plt.tight_layout()
                path = self.salvar_grafico(fig, 'heatmap_spark_spread')
                saved_paths.append(path)
                plt.close()
        
        # Gráfico 4: Boxplot por RTO
        if not df.empty:
            df_media_box = df[df['eficiencia'] == 'media'].copy()
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            rtos = sorted(df_media_box['rto'].unique())
            data_box = [df_media_box[df_media_box['rto'] == rto]['spark_spread'].dropna() 
                       for rto in rtos]
            
            bp = ax.boxplot(data_box, tick_labels=rtos, patch_artist=True)
            
            # Colorir boxes
            for i, (patch, rto) in enumerate(zip(bp['boxes'], rtos)):
                patch.set_facecolor(self.cores.get(rto, '#888'))
                patch.set_alpha(0.7)
            
            ax.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
            ax.set_xlabel('RTO', fontsize=12)
            ax.set_ylabel('Spark Spread ($/MWh)', fontsize=12)
            ax.set_title('Distribuição de Spark Spread por RTO',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'boxplot_spark_spread')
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
        
        # 1. Carregar preços de eletricidade
        df_electricity = self._load_electricity_prices()
        if df_electricity.empty:
            return {'erro': 'Não foi possível carregar preços de eletricidade'}
        
        # 2. Carregar preços de gás natural
        df_ng = self._load_ng_prices()
        if df_ng.empty:
            return {'erro': 'Não foi possível carregar preços de gás natural'}
        
        # 3. Calcular spark spread
        spark_data = self._calculate_spark_spread(df_electricity, df_ng)
        if not spark_data:
            return {'erro': 'Não foi possível calcular spark spread'}
        
        # 4. Processar dados
        data = self._process_data(spark_data)
        
        # 5. Salvar dados
        if 'diario' in data:
            self.salvar_dados(data['diario'], 'spark_spread_diario', ['parquet', 'xlsx'])
        
        if 'mensal' in data:
            self.salvar_dados(data['mensal'], 'spark_spread_mensal', ['parquet', 'xlsx'])
        
        if 'stats' in data:
            self.salvar_dados(data['stats'], 'estatisticas_spark_spread', ['xlsx'])
        
        # 6. Criar visualizações (usar dados processados + raw para eficiências)
        viz_data = data.copy()
        viz_data['por_eficiencia'] = spark_data.get('por_eficiencia', {})
        self._create_visualizations(viz_data)
        
        # 7. Preparar resultados
        if 'stats' in data:
            resultados['estatisticas'] = data['stats'].to_dict('records')
        
        if 'diario' in data:
            resultados['resumo'] = {
                'periodo': f"{data['diario']['date'].min().strftime('%Y-%m-%d')} a {data['diario']['date'].max().strftime('%Y-%m-%d')}",
                'num_registros': len(data['diario']),
                'rtos': data['diario']['rto'].unique().tolist(),
                'spark_spread_medio': data['diario']['spark_spread'].mean()
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Registros: {resultados['resumo']['num_registros']}")
            self.logger.info(f"  Spark spread médio: ${resultados['resumo']['spark_spread_medio']:.2f}/MWh")
            self.logger.info("")
            self.logger.info("  Spark spread médio por RTO (eficiência média):")
            
            if 'stats' in data:
                df_stats_media = data['stats'][data['stats']['eficiencia'] == 'media']
                for _, row in df_stats_media.iterrows():
                    self.logger.info(f"    {row['rto']}: ${row['spark_spread_mean']:.2f}/MWh (std: ${row['spark_spread_std']:.2f})")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = SparkSpreadAnalise()
    analise.run()


"""
ANÁLISE: Spark Spread
======================

Calcula e analisa o spark spread (margem bruta teórica de usinas a gás natural)
usando preços de eletricidade (wholesale) e preços de gás natural.

Fórmula: Spark Spread = Preço Eletricidade ($/MWh) - (Preço Gás ($/MMBtu) / (Eficiência × 0.293))

Fonte: 
- Preços de eletricidade: precos_wholesale
- Preços de gás natural: EIA Henry Hub

Uso:
    python -m analises.spark_spread.analise
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class SparkSpreadAnalise(BaseAnalise):
    """
    Análise de spark spread.
    
    Calcula a margem bruta teórica de usinas termoelétricas a gás natural
    usando preços de eletricidade e gás natural.
    """
    
    NOME = "spark_spread"
    VERSAO = "1.0.0"
    DESCRICAO = "Spark spread (margem bruta teórica de usinas a gás natural)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'spark_spread'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.eficiencias = self.config.get('parametros', {}).get('eficiencias', {})
        self.hub_to_ng_hub = self.config.get('parametros', {}).get('hub_to_ng_hub', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
    
    def _load_electricity_prices(self) -> pd.DataFrame:
        """
        Carrega dados de preços de eletricidade de precos_wholesale.
        
        Returns:
            DataFrame com preços de eletricidade
        """
        self.logger.info("Carregando preços de eletricidade de precos_wholesale...")
        
        fonte = self.config.get('fontes', [{}])[0]
        arquivo = fonte.get('arquivo', 'precos_diarios.parquet')
        
        # Caminho para dados de precos_wholesale
        precos_path = ROOT_DIR / 'output' / 'precos_wholesale' / 'data' / arquivo
        
        if not precos_path.exists():
            self.logger.error(f"Arquivo não encontrado: {precos_path}")
            self.logger.info("Execute primeiro: python -m analises.precos_wholesale.analise")
            return pd.DataFrame()
        
        df = pd.read_parquet(precos_path)
        self.logger.info(f"  Carregados {len(df)} registros de preços de eletricidade")
        self.logger.info(f"  Período: {df['trade_date'].min()} a {df['trade_date'].max()}")
        
        return df
    
    def _download_ng_prices(self) -> Optional[Path]:
        """
        Baixa dados de preços de gás natural (Henry Hub).
        
        Returns:
            Path do arquivo baixado ou None se erro
        """
        fonte = self.config.get('fontes', [{}])[1]
        url = fonte.get('url', 'https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm')
        
        # URL do arquivo Excel
        file_url = 'https://www.eia.gov/dnav/ng/xls/NG_PRI_FUT_S1_D.xls'
        output_path = self.raw_data_dir / 'ng_henry_hub_daily.xls'
        
        # Verificar se já existe
        if output_path.exists():
            self.logger.info(f"Arquivo já existe: {output_path}")
            return output_path
        
        self.logger.info("Baixando dados de preços de gás natural (Henry Hub)...")
        
        try:
            timeout = self.config.get('parametros', {}).get('timeout', 60)
            resp = requests.get(file_url, timeout=timeout)
            resp.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(resp.content)
            
            self.logger.info(f"  Salvo: {output_path} ({len(resp.content)/1024:.1f} KB)")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Erro ao baixar dados de gás natural: {e}")
            return None
    
    def _load_ng_prices(self) -> pd.DataFrame:
        """
        Carrega dados de preços de gás natural.
        
        Returns:
            DataFrame com preços de gás natural
        """
        file_path = self._download_ng_prices()
        
        if not file_path or not file_path.exists():
            return pd.DataFrame()
        
        self.logger.info("Carregando dados de preços de gás natural...")
        
        try:
            # Ler sheet "Data 1"
            df = pd.read_excel(file_path, sheet_name='Data 1', engine='xlrd')
            
            # Encontrar linha de cabeçalho (contém "Date")
            header_row = None
            for i, row in df.iterrows():
                if 'Date' in str(row.values):
                    header_row = i
                    break
            
            if header_row is None:
                self.logger.error("Não foi possível encontrar cabeçalho no arquivo")
                return pd.DataFrame()
            
            # Reler com cabeçalho correto
            df = pd.read_excel(file_path, sheet_name='Data 1', engine='xlrd', 
                             header=header_row, skiprows=header_row)
            
            # Limpar colunas
            df.columns = [str(c).strip() for c in df.columns]
            
            # Encontrar coluna de data e preço
            date_col = None
            price_col = None
            
            for col in df.columns:
                if 'Date' in col or 'date' in col.lower():
                    date_col = col
                if 'Spot Price' in col or 'Price' in col:
                    price_col = col
            
            if date_col is None or price_col is None:
                self.logger.error(f"Colunas não encontradas. Disponíveis: {df.columns.tolist()}")
                return pd.DataFrame()
            
            # Selecionar e limpar dados
            df_clean = df[[date_col, price_col]].copy()
            df_clean.columns = ['date', 'ng_price_usd_mmbtu']
            
            # Converter tipos
            df_clean['date'] = pd.to_datetime(df_clean['date'], errors='coerce')
            df_clean['ng_price_usd_mmbtu'] = pd.to_numeric(df_clean['ng_price_usd_mmbtu'], errors='coerce')
            
            # Filtrar dados válidos
            df_clean = df_clean[df_clean['date'].notna() & df_clean['ng_price_usd_mmbtu'].notna()].copy()
            df_clean = df_clean.sort_values('date')
            
            self.logger.info(f"  Carregados {len(df_clean)} registros de preços de gás natural")
            self.logger.info(f"  Período: {df_clean['date'].min()} a {df_clean['date'].max()}")
            
            return df_clean
            
        except Exception as e:
            self.logger.error(f"Erro ao ler arquivo de gás natural: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return pd.DataFrame()
    
    def _calculate_spark_spread(self, df_electricity: pd.DataFrame, 
                                df_ng: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Calcula spark spread para diferentes eficiências.
        
        Args:
            df_electricity: DataFrame com preços de eletricidade
            df_ng: DataFrame com preços de gás natural
            
        Returns:
            Dicionário com DataFrames de spark spread
        """
        self.logger.info("Calculando spark spread...")
        
        if df_electricity.empty or df_ng.empty:
            return {}
        
        # Preparar dados de eletricidade
        df_elec = df_electricity[['trade_date', 'hub', 'rto', 'price_avg']].copy()
        df_elec = df_elec.rename(columns={'trade_date': 'date', 'price_avg': 'elec_price_usd_mwh'})
        
        # Preparar dados de gás natural
        df_ng_clean = df_ng[['date', 'ng_price_usd_mmbtu']].copy()
        
        # Fazer merge por data
        df_merged = df_elec.merge(df_ng_clean, on='date', how='inner')
        
        if df_merged.empty:
            self.logger.warning("Nenhum overlap entre datas de eletricidade e gás natural")
            return {}
        
        self.logger.info(f"  Registros após merge: {len(df_merged)}")
        
        # Calcular spark spread para cada eficiência
        resultados = {}
        
        for eficiencia_nome, eficiencia_valor in self.eficiencias.items():
            # Fórmula: Spark Spread = Preço Eletricidade - (Preço Gás / (Eficiência × 0.293))
            # 0.293 é a conversão MMBtu para MWh (assumindo eficiência 100%)
            # Para eficiência η: 1 MMBtu gera η × 0.293 MWh
            # Custo gás por MWh = Preço_gás / (η × 0.293)
            
            df_ss = df_merged.copy()
            df_ss['custo_gas_mwh'] = df_ss['ng_price_usd_mmbtu'] / (eficiencia_valor * 0.293)
            df_ss['spark_spread'] = df_ss['elec_price_usd_mwh'] - df_ss['custo_gas_mwh']
            df_ss['eficiencia'] = eficiencia_nome
            df_ss['eficiencia_valor'] = eficiencia_valor
            
            resultados[eficiencia_nome] = df_ss
        
        # Consolidar todos os resultados
        df_all = pd.concat(resultados.values(), ignore_index=True)
        
        return {
            'diario': df_all,
            'por_eficiencia': resultados,
            'raw_merged': df_merged
        }
    
    def _process_data(self, data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Processa dados de spark spread.
        
        Args:
            data: Dicionário com DataFrames de spark spread
            
        Returns:
            Dicionário com DataFrames processados
        """
        self.logger.info("Processando dados de spark spread...")
        
        if 'diario' not in data or data['diario'].empty:
            return {}
        
        df = data['diario']
        
        # Extrair ano e mês
        df['ano'] = df['date'].dt.year
        df['mes'] = df['date'].dt.month
        
        # Agregar mensalmente
        df_mensal = df.groupby(['ano', 'mes', 'rto', 'eficiencia']).agg({
            'spark_spread': ['mean', 'std', 'min', 'max'],
            'elec_price_usd_mwh': 'mean',
            'ng_price_usd_mmbtu': 'mean',
            'custo_gas_mwh': 'mean'
        }).round(2)
        df_mensal.columns = ['_'.join(col) if col[1] else col[0] for col in df_mensal.columns]
        df_mensal = df_mensal.reset_index()
        
        # Estatísticas por RTO e eficiência
        df_stats = df.groupby(['rto', 'eficiencia']).agg({
            'spark_spread': ['mean', 'std', 'min', 'max', 'count']
        }).round(2)
        df_stats.columns = ['_'.join(col) for col in df_stats.columns]
        df_stats = df_stats.reset_index()
        
        return {
            'diario': df,
            'mensal': df_mensal,
            'stats': df_stats,
            'raw': data.get('raw_merged', pd.DataFrame())
        }
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações dos dados de spark spread.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'diario' not in data or data['diario'].empty:
            return saved_paths
        
        df = data['diario']
        
        # Gráfico 1: Evolução de spark spread por RTO (eficiencia média)
        df_media = df[df['eficiencia'] == 'media'].copy()
        
        if not df_media.empty:
            fig, ax = plt.subplots(figsize=(14, 8))
            
            for rto in df_media['rto'].unique():
                df_rto = df_media[df_media['rto'] == rto].sort_values('date')
                color = self.cores.get(rto, '#888')
                ax.plot(df_rto['date'], df_rto['spark_spread'], 
                       label=rto, linewidth=1.5, alpha=0.8, color=color)
            
            ax.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
            ax.set_xlabel('Data', fontsize=12)
            ax.set_ylabel('Spark Spread ($/MWh)', fontsize=12)
            ax.set_title('Evolução do Spark Spread por RTO (Eficiência Média)',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'evolucao_spark_spread')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 2: Comparativo de eficiências (CC vs CT)
        if 'por_eficiencia' in data:
            eficiencias_comp = ['combined_cycle', 'combustion_turbine']
            if all(ef in data['por_eficiencia'] for ef in eficiencias_comp):
                fig, ax = plt.subplots(figsize=(14, 8))
                
                for ef in eficiencias_comp:
                    df_ef = data['por_eficiencia'][ef].groupby('date')['spark_spread'].mean().reset_index()
                    df_ef = df_ef.sort_values('date')
                    
                    label = 'Ciclo Combinado (50%)' if ef == 'combined_cycle' else 'Turbina Combustão (35%)'
                    ax.plot(df_ef['date'], df_ef['spark_spread'], 
                           label=label, linewidth=2, alpha=0.8)
                
                ax.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
                ax.set_xlabel('Data', fontsize=12)
                ax.set_ylabel('Spark Spread Médio ($/MWh)', fontsize=12)
                ax.set_title('Comparativo de Spark Spread: Ciclo Combinado vs Turbina de Combustão',
                            fontsize=14, fontweight='bold')
                ax.legend()
                ax.grid(True, alpha=0.3)
                
                plt.tight_layout()
                path = self.salvar_grafico(fig, 'comparativo_eficiencias')
                saved_paths.append(path)
                plt.close()
        
        # Gráfico 3: Heatmap mensal por RTO
        if 'mensal' in data and not data['mensal'].empty:
            df_mensal = data['mensal']
            df_media_mensal = df_mensal[df_mensal['eficiencia'] == 'media'].copy()
            
            if not df_media_mensal.empty:
                # Criar pivot table
                df_pivot = df_media_mensal.pivot_table(
                    index='rto',
                    columns=['ano', 'mes'],
                    values='spark_spread_mean',
                    aggfunc='mean'
                )
                
                fig, ax = plt.subplots(figsize=(16, 8))
                
                im = ax.imshow(df_pivot.values, aspect='auto', cmap='RdYlGn', 
                              interpolation='nearest')
                
                ax.set_xticks(range(len(df_pivot.columns)))
                ax.set_xticklabels([f'{c[0]}-{c[1]:02d}' for c in df_pivot.columns], 
                                  rotation=45, ha='right', fontsize=8)
                ax.set_yticks(range(len(df_pivot.index)))
                ax.set_yticklabels(df_pivot.index, fontsize=10)
                
                ax.set_xlabel('Período (Ano-Mês)', fontsize=12)
                ax.set_ylabel('RTO', fontsize=12)
                ax.set_title('Heatmap de Spark Spread por RTO e Período',
                            fontsize=14, fontweight='bold')
                
                plt.colorbar(im, ax=ax, label='Spark Spread ($/MWh)')
                plt.tight_layout()
                path = self.salvar_grafico(fig, 'heatmap_spark_spread')
                saved_paths.append(path)
                plt.close()
        
        # Gráfico 4: Boxplot por RTO
        if not df.empty:
            df_media_box = df[df['eficiencia'] == 'media'].copy()
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            rtos = sorted(df_media_box['rto'].unique())
            data_box = [df_media_box[df_media_box['rto'] == rto]['spark_spread'].dropna() 
                       for rto in rtos]
            
            bp = ax.boxplot(data_box, tick_labels=rtos, patch_artist=True)
            
            # Colorir boxes
            for i, (patch, rto) in enumerate(zip(bp['boxes'], rtos)):
                patch.set_facecolor(self.cores.get(rto, '#888'))
                patch.set_alpha(0.7)
            
            ax.axhline(y=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
            ax.set_xlabel('RTO', fontsize=12)
            ax.set_ylabel('Spark Spread ($/MWh)', fontsize=12)
            ax.set_title('Distribuição de Spark Spread por RTO',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'boxplot_spark_spread')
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
        
        # 1. Carregar preços de eletricidade
        df_electricity = self._load_electricity_prices()
        if df_electricity.empty:
            return {'erro': 'Não foi possível carregar preços de eletricidade'}
        
        # 2. Carregar preços de gás natural
        df_ng = self._load_ng_prices()
        if df_ng.empty:
            return {'erro': 'Não foi possível carregar preços de gás natural'}
        
        # 3. Calcular spark spread
        spark_data = self._calculate_spark_spread(df_electricity, df_ng)
        if not spark_data:
            return {'erro': 'Não foi possível calcular spark spread'}
        
        # 4. Processar dados
        data = self._process_data(spark_data)
        
        # 5. Salvar dados
        if 'diario' in data:
            self.salvar_dados(data['diario'], 'spark_spread_diario', ['parquet', 'xlsx'])
        
        if 'mensal' in data:
            self.salvar_dados(data['mensal'], 'spark_spread_mensal', ['parquet', 'xlsx'])
        
        if 'stats' in data:
            self.salvar_dados(data['stats'], 'estatisticas_spark_spread', ['xlsx'])
        
        # 6. Criar visualizações (usar dados processados + raw para eficiências)
        viz_data = data.copy()
        viz_data['por_eficiencia'] = spark_data.get('por_eficiencia', {})
        self._create_visualizations(viz_data)
        
        # 7. Preparar resultados
        if 'stats' in data:
            resultados['estatisticas'] = data['stats'].to_dict('records')
        
        if 'diario' in data:
            resultados['resumo'] = {
                'periodo': f"{data['diario']['date'].min().strftime('%Y-%m-%d')} a {data['diario']['date'].max().strftime('%Y-%m-%d')}",
                'num_registros': len(data['diario']),
                'rtos': data['diario']['rto'].unique().tolist(),
                'spark_spread_medio': data['diario']['spark_spread'].mean()
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Registros: {resultados['resumo']['num_registros']}")
            self.logger.info(f"  Spark spread médio: ${resultados['resumo']['spark_spread_medio']:.2f}/MWh")
            self.logger.info("")
            self.logger.info("  Spark spread médio por RTO (eficiência média):")
            
            if 'stats' in data:
                df_stats_media = data['stats'][data['stats']['eficiencia'] == 'media']
                for _, row in df_stats_media.iterrows():
                    self.logger.info(f"    {row['rto']}: ${row['spark_spread_mean']:.2f}/MWh (std: ${row['spark_spread_std']:.2f})")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = SparkSpreadAnalise()
    analise.run()

