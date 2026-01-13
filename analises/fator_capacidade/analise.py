#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Fator de Capacidade
=============================

Calcula o fator de capacidade combinando dados de capacidade histórica
(cap_historica) e geração (geracao).

Fórmula: FC = Geração (MWh) / (Capacidade (MW) × Horas no Período)

Uso:
    python -m analises.fator_capacidade.analise
"""

import sys
from pathlib import Path
from typing import Dict, Any, List

import pandas as pd
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class FatorCapacidadeAnalise(BaseAnalise):
    """
    Análise de fator de capacidade.
    
    Combina dados de capacidade histórica (cap_historica) e geração (geracao)
    para calcular o fator de capacidade por usina, tecnologia e região.
    """
    
    NOME = "fator_capacidade"
    VERSAO = "1.0.0"
    DESCRICAO = "Fator de capacidade por usina, tecnologia e região"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'fator_capacidade'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_tecnologia = self.config.get('parametros', {}).get('grupos_tecnologia', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        self.horas_por_ano = self.config.get('parametros', {}).get('horas_por_ano', 8760)
    
    def _load_capacity_data(self) -> pd.DataFrame:
        """
        Carrega dados de capacidade da análise cap_historica.
        """
        self.logger.info("Carregando dados de capacidade...")
        
        fonte = next((f for f in self.config.get('fontes', []) if f['nome'] == 'cap_historica'), {})
        path = ROOT_DIR / fonte.get('path', 'output/cap_historica/data')
        arquivo = fonte.get('arquivo', 'capacidade_por_usina.parquet')
        
        file_path = path / arquivo
        
        if not file_path.exists():
            self.logger.error(f"Arquivo não encontrado: {file_path}")
            self.logger.info("Execute primeiro: python -m analises.cap_historica.analise")
            return pd.DataFrame()
        
        df = pd.read_parquet(file_path)
        self.logger.info(f"  Carregados {len(df)} registros de capacidade")
        
        return df
    
    def _load_generation_data(self) -> pd.DataFrame:
        """
        Carrega dados de geração da análise geracao.
        """
        self.logger.info("Carregando dados de geração...")
        
        fonte = next((f for f in self.config.get('fontes', []) if f['nome'] == 'geracao'), {})
        path = ROOT_DIR / fonte.get('path', 'output/geracao/data')
        arquivo = fonte.get('arquivo', 'geracao_por_usina.parquet')
        
        file_path = path / arquivo
        
        if not file_path.exists():
            self.logger.error(f"Arquivo não encontrado: {file_path}")
            self.logger.info("Execute primeiro: python -m analises.geracao.analise")
            return pd.DataFrame()
        
        df = pd.read_parquet(file_path)
        self.logger.info(f"  Carregados {len(df)} registros de geração")
        
        return df
    
    def _calculate_capacity_factor(self, df_cap: pd.DataFrame, df_gen: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Calcula o fator de capacidade combinando capacidade e geração.
        
        Args:
            df_cap: DataFrame de capacidade por usina
            df_gen: DataFrame de geração por usina
            
        Returns:
            Dicionário com DataFrames de fator de capacidade
        """
        self.logger.info("Calculando fator de capacidade...")
        
        if df_cap.empty or df_gen.empty:
            return {}
        
        # Padronizar nomes de colunas
        df_cap = df_cap.rename(columns={'plant_id': 'plant_id', 'ano': 'ano', 'capacity_mw': 'capacity_mw'})
        df_gen = df_gen.rename(columns={'plant_id': 'plant_id', 'ano': 'ano', 'generation_mwh': 'generation_mwh'})
        
        # Agregar capacidade por usina e ano (pode haver múltiplos geradores)
        cap_agg = df_cap.groupby(['plant_id', 'ano']).agg({
            'capacity_mw': 'sum',
            'state': 'first',
            'tech_group': 'first'
        }).reset_index()
        
        # Agregar geração por usina e ano
        gen_agg = df_gen.groupby(['plant_id', 'ano']).agg({
            'generation_mwh': 'sum',
            'state': 'first',
            'fonte_group': 'first'
        }).reset_index()
        
        # Join capacidade e geração
        df_merged = pd.merge(
            cap_agg, 
            gen_agg[['plant_id', 'ano', 'generation_mwh']], 
            on=['plant_id', 'ano'],
            how='inner'
        )
        
        self.logger.info(f"  Registros após merge: {len(df_merged)}")
        
        # Calcular fator de capacidade
        # FC = Geração (MWh) / (Capacidade (MW) × Horas)
        df_merged['capacity_factor'] = (
            df_merged['generation_mwh'] / 
            (df_merged['capacity_mw'] * self.horas_por_ano)
        ) * 100  # Converter para percentual
        
        # Filtrar valores inválidos
        df_merged = df_merged[
            (df_merged['capacity_factor'] >= 0) & 
            (df_merged['capacity_factor'] <= 150)  # Permitir até 150% para casos especiais
        ].copy()
        
        # 1. FC por usina e ano
        fc_by_plant = df_merged[['plant_id', 'ano', 'state', 'tech_group', 
                                 'capacity_mw', 'generation_mwh', 'capacity_factor']].copy()
        
        # 2. FC médio por tecnologia e ano (ponderado por capacidade)
        fc_by_tech = df_merged.groupby(['tech_group', 'ano']).apply(
            lambda x: (x['capacity_factor'] * x['capacity_mw']).sum() / x['capacity_mw'].sum()
        ).reset_index(name='capacity_factor')
        
        fc_by_tech_pivot = fc_by_tech.pivot(
            index='ano',
            columns='tech_group',
            values='capacity_factor'
        ).fillna(0)
        
        # 3. FC médio por estado e ano
        fc_by_state = df_merged.groupby(['state', 'ano']).apply(
            lambda x: (x['capacity_factor'] * x['capacity_mw']).sum() / x['capacity_mw'].sum()
        ).reset_index(name='capacity_factor')
        
        # 4. FC médio nacional por ano
        fc_national = df_merged.groupby('ano').apply(
            lambda x: (x['capacity_factor'] * x['capacity_mw']).sum() / x['capacity_mw'].sum()
        )
        
        return {
            'by_plant': fc_by_plant,
            'by_tech': fc_by_tech_pivot,
            'by_state': fc_by_state,
            'national': fc_national,
            'merged_raw': df_merged
        }
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações do fator de capacidade.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'by_tech' not in data or data['by_tech'].empty:
            return saved_paths
        
        fc_by_tech = data['by_tech']
        
        # Gráfico 1: FC por tecnologia (linhas)
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for col in fc_by_tech.columns:
            color = self.cores.get(col, '#888')
            ax.plot(fc_by_tech.index, fc_by_tech[col], 
                   label=col, linewidth=2.5, marker='o', markersize=6, color=color)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Fator de Capacidade (%)', fontsize=12)
        ax.set_title('Fator de Capacidade por Tecnologia',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 100)
        
        # Adicionar linhas de referência
        ax.axhline(y=90, color='gray', linestyle='--', alpha=0.5, label='Nuclear típico')
        ax.axhline(y=35, color='gray', linestyle=':', alpha=0.5, label='Wind típico')
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'fc_por_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Comparação de FC por tecnologia (último ano)
        ultimo_ano = fc_by_tech.index.max()
        fc_ultimo = fc_by_tech.loc[ultimo_ano].sort_values(ascending=True)
        
        fig, ax = plt.subplots(figsize=(12, 8))
        
        colors = [self.cores.get(tech, '#888') for tech in fc_ultimo.index]
        bars = ax.barh(fc_ultimo.index, fc_ultimo.values, color=colors, alpha=0.8)
        
        ax.set_xlabel('Fator de Capacidade (%)', fontsize=12)
        ax.set_title(f'Fator de Capacidade por Tecnologia ({ultimo_ano})',
                    fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='x')
        ax.set_xlim(0, 100)
        
        # Adicionar valores nas barras
        for bar, val in zip(bars, fc_ultimo.values):
            ax.text(val + 1, bar.get_y() + bar.get_height()/2, 
                   f'{val:.1f}%', va='center', fontsize=10)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'fc_comparacao_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: FC nacional ao longo do tempo
        if 'national' in data:
            fig, ax = plt.subplots(figsize=(12, 6))
            
            data['national'].plot(ax=ax, kind='line', marker='o', 
                                  color='#3498db', linewidth=2.5, markersize=8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Fator de Capacidade Médio (%)', fontsize=12)
            ax.set_title('Fator de Capacidade Médio Nacional',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'fc_nacional')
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
        
        # 1. Carregar dados das análises anteriores
        df_cap = self._load_capacity_data()
        df_gen = self._load_generation_data()
        
        if df_cap.empty or df_gen.empty:
            self.logger.error("Dados de capacidade ou geração não disponíveis")
            self.logger.info("Execute primeiro:")
            self.logger.info("  python -m analises.cap_historica.analise")
            self.logger.info("  python -m analises.geracao.analise")
            return {'erro': 'Dados fonte não disponíveis'}
        
        # 2. Calcular fator de capacidade
        data = self._calculate_capacity_factor(df_cap, df_gen)
        
        if not data:
            self.logger.error("Erro no cálculo do fator de capacidade")
            return {'erro': 'Erro no cálculo'}
        
        # 3. Salvar dados
        if 'by_plant' in data:
            self.salvar_dados(data['by_plant'], 'fc_por_usina', ['parquet', 'xlsx'])
        
        if 'by_tech' in data:
            self.salvar_dados(data['by_tech'].reset_index(), 'fc_por_tecnologia', ['parquet', 'xlsx'])
        
        if 'by_state' in data:
            self.salvar_dados(data['by_state'], 'fc_por_estado', ['parquet', 'xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'by_tech' in data:
            fc_by_tech = data['by_tech']
            
            ultimo_ano = fc_by_tech.index.max()
            resultados['resumo'] = {
                'periodo': f"{fc_by_tech.index.min()}-{ultimo_ano}",
                'fc_por_tecnologia': fc_by_tech.loc[ultimo_ano].to_dict()
            }
        
        if 'national' in data:
            resultados['fc_nacional'] = data['national'].to_dict()
        
        if 'by_plant' in data:
            resultados['num_usinas'] = data['by_plant']['plant_id'].nunique()
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Número de usinas: {resultados.get('num_usinas', 'N/A')}")
            self.logger.info("")
            self.logger.info(f"  Fator de Capacidade por Tecnologia ({ultimo_ano}):")
            for tech, fc in sorted(resultados['resumo']['fc_por_tecnologia'].items(), 
                                  key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {tech}: {fc:.1f}%")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = FatorCapacidadeAnalise()
    analise.run()

# -*- coding: utf-8 -*-
"""
ANÁLISE: Fator de Capacidade
=============================

Calcula o fator de capacidade combinando dados de capacidade histórica
(cap_historica) e geração (geracao).

Fórmula: FC = Geração (MWh) / (Capacidade (MW) × Horas no Período)

Uso:
    python -m analises.fator_capacidade.analise
"""

import sys
from pathlib import Path
from typing import Dict, Any, List

import pandas as pd
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


class FatorCapacidadeAnalise(BaseAnalise):
    """
    Análise de fator de capacidade.
    
    Combina dados de capacidade histórica (cap_historica) e geração (geracao)
    para calcular o fator de capacidade por usina, tecnologia e região.
    """
    
    NOME = "fator_capacidade"
    VERSAO = "1.0.0"
    DESCRICAO = "Fator de capacidade por usina, tecnologia e região"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'fator_capacidade'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_tecnologia = self.config.get('parametros', {}).get('grupos_tecnologia', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
        self.horas_por_ano = self.config.get('parametros', {}).get('horas_por_ano', 8760)
    
    def _load_capacity_data(self) -> pd.DataFrame:
        """
        Carrega dados de capacidade da análise cap_historica.
        """
        self.logger.info("Carregando dados de capacidade...")
        
        fonte = next((f for f in self.config.get('fontes', []) if f['nome'] == 'cap_historica'), {})
        path = ROOT_DIR / fonte.get('path', 'output/cap_historica/data')
        arquivo = fonte.get('arquivo', 'capacidade_por_usina.parquet')
        
        file_path = path / arquivo
        
        if not file_path.exists():
            self.logger.error(f"Arquivo não encontrado: {file_path}")
            self.logger.info("Execute primeiro: python -m analises.cap_historica.analise")
            return pd.DataFrame()
        
        df = pd.read_parquet(file_path)
        self.logger.info(f"  Carregados {len(df)} registros de capacidade")
        
        return df
    
    def _load_generation_data(self) -> pd.DataFrame:
        """
        Carrega dados de geração da análise geracao.
        """
        self.logger.info("Carregando dados de geração...")
        
        fonte = next((f for f in self.config.get('fontes', []) if f['nome'] == 'geracao'), {})
        path = ROOT_DIR / fonte.get('path', 'output/geracao/data')
        arquivo = fonte.get('arquivo', 'geracao_por_usina.parquet')
        
        file_path = path / arquivo
        
        if not file_path.exists():
            self.logger.error(f"Arquivo não encontrado: {file_path}")
            self.logger.info("Execute primeiro: python -m analises.geracao.analise")
            return pd.DataFrame()
        
        df = pd.read_parquet(file_path)
        self.logger.info(f"  Carregados {len(df)} registros de geração")
        
        return df
    
    def _calculate_capacity_factor(self, df_cap: pd.DataFrame, df_gen: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Calcula o fator de capacidade combinando capacidade e geração.
        
        Args:
            df_cap: DataFrame de capacidade por usina
            df_gen: DataFrame de geração por usina
            
        Returns:
            Dicionário com DataFrames de fator de capacidade
        """
        self.logger.info("Calculando fator de capacidade...")
        
        if df_cap.empty or df_gen.empty:
            return {}
        
        # Padronizar nomes de colunas
        df_cap = df_cap.rename(columns={'plant_id': 'plant_id', 'ano': 'ano', 'capacity_mw': 'capacity_mw'})
        df_gen = df_gen.rename(columns={'plant_id': 'plant_id', 'ano': 'ano', 'generation_mwh': 'generation_mwh'})
        
        # Agregar capacidade por usina e ano (pode haver múltiplos geradores)
        cap_agg = df_cap.groupby(['plant_id', 'ano']).agg({
            'capacity_mw': 'sum',
            'state': 'first',
            'tech_group': 'first'
        }).reset_index()
        
        # Agregar geração por usina e ano
        gen_agg = df_gen.groupby(['plant_id', 'ano']).agg({
            'generation_mwh': 'sum',
            'state': 'first',
            'fonte_group': 'first'
        }).reset_index()
        
        # Join capacidade e geração
        df_merged = pd.merge(
            cap_agg, 
            gen_agg[['plant_id', 'ano', 'generation_mwh']], 
            on=['plant_id', 'ano'],
            how='inner'
        )
        
        self.logger.info(f"  Registros após merge: {len(df_merged)}")
        
        # Calcular fator de capacidade
        # FC = Geração (MWh) / (Capacidade (MW) × Horas)
        df_merged['capacity_factor'] = (
            df_merged['generation_mwh'] / 
            (df_merged['capacity_mw'] * self.horas_por_ano)
        ) * 100  # Converter para percentual
        
        # Filtrar valores inválidos
        df_merged = df_merged[
            (df_merged['capacity_factor'] >= 0) & 
            (df_merged['capacity_factor'] <= 150)  # Permitir até 150% para casos especiais
        ].copy()
        
        # 1. FC por usina e ano
        fc_by_plant = df_merged[['plant_id', 'ano', 'state', 'tech_group', 
                                 'capacity_mw', 'generation_mwh', 'capacity_factor']].copy()
        
        # 2. FC médio por tecnologia e ano (ponderado por capacidade)
        fc_by_tech = df_merged.groupby(['tech_group', 'ano']).apply(
            lambda x: (x['capacity_factor'] * x['capacity_mw']).sum() / x['capacity_mw'].sum()
        ).reset_index(name='capacity_factor')
        
        fc_by_tech_pivot = fc_by_tech.pivot(
            index='ano',
            columns='tech_group',
            values='capacity_factor'
        ).fillna(0)
        
        # 3. FC médio por estado e ano
        fc_by_state = df_merged.groupby(['state', 'ano']).apply(
            lambda x: (x['capacity_factor'] * x['capacity_mw']).sum() / x['capacity_mw'].sum()
        ).reset_index(name='capacity_factor')
        
        # 4. FC médio nacional por ano
        fc_national = df_merged.groupby('ano').apply(
            lambda x: (x['capacity_factor'] * x['capacity_mw']).sum() / x['capacity_mw'].sum()
        )
        
        return {
            'by_plant': fc_by_plant,
            'by_tech': fc_by_tech_pivot,
            'by_state': fc_by_state,
            'national': fc_national,
            'merged_raw': df_merged
        }
    
    def _create_visualizations(self, data: Dict[str, pd.DataFrame]) -> List[Path]:
        """
        Cria visualizações do fator de capacidade.
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if 'by_tech' not in data or data['by_tech'].empty:
            return saved_paths
        
        fc_by_tech = data['by_tech']
        
        # Gráfico 1: FC por tecnologia (linhas)
        fig, ax = plt.subplots(figsize=(14, 8))
        
        for col in fc_by_tech.columns:
            color = self.cores.get(col, '#888')
            ax.plot(fc_by_tech.index, fc_by_tech[col], 
                   label=col, linewidth=2.5, marker='o', markersize=6, color=color)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Fator de Capacidade (%)', fontsize=12)
        ax.set_title('Fator de Capacidade por Tecnologia',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 100)
        
        # Adicionar linhas de referência
        ax.axhline(y=90, color='gray', linestyle='--', alpha=0.5, label='Nuclear típico')
        ax.axhline(y=35, color='gray', linestyle=':', alpha=0.5, label='Wind típico')
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'fc_por_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Comparação de FC por tecnologia (último ano)
        ultimo_ano = fc_by_tech.index.max()
        fc_ultimo = fc_by_tech.loc[ultimo_ano].sort_values(ascending=True)
        
        fig, ax = plt.subplots(figsize=(12, 8))
        
        colors = [self.cores.get(tech, '#888') for tech in fc_ultimo.index]
        bars = ax.barh(fc_ultimo.index, fc_ultimo.values, color=colors, alpha=0.8)
        
        ax.set_xlabel('Fator de Capacidade (%)', fontsize=12)
        ax.set_title(f'Fator de Capacidade por Tecnologia ({ultimo_ano})',
                    fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='x')
        ax.set_xlim(0, 100)
        
        # Adicionar valores nas barras
        for bar, val in zip(bars, fc_ultimo.values):
            ax.text(val + 1, bar.get_y() + bar.get_height()/2, 
                   f'{val:.1f}%', va='center', fontsize=10)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'fc_comparacao_tecnologia')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 3: FC nacional ao longo do tempo
        if 'national' in data:
            fig, ax = plt.subplots(figsize=(12, 6))
            
            data['national'].plot(ax=ax, kind='line', marker='o', 
                                  color='#3498db', linewidth=2.5, markersize=8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Fator de Capacidade Médio (%)', fontsize=12)
            ax.set_title('Fator de Capacidade Médio Nacional',
                        fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'fc_nacional')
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
        
        # 1. Carregar dados das análises anteriores
        df_cap = self._load_capacity_data()
        df_gen = self._load_generation_data()
        
        if df_cap.empty or df_gen.empty:
            self.logger.error("Dados de capacidade ou geração não disponíveis")
            self.logger.info("Execute primeiro:")
            self.logger.info("  python -m analises.cap_historica.analise")
            self.logger.info("  python -m analises.geracao.analise")
            return {'erro': 'Dados fonte não disponíveis'}
        
        # 2. Calcular fator de capacidade
        data = self._calculate_capacity_factor(df_cap, df_gen)
        
        if not data:
            self.logger.error("Erro no cálculo do fator de capacidade")
            return {'erro': 'Erro no cálculo'}
        
        # 3. Salvar dados
        if 'by_plant' in data:
            self.salvar_dados(data['by_plant'], 'fc_por_usina', ['parquet', 'xlsx'])
        
        if 'by_tech' in data:
            self.salvar_dados(data['by_tech'].reset_index(), 'fc_por_tecnologia', ['parquet', 'xlsx'])
        
        if 'by_state' in data:
            self.salvar_dados(data['by_state'], 'fc_por_estado', ['parquet', 'xlsx'])
        
        # 4. Criar visualizações
        self._create_visualizations(data)
        
        # 5. Preparar resultados
        if 'by_tech' in data:
            fc_by_tech = data['by_tech']
            
            ultimo_ano = fc_by_tech.index.max()
            resultados['resumo'] = {
                'periodo': f"{fc_by_tech.index.min()}-{ultimo_ano}",
                'fc_por_tecnologia': fc_by_tech.loc[ultimo_ano].to_dict()
            }
        
        if 'national' in data:
            resultados['fc_nacional'] = data['national'].to_dict()
        
        if 'by_plant' in data:
            resultados['num_usinas'] = data['by_plant']['plant_id'].nunique()
        
        # Log resumo
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("RESUMO")
        self.logger.info("=" * 60)
        
        if 'resumo' in resultados:
            self.logger.info(f"  Período: {resultados['resumo']['periodo']}")
            self.logger.info(f"  Número de usinas: {resultados.get('num_usinas', 'N/A')}")
            self.logger.info("")
            self.logger.info(f"  Fator de Capacidade por Tecnologia ({ultimo_ano}):")
            for tech, fc in sorted(resultados['resumo']['fc_por_tecnologia'].items(), 
                                  key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {tech}: {fc:.1f}%")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = FatorCapacidadeAnalise()
    analise.run()

