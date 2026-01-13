#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Capacidade Projetada (Bottom-Up)
==========================================

Projeta a capacidade instalada futura baseado em projetos reais:
- Geradores planejados (EIA-860M sheet Planned)
- Geradores em operação (EIA-860M sheet Operating)
- Retiradas planejadas

Fonte: EIA-860M (Monthly Update to the Annual Electric Generator Report)

Uso:
    python -m analises.cap_projetada.analise
"""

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


class CapacidadeProjetadaAnalise(BaseAnalise):
    """
    Análise de capacidade projetada usando abordagem bottom-up.
    
    Combina dados reais de projetos planejados e capacidade existente
    para projetar a evolução da capacidade instalada.
    """
    
    NOME = "cap_projetada"
    VERSAO = "1.0.0"
    DESCRICAO = "Projeção de capacidade baseada em projetos reais (EIA-860M)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'cap_projetada'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_tecnologia = self.config.get('parametros', {}).get('grupos_tecnologia', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
    
    def _download_eia860m(self) -> Optional[Path]:
        """
        Baixa arquivo EIA-860M mais recente.
        
        Returns:
            Path do arquivo baixado ou None se falhar
        """
        fonte = next((f for f in self.config.get('fontes', []) if f['nome'] == 'EIA-860M'), {})
        arquivo = fonte.get('arquivo', 'november_generator2025.xlsx')
        url = f"https://www.eia.gov/electricity/data/eia860m/xls/{arquivo}"
        
        output_path = self.raw_data_dir / arquivo
        
        if output_path.exists():
            self.logger.info(f"Arquivo já existe: {output_path}")
            return output_path
        
        self.logger.info(f"Baixando EIA-860M de {url}...")
        
        try:
            timeout = self.config.get('parametros', {}).get('timeout', 120)
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(resp.content)
            
            self.logger.info(f"  Salvo: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Erro ao baixar: {e}")
            return None
    
    def _read_sheet(self, file_path: Path, sheet_name: str) -> pd.DataFrame:
        """
        Lê uma sheet do arquivo EIA-860M.
        
        Args:
            file_path: Caminho do arquivo
            sheet_name: Nome da sheet
            
        Returns:
            DataFrame com dados
        """
        self.logger.info(f"Lendo sheet '{sheet_name}'...")
        
        df = pd.read_excel(file_path, sheet_name=sheet_name, header=2)
        df = df.dropna(how='all', axis=1)
        df = df.dropna(how='all', axis=0)
        
        self.logger.debug(f"  Registros: {len(df)}")
        
        return df
    
    def _map_columns(self, df: pd.DataFrame, include_retirement: bool = False) -> pd.DataFrame:
        """
        Mapeia colunas do DataFrame para nomes padronizados.
        
        Args:
            df: DataFrame original
            include_retirement: Se True, inclui coluna de retirada planejada
            
        Returns:
            DataFrame com colunas mapeadas
        """
        col_map = {}
        
        for col in df.columns:
            col_lower = str(col).lower()
            
            # Capacidade: especificamente "Nameplate Capacity (MW)", não "Energy Capacity"
            if col == 'Nameplate Capacity (MW)':
                col_map['capacity_mw'] = col
            elif 'technology' in col_lower and 'technology' not in col_map:
                col_map['technology'] = col
            # Ano de operação: específicamente Year, não Month
            elif col in ['Operating Year', 'Planned Operation Year'] and 'operating_year' not in col_map:
                col_map['operating_year'] = col
            elif 'state' in col_lower and 'name' not in col_lower and 'state' not in col_map:
                col_map['state'] = col
            elif col_lower == 'status':
                col_map['status'] = col
            elif 'plant name' in col_lower and 'plant_name' not in col_map:
                col_map['plant_name'] = col
            elif include_retirement and col == 'Planned Retirement Year':
                col_map['retirement_year'] = col
        
        self.logger.debug(f"Mapeamento de colunas: {col_map}")
        
        # Criar DataFrame limpo
        df_clean = pd.DataFrame()
        for new_col, old_col in col_map.items():
            if old_col in df.columns:
                df_clean[new_col] = df[old_col]
        
        # Converter tipos
        if 'capacity_mw' in df_clean.columns:
            df_clean['capacity_mw'] = pd.to_numeric(df_clean['capacity_mw'], errors='coerce')
        
        if 'operating_year' in df_clean.columns:
            df_clean['operating_year'] = pd.to_numeric(df_clean['operating_year'], errors='coerce')
        
        if 'retirement_year' in df_clean.columns:
            df_clean['retirement_year'] = pd.to_numeric(df_clean['retirement_year'], errors='coerce')
        
        return df_clean
    
    def _group_technology(self, tech: str) -> str:
        """
        Mapeia tecnologia detalhada para grupo agregado.
        
        Args:
            tech: Nome da tecnologia
            
        Returns:
            Nome do grupo
        """
        for group_name, techs in self.grupos_tecnologia.items():
            if any(t.lower() in str(tech).lower() for t in techs):
                return group_name
        return 'Other'
    
    def _analyze_planned(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analisa capacidade planejada.
        
        Args:
            df: DataFrame de geradores planejados
            
        Returns:
            Dicionário com análises
        """
        self.logger.info("Analisando capacidade planejada...")
        
        filtros = self.config.get('filtros', {})
        ano_inicio = filtros.get('periodo', {}).get('horizonte_inicio', 2024)
        ano_fim = filtros.get('periodo', {}).get('horizonte_fim', 2035)
        
        resultados = {
            'total_gw': df['capacity_mw'].sum() / 1000,
            'num_projetos': len(df),
            'por_tecnologia': {},
            'por_ano': {},
            'pivot': None
        }
        
        # Por tecnologia
        if 'technology' in df.columns:
            cap_by_tech = df.groupby('technology')['capacity_mw'].sum().sort_values(ascending=False)
            resultados['por_tecnologia'] = (cap_by_tech / 1000).to_dict()
        
        # Por ano
        if 'operating_year' in df.columns:
            df_filtered = df[
                (df['operating_year'] >= ano_inicio) & 
                (df['operating_year'] <= ano_fim)
            ]
            
            cap_by_year = df_filtered.groupby('operating_year')['capacity_mw'].sum() / 1000
            resultados['por_ano'] = cap_by_year.to_dict()
            
            # Pivot por tecnologia e ano
            if 'technology' in df_filtered.columns:
                pivot = df_filtered.pivot_table(
                    index='operating_year',
                    columns='technology',
                    values='capacity_mw',
                    aggfunc='sum'
                ).fillna(0) / 1000
                
                # Agrupar tecnologias
                pivot_grouped = pd.DataFrame(index=pivot.index)
                
                for group_name in self.grupos_tecnologia.keys():
                    techs = self.grupos_tecnologia[group_name]
                    cols = [c for c in pivot.columns if any(t.lower() in c.lower() for t in techs)]
                    if cols:
                        pivot_grouped[group_name] = pivot[cols].sum(axis=1)
                
                # Other
                used_cols = []
                for techs in self.grupos_tecnologia.values():
                    for t in techs:
                        used_cols.extend([c for c in pivot.columns if t.lower() in c.lower()])
                other_cols = [c for c in pivot.columns if c not in used_cols]
                if other_cols:
                    pivot_grouped['Other'] = pivot[other_cols].sum(axis=1)
                
                resultados['pivot'] = pivot_grouped
        
        return resultados
    
    def _calculate_current_capacity(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Calcula capacidade atual por grupo de tecnologia.
        
        Args:
            df: DataFrame de geradores em operação
            
        Returns:
            Dicionário grupo -> capacidade em GW
        """
        self.logger.info("Calculando capacidade atual...")
        
        current = {}
        
        self.logger.debug(f"  Colunas disponíveis: {df.columns.tolist()}")
        self.logger.debug(f"  Total registros: {len(df)}")
        
        if 'technology' in df.columns and 'capacity_mw' in df.columns:
            total_cap = df['capacity_mw'].sum() / 1000
            self.logger.info(f"  Capacidade total no DataFrame: {total_cap:.1f} GW")
            
            for tech, cap in df.groupby('technology')['capacity_mw'].sum().items():
                group = self._group_technology(tech)
                current[group] = current.get(group, 0) + cap / 1000
            
            self.logger.info(f"  Capacidade por grupo:")
            for g, c in sorted(current.items(), key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {g}: {c:.1f} GW")
        else:
            self.logger.error(f"  Colunas 'technology' ou 'capacity_mw' não encontradas!")
        
        return current
    
    def _analyze_retirements(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analisa retiradas planejadas de geradores.
        
        Args:
            df: DataFrame de geradores em operação (com coluna retirement_year)
            
        Returns:
            Dicionário com análises de retiradas
        """
        self.logger.info("Analisando retiradas planejadas...")
        
        filtros = self.config.get('filtros', {})
        ano_inicio = filtros.get('periodo', {}).get('horizonte_inicio', 2024)
        ano_fim = filtros.get('periodo', {}).get('horizonte_fim', 2035)
        
        resultados = {
            'total_gw': 0,
            'num_usinas': 0,
            'por_tecnologia': {},
            'por_ano': {},
            'pivot': None
        }
        
        if 'retirement_year' not in df.columns:
            self.logger.warning("Coluna retirement_year não encontrada")
            return resultados
        
        # Filtrar geradores com retirada planejada
        df_ret = df[df['retirement_year'].notna()].copy()
        df_ret = df_ret[
            (df_ret['retirement_year'] >= ano_inicio) & 
            (df_ret['retirement_year'] <= ano_fim)
        ]
        
        if df_ret.empty:
            self.logger.info("Nenhuma retirada planejada no período")
            return resultados
        
        resultados['total_gw'] = df_ret['capacity_mw'].sum() / 1000
        resultados['num_usinas'] = len(df_ret)
        
        self.logger.info(f"  Retiradas planejadas: {resultados['num_usinas']} usinas, {resultados['total_gw']:.1f} GW")
        
        # Por tecnologia
        if 'technology' in df_ret.columns:
            cap_by_tech = df_ret.groupby('technology')['capacity_mw'].sum().sort_values(ascending=False)
            resultados['por_tecnologia'] = (cap_by_tech / 1000).to_dict()
        
        # Por ano
        cap_by_year = df_ret.groupby('retirement_year')['capacity_mw'].sum() / 1000
        resultados['por_ano'] = cap_by_year.to_dict()
        
        # Pivot por tecnologia e ano
        if 'technology' in df_ret.columns:
            pivot = df_ret.pivot_table(
                index='retirement_year',
                columns='technology',
                values='capacity_mw',
                aggfunc='sum'
            ).fillna(0) / 1000
            
            # Agrupar tecnologias
            pivot_grouped = pd.DataFrame(index=pivot.index)
            
            for group_name in self.grupos_tecnologia.keys():
                techs = self.grupos_tecnologia[group_name]
                cols = [c for c in pivot.columns if any(t.lower() in c.lower() for t in techs)]
                if cols:
                    pivot_grouped[group_name] = pivot[cols].sum(axis=1)
            
            # Other
            used_cols = []
            for techs in self.grupos_tecnologia.values():
                for t in techs:
                    used_cols.extend([c for c in pivot.columns if t.lower() in c.lower()])
            other_cols = [c for c in pivot.columns if c not in used_cols]
            if other_cols:
                pivot_grouped['Other'] = pivot[other_cols].sum(axis=1)
            
            resultados['pivot'] = pivot_grouped
        
        return resultados
    
    def _create_projection(self, current: Dict[str, float], 
                          pivot_planned: pd.DataFrame,
                          pivot_retirements: pd.DataFrame = None) -> pd.DataFrame:
        """
        Cria projeção acumulada de capacidade.
        
        Fórmula: Capacidade(ano) = Capacidade(ano-1) + Adições(ano) - Retiradas(ano)
        
        Args:
            current: Capacidade atual por grupo
            pivot_planned: Adições planejadas por ano e grupo
            pivot_retirements: Retiradas planejadas por ano e grupo
            
        Returns:
            DataFrame com projeção
        """
        self.logger.info("Criando projeção de capacidade (com retiradas)...")
        
        if pivot_planned is None or pivot_planned.empty:
            return pd.DataFrame()
        
        anos = range(2024, int(pivot_planned.index.max()) + 1)
        projection = pd.DataFrame(index=anos)
        
        # Todas as tecnologias (capacidade atual + adições + retiradas)
        all_techs = set(current.keys())
        all_techs.update(pivot_planned.columns)
        if pivot_retirements is not None and not pivot_retirements.empty:
            all_techs.update(pivot_retirements.columns)
        
        self.logger.info(f"  Tecnologias na projeção: {sorted(all_techs)}")
        self.logger.info(f"  Capacidade atual total: {sum(current.values()):.1f} GW")
        
        for tech in all_techs:
            base_cap = current.get(tech, 0)
            cumulative = [base_cap]
            
            for year in list(anos)[1:]:
                # Adições
                added = 0
                if pivot_planned is not None and tech in pivot_planned.columns and year in pivot_planned.index:
                    added = pivot_planned.loc[year, tech]
                
                # Retiradas
                retired = 0
                if pivot_retirements is not None and tech in pivot_retirements.columns and year in pivot_retirements.index:
                    retired = pivot_retirements.loc[year, tech]
                
                # Projeção = anterior + adições - retiradas
                new_cap = cumulative[-1] + added - retired
                cumulative.append(max(0, new_cap))  # Não pode ser negativo
            
            projection[tech] = cumulative
        
        return projection
    
    def _create_visualizations(self, projection: pd.DataFrame, 
                               analise_planned: Dict,
                               analise_retirements: Dict = None) -> List[Path]:
        """
        Cria visualizações da projeção.
        
        Args:
            projection: DataFrame com projeção
            analise_planned: Resultados da análise de adições
            analise_retirements: Resultados da análise de retiradas
            
        Returns:
            Lista de paths salvos
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if projection.empty:
            return saved_paths
        
        # Gráfico 1: Área empilhada - Projeção
        fig, ax = plt.subplots(figsize=(14, 8))
        
        plot_colors = [self.cores.get(c, '#888') for c in projection.columns]
        projection.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Projeção de Capacidade - Baseado em Projetos Planejados (EIA-860M)',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'projecao_capacidade')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Adições por ano
        if analise_planned.get('pivot') is not None:
            pivot = analise_planned['pivot']
            
            fig, ax = plt.subplots(figsize=(14, 8))
            pivot.plot.bar(ax=ax, color=plot_colors, alpha=0.8, width=0.8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Capacidade Adicionada (GW)', fontsize=12)
            ax.set_title('Adições Planejadas por Ano e Tecnologia',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper right')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Rotacionar labels do eixo X
            plt.xticks(rotation=0)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'adicoes_por_ano')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 3: Retiradas por ano
        if analise_retirements and analise_retirements.get('pivot') is not None:
            pivot_ret = analise_retirements['pivot']
            
            if not pivot_ret.empty:
                fig, ax = plt.subplots(figsize=(14, 8))
                
                # Cores para retiradas (tons mais escuros/avermelhados)
                ret_colors = [self.cores.get(c, '#888') for c in pivot_ret.columns]
                pivot_ret.plot.bar(ax=ax, color=ret_colors, alpha=0.8, width=0.8)
                
                ax.set_xlabel('Ano', fontsize=12)
                ax.set_ylabel('Capacidade Retirada (GW)', fontsize=12)
                ax.set_title('Retiradas Planejadas por Ano e Tecnologia',
                            fontsize=14, fontweight='bold')
                ax.legend(loc='upper right')
                ax.grid(True, alpha=0.3, axis='y')
                
                # Rotacionar labels do eixo X
                plt.xticks(rotation=0)
                
                # Adicionar total por ano no topo das barras
                for i, (idx, row) in enumerate(pivot_ret.iterrows()):
                    total = row.sum()
                    if total > 0:
                        ax.annotate(f'{total:.1f}', 
                                   xy=(i, total), 
                                   ha='center', va='bottom',
                                   fontsize=9, fontweight='bold')
                
                plt.tight_layout()
                path = self.salvar_grafico(fig, 'retiradas_por_ano')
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
        
        # 1. Baixar dados
        file_path = self._download_eia860m()
        
        if not file_path or not file_path.exists():
            self.logger.error("Não foi possível obter dados do EIA-860M")
            return {'erro': 'Arquivo não encontrado'}
        
        # 2. Ler dados
        df_planned_raw = self._read_sheet(file_path, 'Planned')
        df_operating_raw = self._read_sheet(file_path, 'Operating')
        
        # 3. Mapear colunas (incluindo retirement_year para operating)
        df_planned = self._map_columns(df_planned_raw, include_retirement=False)
        df_operating = self._map_columns(df_operating_raw, include_retirement=True)
        
        self.logger.info(f"Geradores planejados: {len(df_planned)}")
        self.logger.info(f"Geradores em operação: {len(df_operating)}")
        
        # 4. Analisar planejados (adições)
        analise_planned = self._analyze_planned(df_planned)
        
        # 5. Analisar retiradas
        analise_retirements = self._analyze_retirements(df_operating)
        
        # 6. Calcular capacidade atual
        current_capacity = self._calculate_current_capacity(df_operating)
        
        # 7. Criar projeção (com adições e retiradas)
        projection = self._create_projection(
            current_capacity, 
            analise_planned.get('pivot'),
            analise_retirements.get('pivot')
        )
        
        # 8. Salvar dados
        if not projection.empty:
            self.salvar_dados(projection.reset_index(), 'projecao_capacidade', ['parquet', 'xlsx'])
        
        if analise_planned.get('pivot') is not None:
            self.salvar_dados(
                analise_planned['pivot'].reset_index(), 
                'adicoes_planejadas', 
                ['xlsx']
            )
        
        if analise_retirements.get('pivot') is not None:
            self.salvar_dados(
                analise_retirements['pivot'].reset_index(),
                'retiradas_planejadas',
                ['xlsx']
            )
        
        # 9. Criar visualizações
        self._create_visualizations(projection, analise_planned, analise_retirements)
        
        # 10. Preparar resultados
        resultados['capacidade_atual_total_gw'] = sum(current_capacity.values())
        resultados['adicoes'] = {
            'total_gw': analise_planned['total_gw'],
            'num_projetos': analise_planned['num_projetos'],
            'por_tecnologia': analise_planned['por_tecnologia'],
            'por_ano': analise_planned['por_ano']
        }
        resultados['retiradas'] = {
            'total_gw': analise_retirements['total_gw'],
            'num_usinas': analise_retirements['num_usinas'],
            'por_tecnologia': analise_retirements['por_tecnologia'],
            'por_ano': analise_retirements['por_ano']
        }
        
        if not projection.empty:
            resultados['projecao'] = {
                str(int(year)): round(projection.loc[year].sum(), 1)
                for year in projection.index
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("="*60)
        self.logger.info("RESUMO DA PROJEÇÃO")
        self.logger.info("="*60)
        
        self.logger.info(f"\n  CAPACIDADE ATUAL: {resultados['capacidade_atual_total_gw']:.1f} GW")
        
        self.logger.info(f"\n  ADIÇÕES PLANEJADAS: {analise_planned['total_gw']:.1f} GW ({analise_planned['num_projetos']} projetos)")
        self.logger.info("    Por tecnologia:")
        for tech, cap in sorted(analise_planned['por_tecnologia'].items(), 
                               key=lambda x: x[1], reverse=True)[:5]:
            self.logger.info(f"      {tech}: {cap:.1f} GW")
        
        self.logger.info(f"\n  RETIRADAS PLANEJADAS: {analise_retirements['total_gw']:.1f} GW ({analise_retirements['num_usinas']} usinas)")
        if analise_retirements['por_tecnologia']:
            self.logger.info("    Por tecnologia:")
            for tech, cap in sorted(analise_retirements['por_tecnologia'].items(), 
                                   key=lambda x: x[1], reverse=True)[:5]:
                self.logger.info(f"      {tech}: {cap:.1f} GW")
        
        self.logger.info(f"\n  VARIAÇÃO LÍQUIDA: {analise_planned['total_gw'] - analise_retirements['total_gw']:+.1f} GW")
        
        if not projection.empty:
            self.logger.info("\n  PROJEÇÃO DE CAPACIDADE TOTAL:")
            for year in [2024, 2026, 2028, 2030, 2031]:
                if year in projection.index:
                    self.logger.info(f"    {year}: {projection.loc[year].sum():.1f} GW")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CapacidadeProjetadaAnalise()
    analise.run()


"""
ANÁLISE: Capacidade Projetada (Bottom-Up)
==========================================

Projeta a capacidade instalada futura baseado em projetos reais:
- Geradores planejados (EIA-860M sheet Planned)
- Geradores em operação (EIA-860M sheet Operating)
- Retiradas planejadas

Fonte: EIA-860M (Monthly Update to the Annual Electric Generator Report)

Uso:
    python -m analises.cap_projetada.analise
"""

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


class CapacidadeProjetadaAnalise(BaseAnalise):
    """
    Análise de capacidade projetada usando abordagem bottom-up.
    
    Combina dados reais de projetos planejados e capacidade existente
    para projetar a evolução da capacidade instalada.
    """
    
    NOME = "cap_projetada"
    VERSAO = "1.0.0"
    DESCRICAO = "Projeção de capacidade baseada em projetos reais (EIA-860M)"
    
    def __init__(self):
        super().__init__()
        
        # Diretório de dados brutos
        self.raw_data_dir = ROOT_DIR / 'data' / 'raw' / 'cap_projetada'
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurações
        self.grupos_tecnologia = self.config.get('parametros', {}).get('grupos_tecnologia', {})
        self.cores = self.config.get('outputs', {}).get('cores', {})
    
    def _download_eia860m(self) -> Optional[Path]:
        """
        Baixa arquivo EIA-860M mais recente.
        
        Returns:
            Path do arquivo baixado ou None se falhar
        """
        fonte = next((f for f in self.config.get('fontes', []) if f['nome'] == 'EIA-860M'), {})
        arquivo = fonte.get('arquivo', 'november_generator2025.xlsx')
        url = f"https://www.eia.gov/electricity/data/eia860m/xls/{arquivo}"
        
        output_path = self.raw_data_dir / arquivo
        
        if output_path.exists():
            self.logger.info(f"Arquivo já existe: {output_path}")
            return output_path
        
        self.logger.info(f"Baixando EIA-860M de {url}...")
        
        try:
            timeout = self.config.get('parametros', {}).get('timeout', 120)
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(resp.content)
            
            self.logger.info(f"  Salvo: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Erro ao baixar: {e}")
            return None
    
    def _read_sheet(self, file_path: Path, sheet_name: str) -> pd.DataFrame:
        """
        Lê uma sheet do arquivo EIA-860M.
        
        Args:
            file_path: Caminho do arquivo
            sheet_name: Nome da sheet
            
        Returns:
            DataFrame com dados
        """
        self.logger.info(f"Lendo sheet '{sheet_name}'...")
        
        df = pd.read_excel(file_path, sheet_name=sheet_name, header=2)
        df = df.dropna(how='all', axis=1)
        df = df.dropna(how='all', axis=0)
        
        self.logger.debug(f"  Registros: {len(df)}")
        
        return df
    
    def _map_columns(self, df: pd.DataFrame, include_retirement: bool = False) -> pd.DataFrame:
        """
        Mapeia colunas do DataFrame para nomes padronizados.
        
        Args:
            df: DataFrame original
            include_retirement: Se True, inclui coluna de retirada planejada
            
        Returns:
            DataFrame com colunas mapeadas
        """
        col_map = {}
        
        for col in df.columns:
            col_lower = str(col).lower()
            
            # Capacidade: especificamente "Nameplate Capacity (MW)", não "Energy Capacity"
            if col == 'Nameplate Capacity (MW)':
                col_map['capacity_mw'] = col
            elif 'technology' in col_lower and 'technology' not in col_map:
                col_map['technology'] = col
            # Ano de operação: específicamente Year, não Month
            elif col in ['Operating Year', 'Planned Operation Year'] and 'operating_year' not in col_map:
                col_map['operating_year'] = col
            elif 'state' in col_lower and 'name' not in col_lower and 'state' not in col_map:
                col_map['state'] = col
            elif col_lower == 'status':
                col_map['status'] = col
            elif 'plant name' in col_lower and 'plant_name' not in col_map:
                col_map['plant_name'] = col
            elif include_retirement and col == 'Planned Retirement Year':
                col_map['retirement_year'] = col
        
        self.logger.debug(f"Mapeamento de colunas: {col_map}")
        
        # Criar DataFrame limpo
        df_clean = pd.DataFrame()
        for new_col, old_col in col_map.items():
            if old_col in df.columns:
                df_clean[new_col] = df[old_col]
        
        # Converter tipos
        if 'capacity_mw' in df_clean.columns:
            df_clean['capacity_mw'] = pd.to_numeric(df_clean['capacity_mw'], errors='coerce')
        
        if 'operating_year' in df_clean.columns:
            df_clean['operating_year'] = pd.to_numeric(df_clean['operating_year'], errors='coerce')
        
        if 'retirement_year' in df_clean.columns:
            df_clean['retirement_year'] = pd.to_numeric(df_clean['retirement_year'], errors='coerce')
        
        return df_clean
    
    def _group_technology(self, tech: str) -> str:
        """
        Mapeia tecnologia detalhada para grupo agregado.
        
        Args:
            tech: Nome da tecnologia
            
        Returns:
            Nome do grupo
        """
        for group_name, techs in self.grupos_tecnologia.items():
            if any(t.lower() in str(tech).lower() for t in techs):
                return group_name
        return 'Other'
    
    def _analyze_planned(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analisa capacidade planejada.
        
        Args:
            df: DataFrame de geradores planejados
            
        Returns:
            Dicionário com análises
        """
        self.logger.info("Analisando capacidade planejada...")
        
        filtros = self.config.get('filtros', {})
        ano_inicio = filtros.get('periodo', {}).get('horizonte_inicio', 2024)
        ano_fim = filtros.get('periodo', {}).get('horizonte_fim', 2035)
        
        resultados = {
            'total_gw': df['capacity_mw'].sum() / 1000,
            'num_projetos': len(df),
            'por_tecnologia': {},
            'por_ano': {},
            'pivot': None
        }
        
        # Por tecnologia
        if 'technology' in df.columns:
            cap_by_tech = df.groupby('technology')['capacity_mw'].sum().sort_values(ascending=False)
            resultados['por_tecnologia'] = (cap_by_tech / 1000).to_dict()
        
        # Por ano
        if 'operating_year' in df.columns:
            df_filtered = df[
                (df['operating_year'] >= ano_inicio) & 
                (df['operating_year'] <= ano_fim)
            ]
            
            cap_by_year = df_filtered.groupby('operating_year')['capacity_mw'].sum() / 1000
            resultados['por_ano'] = cap_by_year.to_dict()
            
            # Pivot por tecnologia e ano
            if 'technology' in df_filtered.columns:
                pivot = df_filtered.pivot_table(
                    index='operating_year',
                    columns='technology',
                    values='capacity_mw',
                    aggfunc='sum'
                ).fillna(0) / 1000
                
                # Agrupar tecnologias
                pivot_grouped = pd.DataFrame(index=pivot.index)
                
                for group_name in self.grupos_tecnologia.keys():
                    techs = self.grupos_tecnologia[group_name]
                    cols = [c for c in pivot.columns if any(t.lower() in c.lower() for t in techs)]
                    if cols:
                        pivot_grouped[group_name] = pivot[cols].sum(axis=1)
                
                # Other
                used_cols = []
                for techs in self.grupos_tecnologia.values():
                    for t in techs:
                        used_cols.extend([c for c in pivot.columns if t.lower() in c.lower()])
                other_cols = [c for c in pivot.columns if c not in used_cols]
                if other_cols:
                    pivot_grouped['Other'] = pivot[other_cols].sum(axis=1)
                
                resultados['pivot'] = pivot_grouped
        
        return resultados
    
    def _calculate_current_capacity(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Calcula capacidade atual por grupo de tecnologia.
        
        Args:
            df: DataFrame de geradores em operação
            
        Returns:
            Dicionário grupo -> capacidade em GW
        """
        self.logger.info("Calculando capacidade atual...")
        
        current = {}
        
        self.logger.debug(f"  Colunas disponíveis: {df.columns.tolist()}")
        self.logger.debug(f"  Total registros: {len(df)}")
        
        if 'technology' in df.columns and 'capacity_mw' in df.columns:
            total_cap = df['capacity_mw'].sum() / 1000
            self.logger.info(f"  Capacidade total no DataFrame: {total_cap:.1f} GW")
            
            for tech, cap in df.groupby('technology')['capacity_mw'].sum().items():
                group = self._group_technology(tech)
                current[group] = current.get(group, 0) + cap / 1000
            
            self.logger.info(f"  Capacidade por grupo:")
            for g, c in sorted(current.items(), key=lambda x: x[1], reverse=True):
                self.logger.info(f"    {g}: {c:.1f} GW")
        else:
            self.logger.error(f"  Colunas 'technology' ou 'capacity_mw' não encontradas!")
        
        return current
    
    def _analyze_retirements(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analisa retiradas planejadas de geradores.
        
        Args:
            df: DataFrame de geradores em operação (com coluna retirement_year)
            
        Returns:
            Dicionário com análises de retiradas
        """
        self.logger.info("Analisando retiradas planejadas...")
        
        filtros = self.config.get('filtros', {})
        ano_inicio = filtros.get('periodo', {}).get('horizonte_inicio', 2024)
        ano_fim = filtros.get('periodo', {}).get('horizonte_fim', 2035)
        
        resultados = {
            'total_gw': 0,
            'num_usinas': 0,
            'por_tecnologia': {},
            'por_ano': {},
            'pivot': None
        }
        
        if 'retirement_year' not in df.columns:
            self.logger.warning("Coluna retirement_year não encontrada")
            return resultados
        
        # Filtrar geradores com retirada planejada
        df_ret = df[df['retirement_year'].notna()].copy()
        df_ret = df_ret[
            (df_ret['retirement_year'] >= ano_inicio) & 
            (df_ret['retirement_year'] <= ano_fim)
        ]
        
        if df_ret.empty:
            self.logger.info("Nenhuma retirada planejada no período")
            return resultados
        
        resultados['total_gw'] = df_ret['capacity_mw'].sum() / 1000
        resultados['num_usinas'] = len(df_ret)
        
        self.logger.info(f"  Retiradas planejadas: {resultados['num_usinas']} usinas, {resultados['total_gw']:.1f} GW")
        
        # Por tecnologia
        if 'technology' in df_ret.columns:
            cap_by_tech = df_ret.groupby('technology')['capacity_mw'].sum().sort_values(ascending=False)
            resultados['por_tecnologia'] = (cap_by_tech / 1000).to_dict()
        
        # Por ano
        cap_by_year = df_ret.groupby('retirement_year')['capacity_mw'].sum() / 1000
        resultados['por_ano'] = cap_by_year.to_dict()
        
        # Pivot por tecnologia e ano
        if 'technology' in df_ret.columns:
            pivot = df_ret.pivot_table(
                index='retirement_year',
                columns='technology',
                values='capacity_mw',
                aggfunc='sum'
            ).fillna(0) / 1000
            
            # Agrupar tecnologias
            pivot_grouped = pd.DataFrame(index=pivot.index)
            
            for group_name in self.grupos_tecnologia.keys():
                techs = self.grupos_tecnologia[group_name]
                cols = [c for c in pivot.columns if any(t.lower() in c.lower() for t in techs)]
                if cols:
                    pivot_grouped[group_name] = pivot[cols].sum(axis=1)
            
            # Other
            used_cols = []
            for techs in self.grupos_tecnologia.values():
                for t in techs:
                    used_cols.extend([c for c in pivot.columns if t.lower() in c.lower()])
            other_cols = [c for c in pivot.columns if c not in used_cols]
            if other_cols:
                pivot_grouped['Other'] = pivot[other_cols].sum(axis=1)
            
            resultados['pivot'] = pivot_grouped
        
        return resultados
    
    def _create_projection(self, current: Dict[str, float], 
                          pivot_planned: pd.DataFrame,
                          pivot_retirements: pd.DataFrame = None) -> pd.DataFrame:
        """
        Cria projeção acumulada de capacidade.
        
        Fórmula: Capacidade(ano) = Capacidade(ano-1) + Adições(ano) - Retiradas(ano)
        
        Args:
            current: Capacidade atual por grupo
            pivot_planned: Adições planejadas por ano e grupo
            pivot_retirements: Retiradas planejadas por ano e grupo
            
        Returns:
            DataFrame com projeção
        """
        self.logger.info("Criando projeção de capacidade (com retiradas)...")
        
        if pivot_planned is None or pivot_planned.empty:
            return pd.DataFrame()
        
        anos = range(2024, int(pivot_planned.index.max()) + 1)
        projection = pd.DataFrame(index=anos)
        
        # Todas as tecnologias (capacidade atual + adições + retiradas)
        all_techs = set(current.keys())
        all_techs.update(pivot_planned.columns)
        if pivot_retirements is not None and not pivot_retirements.empty:
            all_techs.update(pivot_retirements.columns)
        
        self.logger.info(f"  Tecnologias na projeção: {sorted(all_techs)}")
        self.logger.info(f"  Capacidade atual total: {sum(current.values()):.1f} GW")
        
        for tech in all_techs:
            base_cap = current.get(tech, 0)
            cumulative = [base_cap]
            
            for year in list(anos)[1:]:
                # Adições
                added = 0
                if pivot_planned is not None and tech in pivot_planned.columns and year in pivot_planned.index:
                    added = pivot_planned.loc[year, tech]
                
                # Retiradas
                retired = 0
                if pivot_retirements is not None and tech in pivot_retirements.columns and year in pivot_retirements.index:
                    retired = pivot_retirements.loc[year, tech]
                
                # Projeção = anterior + adições - retiradas
                new_cap = cumulative[-1] + added - retired
                cumulative.append(max(0, new_cap))  # Não pode ser negativo
            
            projection[tech] = cumulative
        
        return projection
    
    def _create_visualizations(self, projection: pd.DataFrame, 
                               analise_planned: Dict,
                               analise_retirements: Dict = None) -> List[Path]:
        """
        Cria visualizações da projeção.
        
        Args:
            projection: DataFrame com projeção
            analise_planned: Resultados da análise de adições
            analise_retirements: Resultados da análise de retiradas
            
        Returns:
            Lista de paths salvos
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if projection.empty:
            return saved_paths
        
        # Gráfico 1: Área empilhada - Projeção
        fig, ax = plt.subplots(figsize=(14, 8))
        
        plot_colors = [self.cores.get(c, '#888') for c in projection.columns]
        projection.plot.area(ax=ax, color=plot_colors, alpha=0.8, linewidth=0.5)
        
        ax.set_xlabel('Ano', fontsize=12)
        ax.set_ylabel('Capacidade Instalada (GW)', fontsize=12)
        ax.set_title('Projeção de Capacidade - Baseado em Projetos Planejados (EIA-860M)',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        path = self.salvar_grafico(fig, 'projecao_capacidade')
        saved_paths.append(path)
        plt.close()
        
        # Gráfico 2: Adições por ano
        if analise_planned.get('pivot') is not None:
            pivot = analise_planned['pivot']
            
            fig, ax = plt.subplots(figsize=(14, 8))
            pivot.plot.bar(ax=ax, color=plot_colors, alpha=0.8, width=0.8)
            
            ax.set_xlabel('Ano', fontsize=12)
            ax.set_ylabel('Capacidade Adicionada (GW)', fontsize=12)
            ax.set_title('Adições Planejadas por Ano e Tecnologia',
                        fontsize=14, fontweight='bold')
            ax.legend(loc='upper right')
            ax.grid(True, alpha=0.3, axis='y')
            
            # Rotacionar labels do eixo X
            plt.xticks(rotation=0)
            
            plt.tight_layout()
            path = self.salvar_grafico(fig, 'adicoes_por_ano')
            saved_paths.append(path)
            plt.close()
        
        # Gráfico 3: Retiradas por ano
        if analise_retirements and analise_retirements.get('pivot') is not None:
            pivot_ret = analise_retirements['pivot']
            
            if not pivot_ret.empty:
                fig, ax = plt.subplots(figsize=(14, 8))
                
                # Cores para retiradas (tons mais escuros/avermelhados)
                ret_colors = [self.cores.get(c, '#888') for c in pivot_ret.columns]
                pivot_ret.plot.bar(ax=ax, color=ret_colors, alpha=0.8, width=0.8)
                
                ax.set_xlabel('Ano', fontsize=12)
                ax.set_ylabel('Capacidade Retirada (GW)', fontsize=12)
                ax.set_title('Retiradas Planejadas por Ano e Tecnologia',
                            fontsize=14, fontweight='bold')
                ax.legend(loc='upper right')
                ax.grid(True, alpha=0.3, axis='y')
                
                # Rotacionar labels do eixo X
                plt.xticks(rotation=0)
                
                # Adicionar total por ano no topo das barras
                for i, (idx, row) in enumerate(pivot_ret.iterrows()):
                    total = row.sum()
                    if total > 0:
                        ax.annotate(f'{total:.1f}', 
                                   xy=(i, total), 
                                   ha='center', va='bottom',
                                   fontsize=9, fontweight='bold')
                
                plt.tight_layout()
                path = self.salvar_grafico(fig, 'retiradas_por_ano')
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
        
        # 1. Baixar dados
        file_path = self._download_eia860m()
        
        if not file_path or not file_path.exists():
            self.logger.error("Não foi possível obter dados do EIA-860M")
            return {'erro': 'Arquivo não encontrado'}
        
        # 2. Ler dados
        df_planned_raw = self._read_sheet(file_path, 'Planned')
        df_operating_raw = self._read_sheet(file_path, 'Operating')
        
        # 3. Mapear colunas (incluindo retirement_year para operating)
        df_planned = self._map_columns(df_planned_raw, include_retirement=False)
        df_operating = self._map_columns(df_operating_raw, include_retirement=True)
        
        self.logger.info(f"Geradores planejados: {len(df_planned)}")
        self.logger.info(f"Geradores em operação: {len(df_operating)}")
        
        # 4. Analisar planejados (adições)
        analise_planned = self._analyze_planned(df_planned)
        
        # 5. Analisar retiradas
        analise_retirements = self._analyze_retirements(df_operating)
        
        # 6. Calcular capacidade atual
        current_capacity = self._calculate_current_capacity(df_operating)
        
        # 7. Criar projeção (com adições e retiradas)
        projection = self._create_projection(
            current_capacity, 
            analise_planned.get('pivot'),
            analise_retirements.get('pivot')
        )
        
        # 8. Salvar dados
        if not projection.empty:
            self.salvar_dados(projection.reset_index(), 'projecao_capacidade', ['parquet', 'xlsx'])
        
        if analise_planned.get('pivot') is not None:
            self.salvar_dados(
                analise_planned['pivot'].reset_index(), 
                'adicoes_planejadas', 
                ['xlsx']
            )
        
        if analise_retirements.get('pivot') is not None:
            self.salvar_dados(
                analise_retirements['pivot'].reset_index(),
                'retiradas_planejadas',
                ['xlsx']
            )
        
        # 9. Criar visualizações
        self._create_visualizations(projection, analise_planned, analise_retirements)
        
        # 10. Preparar resultados
        resultados['capacidade_atual_total_gw'] = sum(current_capacity.values())
        resultados['adicoes'] = {
            'total_gw': analise_planned['total_gw'],
            'num_projetos': analise_planned['num_projetos'],
            'por_tecnologia': analise_planned['por_tecnologia'],
            'por_ano': analise_planned['por_ano']
        }
        resultados['retiradas'] = {
            'total_gw': analise_retirements['total_gw'],
            'num_usinas': analise_retirements['num_usinas'],
            'por_tecnologia': analise_retirements['por_tecnologia'],
            'por_ano': analise_retirements['por_ano']
        }
        
        if not projection.empty:
            resultados['projecao'] = {
                str(int(year)): round(projection.loc[year].sum(), 1)
                for year in projection.index
            }
        
        # Log resumo
        self.logger.info("")
        self.logger.info("="*60)
        self.logger.info("RESUMO DA PROJEÇÃO")
        self.logger.info("="*60)
        
        self.logger.info(f"\n  CAPACIDADE ATUAL: {resultados['capacidade_atual_total_gw']:.1f} GW")
        
        self.logger.info(f"\n  ADIÇÕES PLANEJADAS: {analise_planned['total_gw']:.1f} GW ({analise_planned['num_projetos']} projetos)")
        self.logger.info("    Por tecnologia:")
        for tech, cap in sorted(analise_planned['por_tecnologia'].items(), 
                               key=lambda x: x[1], reverse=True)[:5]:
            self.logger.info(f"      {tech}: {cap:.1f} GW")
        
        self.logger.info(f"\n  RETIRADAS PLANEJADAS: {analise_retirements['total_gw']:.1f} GW ({analise_retirements['num_usinas']} usinas)")
        if analise_retirements['por_tecnologia']:
            self.logger.info("    Por tecnologia:")
            for tech, cap in sorted(analise_retirements['por_tecnologia'].items(), 
                                   key=lambda x: x[1], reverse=True)[:5]:
                self.logger.info(f"      {tech}: {cap:.1f} GW")
        
        self.logger.info(f"\n  VARIAÇÃO LÍQUIDA: {analise_planned['total_gw'] - analise_retirements['total_gw']:+.1f} GW")
        
        if not projection.empty:
            self.logger.info("\n  PROJEÇÃO DE CAPACIDADE TOTAL:")
            for year in [2024, 2026, 2028, 2030, 2031]:
                if year in projection.index:
                    self.logger.info(f"    {year}: {projection.loc[year].sum():.1f} GW")
        
        return resultados


# Ponto de entrada para execução direta
if __name__ == "__main__":
    analise = CapacidadeProjetadaAnalise()
    analise.run()

