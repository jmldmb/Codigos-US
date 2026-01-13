# -*- coding: utf-8 -*-
"""
Data Handler Module
===================

Utilitários para manipulação, transformação e validação de dados.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .logger import get_logger


class DataHandler:
    """Classe para manipulação e processamento de dados."""
    
    def __init__(self):
        self.logger = get_logger("data_handler")
    
    # ================================================================
    # TRANSFORMAÇÕES DE DADOS
    # ================================================================
    
    def resample_data(
        self,
        df: pd.DataFrame,
        datetime_col: str,
        freq: str,
        agg_func: Union[str, Dict] = "mean"
    ) -> pd.DataFrame:
        """
        Reamostra dados para uma frequência diferente.
        
        Args:
            df: DataFrame de entrada
            datetime_col: Nome da coluna de datetime
            freq: Frequência alvo ('H' para hora, 'D' para dia, etc.)
            agg_func: Função de agregação ('mean', 'sum', 'last', etc.)
                     ou dict {coluna: função}
            
        Returns:
            DataFrame reamostrado
        """
        df = df.copy()
        df[datetime_col] = pd.to_datetime(df[datetime_col])
        df = df.set_index(datetime_col)
        
        if isinstance(agg_func, str):
            resampled = df.resample(freq).agg(agg_func)
        else:
            resampled = df.resample(freq).agg(agg_func)
        
        return resampled.reset_index()
    
    def normalize_timezone(
        self,
        df: pd.DataFrame,
        datetime_col: str,
        source_tz: str,
        target_tz: str = "UTC"
    ) -> pd.DataFrame:
        """
        Normaliza timezone de uma coluna datetime.
        
        Args:
            df: DataFrame de entrada
            datetime_col: Nome da coluna de datetime
            source_tz: Timezone de origem
            target_tz: Timezone de destino (default: UTC)
            
        Returns:
            DataFrame com timezone normalizado
        """
        df = df.copy()
        df[datetime_col] = pd.to_datetime(df[datetime_col])
        
        # Localizar se não tiver timezone
        if df[datetime_col].dt.tz is None:
            df[datetime_col] = df[datetime_col].dt.tz_localize(source_tz)
        
        # Converter para target
        df[datetime_col] = df[datetime_col].dt.tz_convert(target_tz)
        
        return df
    
    def pivot_by_region(
        self,
        df: pd.DataFrame,
        datetime_col: str,
        region_col: str,
        value_col: str
    ) -> pd.DataFrame:
        """
        Pivota dados para ter regiões como colunas.
        
        Args:
            df: DataFrame de entrada
            datetime_col: Nome da coluna de datetime
            region_col: Nome da coluna de região
            value_col: Nome da coluna de valores
            
        Returns:
            DataFrame pivotado
        """
        return df.pivot_table(
            index=datetime_col,
            columns=region_col,
            values=value_col,
            aggfunc='mean'
        ).reset_index()
    
    def calculate_statistics(
        self,
        df: pd.DataFrame,
        value_cols: List[str],
        group_by: List[str] = None
    ) -> pd.DataFrame:
        """
        Calcula estatísticas descritivas.
        
        Args:
            df: DataFrame de entrada
            value_cols: Colunas numéricas para calcular stats
            group_by: Colunas para agrupar (opcional)
            
        Returns:
            DataFrame com estatísticas
        """
        stats_funcs = ['count', 'mean', 'std', 'min', 'max', 
                       lambda x: x.quantile(0.25),
                       lambda x: x.quantile(0.50),
                       lambda x: x.quantile(0.75)]
        
        if group_by:
            stats = df.groupby(group_by)[value_cols].agg(stats_funcs)
        else:
            stats = df[value_cols].agg(stats_funcs)
        
        return stats
    
    # ================================================================
    # VALIDAÇÃO DE DADOS
    # ================================================================
    
    def check_data_quality(
        self,
        df: pd.DataFrame,
        datetime_col: str = None,
        expected_freq: str = None
    ) -> Dict[str, Any]:
        """
        Verifica qualidade dos dados.
        
        Args:
            df: DataFrame a verificar
            datetime_col: Coluna de datetime (opcional)
            expected_freq: Frequência esperada (opcional)
            
        Returns:
            Dicionário com métricas de qualidade
        """
        report = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "memory_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
            "missing_values": {},
            "duplicates": 0,
            "datetime_gaps": []
        }
        
        # Missing values por coluna
        for col in df.columns:
            missing = df[col].isna().sum()
            if missing > 0:
                report["missing_values"][col] = {
                    "count": int(missing),
                    "percentage": round(missing / len(df) * 100, 2)
                }
        
        # Duplicatas
        report["duplicates"] = int(df.duplicated().sum())
        
        # Gaps em datetime
        if datetime_col and datetime_col in df.columns:
            df_sorted = df.sort_values(datetime_col)
            dt_series = pd.to_datetime(df_sorted[datetime_col])
            
            if expected_freq:
                expected_delta = pd.Timedelta(expected_freq)
                diffs = dt_series.diff()
                gaps = diffs[diffs > expected_delta * 1.5]
                
                report["datetime_gaps"] = [
                    {
                        "index": int(idx),
                        "gap_hours": round(gap.total_seconds() / 3600, 2)
                    }
                    for idx, gap in gaps.items()
                ]
        
        return report
    
    def fill_missing_values(
        self,
        df: pd.DataFrame,
        method: str = "ffill",
        columns: List[str] = None,
        limit: int = None
    ) -> pd.DataFrame:
        """
        Preenche valores faltantes.
        
        Args:
            df: DataFrame de entrada
            method: Método ('ffill', 'bfill', 'interpolate', 'mean')
            columns: Colunas a processar (None = todas numéricas)
            limit: Limite de preenchimentos consecutivos
            
        Returns:
            DataFrame com valores preenchidos
        """
        df = df.copy()
        
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()
        
        for col in columns:
            if col not in df.columns:
                continue
                
            if method == "ffill":
                df[col] = df[col].ffill(limit=limit)
            elif method == "bfill":
                df[col] = df[col].bfill(limit=limit)
            elif method == "interpolate":
                df[col] = df[col].interpolate(method='linear', limit=limit)
            elif method == "mean":
                df[col] = df[col].fillna(df[col].mean())
        
        return df
    
    # ================================================================
    # MERGE E COMBINAÇÃO
    # ================================================================
    
    def merge_multi_source(
        self,
        dataframes: List[pd.DataFrame],
        on: Union[str, List[str]],
        how: str = "outer",
        suffixes: List[str] = None
    ) -> pd.DataFrame:
        """
        Combina múltiplos DataFrames de diferentes fontes.
        
        Args:
            dataframes: Lista de DataFrames
            on: Coluna(s) para join
            how: Tipo de join ('outer', 'inner', 'left', 'right')
            suffixes: Sufixos para colunas duplicadas
            
        Returns:
            DataFrame combinado
        """
        if len(dataframes) == 0:
            return pd.DataFrame()
        
        if len(dataframes) == 1:
            return dataframes[0]
        
        result = dataframes[0]
        
        for i, df in enumerate(dataframes[1:], start=1):
            suffix = suffixes[i] if suffixes and len(suffixes) > i else f"_{i}"
            result = result.merge(
                df,
                on=on,
                how=how,
                suffixes=("", suffix)
            )
        
        return result
    
    def stack_data(
        self,
        dataframes: List[pd.DataFrame],
        add_source_col: bool = True,
        source_names: List[str] = None
    ) -> pd.DataFrame:
        """
        Empilha múltiplos DataFrames verticalmente.
        
        Args:
            dataframes: Lista de DataFrames
            add_source_col: Se True, adiciona coluna indicando origem
            source_names: Nomes das fontes
            
        Returns:
            DataFrame empilhado
        """
        if add_source_col and source_names:
            for i, df in enumerate(dataframes):
                df = df.copy()
                df['_source'] = source_names[i] if i < len(source_names) else f"source_{i}"
                dataframes[i] = df
        
        return pd.concat(dataframes, ignore_index=True)
    
    # ================================================================
    # I/O DE DADOS
    # ================================================================
    
    def load_all_from_folder(
        self,
        folder_path: Union[str, Path],
        pattern: str = "*.parquet"
    ) -> pd.DataFrame:
        """
        Carrega e concatena todos os arquivos de uma pasta.
        
        Args:
            folder_path: Caminho da pasta
            pattern: Padrão de arquivos (glob)
            
        Returns:
            DataFrame concatenado
        """
        folder = Path(folder_path)
        files = list(folder.glob(pattern))
        
        if not files:
            self.logger.warning(f"Nenhum arquivo encontrado em {folder} com padrão {pattern}")
            return pd.DataFrame()
        
        dataframes = []
        for file in files:
            try:
                if file.suffix == ".parquet":
                    df = pd.read_parquet(file)
                elif file.suffix == ".csv":
                    df = pd.read_csv(file)
                elif file.suffix == ".xlsx":
                    df = pd.read_excel(file)
                else:
                    continue
                
                df['_source_file'] = file.name
                dataframes.append(df)
                
            except Exception as e:
                self.logger.error(f"Erro ao carregar {file}: {e}")
        
        if dataframes:
            return pd.concat(dataframes, ignore_index=True)
        
        return pd.DataFrame()

"""
Data Handler Module
===================

Utilitários para manipulação, transformação e validação de dados.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .logger import get_logger


class DataHandler:
    """Classe para manipulação e processamento de dados."""
    
    def __init__(self):
        self.logger = get_logger("data_handler")
    
    # ================================================================
    # TRANSFORMAÇÕES DE DADOS
    # ================================================================
    
    def resample_data(
        self,
        df: pd.DataFrame,
        datetime_col: str,
        freq: str,
        agg_func: Union[str, Dict] = "mean"
    ) -> pd.DataFrame:
        """
        Reamostra dados para uma frequência diferente.
        
        Args:
            df: DataFrame de entrada
            datetime_col: Nome da coluna de datetime
            freq: Frequência alvo ('H' para hora, 'D' para dia, etc.)
            agg_func: Função de agregação ('mean', 'sum', 'last', etc.)
                     ou dict {coluna: função}
            
        Returns:
            DataFrame reamostrado
        """
        df = df.copy()
        df[datetime_col] = pd.to_datetime(df[datetime_col])
        df = df.set_index(datetime_col)
        
        if isinstance(agg_func, str):
            resampled = df.resample(freq).agg(agg_func)
        else:
            resampled = df.resample(freq).agg(agg_func)
        
        return resampled.reset_index()
    
    def normalize_timezone(
        self,
        df: pd.DataFrame,
        datetime_col: str,
        source_tz: str,
        target_tz: str = "UTC"
    ) -> pd.DataFrame:
        """
        Normaliza timezone de uma coluna datetime.
        
        Args:
            df: DataFrame de entrada
            datetime_col: Nome da coluna de datetime
            source_tz: Timezone de origem
            target_tz: Timezone de destino (default: UTC)
            
        Returns:
            DataFrame com timezone normalizado
        """
        df = df.copy()
        df[datetime_col] = pd.to_datetime(df[datetime_col])
        
        # Localizar se não tiver timezone
        if df[datetime_col].dt.tz is None:
            df[datetime_col] = df[datetime_col].dt.tz_localize(source_tz)
        
        # Converter para target
        df[datetime_col] = df[datetime_col].dt.tz_convert(target_tz)
        
        return df
    
    def pivot_by_region(
        self,
        df: pd.DataFrame,
        datetime_col: str,
        region_col: str,
        value_col: str
    ) -> pd.DataFrame:
        """
        Pivota dados para ter regiões como colunas.
        
        Args:
            df: DataFrame de entrada
            datetime_col: Nome da coluna de datetime
            region_col: Nome da coluna de região
            value_col: Nome da coluna de valores
            
        Returns:
            DataFrame pivotado
        """
        return df.pivot_table(
            index=datetime_col,
            columns=region_col,
            values=value_col,
            aggfunc='mean'
        ).reset_index()
    
    def calculate_statistics(
        self,
        df: pd.DataFrame,
        value_cols: List[str],
        group_by: List[str] = None
    ) -> pd.DataFrame:
        """
        Calcula estatísticas descritivas.
        
        Args:
            df: DataFrame de entrada
            value_cols: Colunas numéricas para calcular stats
            group_by: Colunas para agrupar (opcional)
            
        Returns:
            DataFrame com estatísticas
        """
        stats_funcs = ['count', 'mean', 'std', 'min', 'max', 
                       lambda x: x.quantile(0.25),
                       lambda x: x.quantile(0.50),
                       lambda x: x.quantile(0.75)]
        
        if group_by:
            stats = df.groupby(group_by)[value_cols].agg(stats_funcs)
        else:
            stats = df[value_cols].agg(stats_funcs)
        
        return stats
    
    # ================================================================
    # VALIDAÇÃO DE DADOS
    # ================================================================
    
    def check_data_quality(
        self,
        df: pd.DataFrame,
        datetime_col: str = None,
        expected_freq: str = None
    ) -> Dict[str, Any]:
        """
        Verifica qualidade dos dados.
        
        Args:
            df: DataFrame a verificar
            datetime_col: Coluna de datetime (opcional)
            expected_freq: Frequência esperada (opcional)
            
        Returns:
            Dicionário com métricas de qualidade
        """
        report = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "memory_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
            "missing_values": {},
            "duplicates": 0,
            "datetime_gaps": []
        }
        
        # Missing values por coluna
        for col in df.columns:
            missing = df[col].isna().sum()
            if missing > 0:
                report["missing_values"][col] = {
                    "count": int(missing),
                    "percentage": round(missing / len(df) * 100, 2)
                }
        
        # Duplicatas
        report["duplicates"] = int(df.duplicated().sum())
        
        # Gaps em datetime
        if datetime_col and datetime_col in df.columns:
            df_sorted = df.sort_values(datetime_col)
            dt_series = pd.to_datetime(df_sorted[datetime_col])
            
            if expected_freq:
                expected_delta = pd.Timedelta(expected_freq)
                diffs = dt_series.diff()
                gaps = diffs[diffs > expected_delta * 1.5]
                
                report["datetime_gaps"] = [
                    {
                        "index": int(idx),
                        "gap_hours": round(gap.total_seconds() / 3600, 2)
                    }
                    for idx, gap in gaps.items()
                ]
        
        return report
    
    def fill_missing_values(
        self,
        df: pd.DataFrame,
        method: str = "ffill",
        columns: List[str] = None,
        limit: int = None
    ) -> pd.DataFrame:
        """
        Preenche valores faltantes.
        
        Args:
            df: DataFrame de entrada
            method: Método ('ffill', 'bfill', 'interpolate', 'mean')
            columns: Colunas a processar (None = todas numéricas)
            limit: Limite de preenchimentos consecutivos
            
        Returns:
            DataFrame com valores preenchidos
        """
        df = df.copy()
        
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()
        
        for col in columns:
            if col not in df.columns:
                continue
                
            if method == "ffill":
                df[col] = df[col].ffill(limit=limit)
            elif method == "bfill":
                df[col] = df[col].bfill(limit=limit)
            elif method == "interpolate":
                df[col] = df[col].interpolate(method='linear', limit=limit)
            elif method == "mean":
                df[col] = df[col].fillna(df[col].mean())
        
        return df
    
    # ================================================================
    # MERGE E COMBINAÇÃO
    # ================================================================
    
    def merge_multi_source(
        self,
        dataframes: List[pd.DataFrame],
        on: Union[str, List[str]],
        how: str = "outer",
        suffixes: List[str] = None
    ) -> pd.DataFrame:
        """
        Combina múltiplos DataFrames de diferentes fontes.
        
        Args:
            dataframes: Lista de DataFrames
            on: Coluna(s) para join
            how: Tipo de join ('outer', 'inner', 'left', 'right')
            suffixes: Sufixos para colunas duplicadas
            
        Returns:
            DataFrame combinado
        """
        if len(dataframes) == 0:
            return pd.DataFrame()
        
        if len(dataframes) == 1:
            return dataframes[0]
        
        result = dataframes[0]
        
        for i, df in enumerate(dataframes[1:], start=1):
            suffix = suffixes[i] if suffixes and len(suffixes) > i else f"_{i}"
            result = result.merge(
                df,
                on=on,
                how=how,
                suffixes=("", suffix)
            )
        
        return result
    
    def stack_data(
        self,
        dataframes: List[pd.DataFrame],
        add_source_col: bool = True,
        source_names: List[str] = None
    ) -> pd.DataFrame:
        """
        Empilha múltiplos DataFrames verticalmente.
        
        Args:
            dataframes: Lista de DataFrames
            add_source_col: Se True, adiciona coluna indicando origem
            source_names: Nomes das fontes
            
        Returns:
            DataFrame empilhado
        """
        if add_source_col and source_names:
            for i, df in enumerate(dataframes):
                df = df.copy()
                df['_source'] = source_names[i] if i < len(source_names) else f"source_{i}"
                dataframes[i] = df
        
        return pd.concat(dataframes, ignore_index=True)
    
    # ================================================================
    # I/O DE DADOS
    # ================================================================
    
    def load_all_from_folder(
        self,
        folder_path: Union[str, Path],
        pattern: str = "*.parquet"
    ) -> pd.DataFrame:
        """
        Carrega e concatena todos os arquivos de uma pasta.
        
        Args:
            folder_path: Caminho da pasta
            pattern: Padrão de arquivos (glob)
            
        Returns:
            DataFrame concatenado
        """
        folder = Path(folder_path)
        files = list(folder.glob(pattern))
        
        if not files:
            self.logger.warning(f"Nenhum arquivo encontrado em {folder} com padrão {pattern}")
            return pd.DataFrame()
        
        dataframes = []
        for file in files:
            try:
                if file.suffix == ".parquet":
                    df = pd.read_parquet(file)
                elif file.suffix == ".csv":
                    df = pd.read_csv(file)
                elif file.suffix == ".xlsx":
                    df = pd.read_excel(file)
                else:
                    continue
                
                df['_source_file'] = file.name
                dataframes.append(df)
                
            except Exception as e:
                self.logger.error(f"Erro ao carregar {file}: {e}")
        
        if dataframes:
            return pd.concat(dataframes, ignore_index=True)
        
        return pd.DataFrame()

