#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANÁLISE: Preços de Futuros ERCOT
=================================

Processa e analisa dados de preços de contratos futuros de eletricidade ERCOT
usando Bloomberg API.

Fonte:
- Bloomberg API (wrapper interno)

Uso:
    python -m analises.price_futures_ercot.analise
"""

import sys
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timedelta
from io import StringIO

import json
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent.parent.absolute()
sys.path.insert(0, str(ROOT_DIR))

from analises.base_analise import BaseAnalise


#############
## FUNÇÕES BLOOMBERG API (Wrapper interno) ##
#############

def bdh(tickers: list, flds: list, start_date: str, end_date: str, 
        url: str = "http://10.10.60.147/api/", **kwargs) -> pd.DataFrame:
    """
    Bloomberg Historical Data (bdh) - dados históricos.
    
    Args:
        tickers: Lista de tickers Bloomberg
        flds: Lista de campos Bloomberg
        start_date: Data inicial no formato YYYYMMDD
        end_date: Data final no formato YYYYMMDD
        url: URL da API wrapper Bloomberg (padrão: servidor interno)
        **kwargs: Overrides adicionais
        
    Returns:
        DataFrame com os dados históricos
    """
    try:
        att_values = {
            "method": "bdh",
            "start_date": start_date,
            "end_date": end_date,
            "tickers": tickers,
            "flds": flds,
            "ovrds": list(map(list, kwargs.items()))
        }
        payload = json.dumps(att_values)
        headers = {"Content-Type": "application/json"}
        
        response = requests.request("POST", url, headers=headers, data=payload, timeout=60)
        
        # Verificar status da resposta
        if response.status_code != 200:
            raise Exception(f"Erro HTTP {response.status_code}: {response.text[:200]}")
        
        # Verificar se há conteúdo
        if not response.text or response.text.strip() == '':
            return pd.DataFrame()
        
        df = pd.read_csv(StringIO(response.text))
        return df
    except Exception as e:
        raise Exception(f"Erro ao buscar dados Bloomberg: {e}")


class PriceFuturesERCOTAnalise(BaseAnalise):
    """
    Análise de preços de contratos futuros ERCOT.
    
    Busca dados de preços spot e futuros de eletricidade ERCOT via Bloomberg API.
    """
    
    # ==========================================================================
    # METADADOS
    # ==========================================================================
    NOME = "price_futures_ercot"
    VERSAO = "1.0.0"
    DESCRICAO = "Preços de contratos futuros de eletricidade ERCOT via Bloomberg API"
    
    def __init__(self):
        """Inicializa a análise."""
        super().__init__()
        
        # Carregar configurações
        self.bloomberg_url = self.config.get('parametros', {}).get('bloomberg_api_url', 'http://10.10.60.147/api/')
        self.data_inicio = self.config.get('parametros', {}).get('data_inicio', '20250101')
        self.data_fim = self.config.get('parametros', {}).get('data_fim', '20271231')
        self.campo_preco = self.config.get('parametros', {}).get('campo_preco', 'PX_LAST')
        self.month_codes = self.config.get('parametros', {}).get('month_codes', {})
        self.base_ticker = self.config.get('filtros', {}).get('contratos', {}).get('base_ticker', 'FN3AM')
        self.spot_ticker = self.config.get('filtros', {}).get('contratos', {}).get('spot', 'ERDAHBNT Index')
    
    # ==========================================================================
    # MÉTODOS PRIVADOS
    # ==========================================================================
    
    def _generate_futures_contracts(self) -> List[str]:
        """
        Gera lista de tickers de contratos futuros de Jan 2025 a Dec 2027.
        
        Returns:
            Lista de tickers Bloomberg (ex: ['FN3AM F25 Index', 'FN3AM G25 Index', ...])
        """
        contracts = []
        
        # Gerar contratos de 2025 a 2027
        for year in [25, 26, 27]:  # 2025, 2026, 2027
            for month_num in range(1, 13):
                month_str = f"{month_num:02d}"
                month_code = self.month_codes.get(month_str)
                
                if month_code:
                    ticker = f"{self.base_ticker} {month_code}{year} Index"
                    contracts.append(ticker)
        
        return contracts
    
    def _fetch_spot_price(self) -> pd.DataFrame:
        """
        Busca preço spot ERCOT.
        
        Returns:
            DataFrame com preço spot histórico
        """
        self.logger.info(f"Buscando preço spot: {self.spot_ticker}")
        
        try:
            df = bdh(
                [self.spot_ticker],
                [self.campo_preco],
                self.data_inicio,
                self.data_fim,
                url=self.bloomberg_url
            )
            
            if df.empty:
                self.logger.warning(f"Nenhum dado obtido para {self.spot_ticker}")
                return pd.DataFrame()
            
            # Renomear colunas para padrão
            if len(df.columns) >= 2:
                df.columns = ['date', 'spot_price']
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
                df['contract'] = 'Spot'
                df['contract_month'] = None
                df['contract_year'] = None
            
            self.logger.info(f"  Registros spot obtidos: {len(df)}")
            return df
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar preço spot: {e}")
            return pd.DataFrame()
    
    def _fetch_futures_prices(self, contracts: List[str]) -> pd.DataFrame:
        """
        Busca preços de contratos futuros.
        
        Args:
            contracts: Lista de tickers de contratos futuros
            
        Returns:
            DataFrame com preços históricos de todos os contratos
        """
        self.logger.info(f"Buscando preços de {len(contracts)} contratos futuros...")
        
        all_dataframes = []
        
        # Buscar dados em lotes para evitar timeouts
        batch_size = 10
        total_batches = (len(contracts) - 1) // batch_size + 1
        
        for i in range(0, len(contracts), batch_size):
            batch = contracts[i:i+batch_size]
            batch_num = i // batch_size + 1
            self.logger.info(f"  Processando lote {batch_num}/{total_batches}: {len(batch)} contratos")
            
            try:
                df = bdh(
                    batch,
                    [self.campo_preco],
                    self.data_inicio,
                    self.data_fim,
                    url=self.bloomberg_url
                )
                
                if not df.empty:
                    all_dataframes.append(df)
                    self.logger.debug(f"    {len(df)} registros obtidos para lote")
                else:
                    self.logger.warning(f"    Nenhum dado obtido para lote")
                    
            except Exception as e:
                self.logger.warning(f"    Erro ao buscar lote: {e}")
                continue
        
        if not all_dataframes:
            self.logger.warning("Nenhum dado de futuros obtido")
            return pd.DataFrame()
        
        # Combinar todos os DataFrames
        # Bloomberg retorna cada ticker como uma coluna, então precisamos fazer merge por data
        if len(all_dataframes) == 1:
            df_combined = all_dataframes[0]
        else:
            # Fazer merge progressivo por data
            df_combined = all_dataframes[0]
            for df in all_dataframes[1:]:
                # Identificar coluna de data (primeira coluna)
                date_col = df_combined.columns[0]
                date_col_df = df.columns[0]
                
                # Fazer merge por data
                df_combined = pd.merge(
                    df_combined,
                    df,
                    left_on=date_col,
                    right_on=date_col_df,
                    how='outer',
                    suffixes=('', '_dup')
                )
                
                # Remover coluna de data duplicada se existir
                if date_col_df in df_combined.columns and date_col_df != date_col:
                    df_combined = df_combined.drop(columns=[date_col_df])
        
        self.logger.info(f"  Total de registros de futuros obtidos: {len(df_combined)}")
        
        return df_combined
    
    def _process_futures_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Processa dados de futuros para formato padronizado.
        
        Args:
            df: DataFrame bruto do Bloomberg
            
        Returns:
            DataFrame processado
        """
        if df.empty:
            return df
        
        # O formato do Bloomberg: primeira coluna = date, demais = preços por contrato (ticker como nome da coluna)
        df_processed = df.copy()
        
        # Identificar e renomear coluna de data (primeira coluna)
        date_col = df_processed.columns[0]
        df_processed = df_processed.rename(columns={date_col: 'date'})
        
        # Converter data
        df_processed['date'] = pd.to_datetime(df_processed['date'], errors='coerce')
        
        # Remover linhas com data inválida
        df_processed = df_processed.dropna(subset=['date'])
        
        # Transformar de wide para long format
        # Todas as colunas exceto 'date' são tickers
        id_vars = ['date']
        value_vars = [col for col in df_processed.columns if col != 'date']
        
        df_long = pd.melt(
            df_processed,
            id_vars=id_vars,
            value_vars=value_vars,
            var_name='ticker',
            value_name='price'
        )
        
        # Remover linhas sem preço
        df_long = df_long.dropna(subset=['price'])
        
        # Extrair informações do contrato do ticker
        # Exemplo: 'FN3AM G26 Index' -> month='G', year=26
        def extract_contract_info(ticker_str):
            try:
                # Remover 'Index' e espaços
                parts = ticker_str.replace(' Index', '').split()
                if len(parts) >= 2:
                    base = parts[0]  # FN3AM
                    month_year = parts[1]  # G26
                    
                    if len(month_year) >= 3:
                        month_code = month_year[0]  # G
                        year_code = month_year[1:]  # 26
                        
                        # Mapear código de mês para número
                        month_map = {v: k for k, v in self.month_codes.items()}
                        month_num = month_map.get(month_code, None)
                        
                        # Converter ano (26 -> 2026)
                        year = 2000 + int(year_code) if len(year_code) == 2 else int(year_code)
                        
                        return pd.Series({
                            'contract': ticker_str,
                            'contract_month_code': month_code,
                            'contract_month': int(month_num) if month_num else None,
                            'contract_year': year
                        })
            except:
                pass
            return pd.Series({
                'contract': ticker_str,
                'contract_month_code': None,
                'contract_month': None,
                'contract_year': None
            })
        
        contract_info = df_long['ticker'].apply(extract_contract_info)
        df_long = pd.concat([df_long, contract_info], axis=1)
        
        # Remover coluna ticker original (já temos 'contract')
        df_long = df_long.drop(columns=['ticker'])
        
        # Renomear price
        df_long.rename(columns={'price': 'futures_price'}, inplace=True)
        
        # Ordenar
        df_long = df_long.sort_values(['date', 'contract_year', 'contract_month']).reset_index(drop=True)
        
        return df_long
    
    def _combine_spot_and_futures(self, df_spot: pd.DataFrame, df_futures: pd.DataFrame) -> pd.DataFrame:
        """
        Combina dados de spot e futuros em um único DataFrame.
        
        Args:
            df_spot: DataFrame com preços spot
            df_futures: DataFrame com preços de futuros
            
        Returns:
            DataFrame combinado
        """
        # Preparar spot - manter estrutura com spot_price
        if not df_spot.empty:
            df_spot = df_spot[['date', 'spot_price', 'contract', 'contract_month', 'contract_year']].copy()
            df_spot['futures_price'] = None
            df_spot['price'] = df_spot['spot_price']  # Para compatibilidade com visualizações
        
        # Preparar futuros - manter estrutura com futures_price
        if not df_futures.empty:
            # Manter todas as colunas relevantes
            futures_cols = ['date', 'futures_price', 'contract', 'contract_month_code', 
                          'contract_month', 'contract_year']
            available_cols = [col for col in futures_cols if col in df_futures.columns]
            df_futures = df_futures[available_cols].copy()
            df_futures['spot_price'] = None
            df_futures['price'] = df_futures['futures_price']  # Para compatibilidade com visualizações
        
        # Combinar
        if df_spot.empty and df_futures.empty:
            return pd.DataFrame()
        elif df_spot.empty:
            return df_futures
        elif df_futures.empty:
            return df_spot
        else:
            # Garantir que ambas tenham as mesmas colunas
            all_columns = set(df_spot.columns) | set(df_futures.columns)
            for col in all_columns:
                if col not in df_spot.columns:
                    df_spot[col] = None
                if col not in df_futures.columns:
                    df_futures[col] = None
            
            # Ordenar colunas de forma consistente
            common_cols = ['date', 'contract', 'spot_price', 'futures_price', 'price',
                          'contract_month_code', 'contract_month', 'contract_year']
            common_cols = [col for col in common_cols if col in all_columns]
            other_cols = sorted([col for col in all_columns if col not in common_cols])
            col_order = common_cols + other_cols
            
            df_spot = df_spot[col_order]
            df_futures = df_futures[col_order]
            
            # Combinar mantendo estrutura
            df_combined = pd.concat([df_spot, df_futures], ignore_index=True, sort=False)
            return df_combined
    
    def _create_visualizations(self, df: pd.DataFrame) -> List[Path]:
        """
        Cria visualizações dos dados.
        
        Args:
            df: DataFrame processado
            
        Returns:
            Lista de paths dos gráficos salvos
        """
        self.logger.info("Criando visualizações...")
        saved_paths = []
        
        if df.empty:
            self.logger.warning("Sem dados para visualizar")
            return saved_paths
        
        try:
            # 1. Gráfico de preços spot e futuros ao longo do tempo
            fig, ax = plt.subplots(figsize=(14, 8))
            
            # Plotar spot
            if 'spot_price' in df.columns:
                df_spot = df[df['contract'] == 'Spot'].copy()
                if not df_spot.empty:
                    ax.plot(df_spot['date'], df_spot['spot_price'], 
                           label='Spot Price', linewidth=2, color='black', alpha=0.7)
            
            # Plotar alguns contratos futuros principais (primeiro, médio, último)
            if 'price' in df.columns:
                df_futures = df[df['contract'] != 'Spot'].copy()
                if not df_futures.empty:
                    # Agrupar por contrato e pegar alguns representativos
                    contracts = df_futures['contract'].unique()
                    if len(contracts) > 0:
                        # Primeiro, alguns do meio, último
                        n_samples = min(10, len(contracts))
                        sample_indices = np.linspace(0, len(contracts)-1, n_samples, dtype=int)
                        sample_contracts = [contracts[i] for i in sample_indices]
                        
                        for contract in sample_contracts:
                            df_contract = df_futures[df_futures['contract'] == contract].copy()
                            if not df_contract.empty:
                                ax.plot(df_contract['date'], df_contract['price'], 
                                       label=contract, linewidth=1, alpha=0.6)
            
            ax.set_xlabel('Data', fontsize=12)
            ax.set_ylabel('Preço ($/MWh)', fontsize=12)
            ax.set_title('Preços Spot e Futuros ERCOT', fontsize=14, fontweight='bold')
            ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            
            path = self.salvar_grafico(fig, 'precos_spot_futuros')
            saved_paths.append(path)
            plt.close()
            
            # 2. Curva de preços futuros (última data disponível)
            if 'price' in df.columns and 'date' in df.columns:
                df_futures = df[df['contract'] != 'Spot'].copy()
                if not df_futures.empty:
                    # Pegar última data disponível
                    last_date = df_futures['date'].max()
                    df_last = df_futures[df_futures['date'] == last_date].copy()
                    
                    if not df_last.empty and 'contract_year' in df_last.columns and 'contract_month' in df_last.columns:
                        # Criar coluna de data do contrato
                        df_last['contract_date'] = pd.to_datetime(
                            df_last.apply(lambda x: f"{x['contract_year']}-{x['contract_month']:02d}-01", axis=1)
                        )
                        df_last = df_last.sort_values('contract_date')
                        
                        fig, ax = plt.subplots(figsize=(12, 6))
                        ax.plot(df_last['contract_date'], df_last['price'], 
                               marker='o', linewidth=2, markersize=6)
                        ax.set_xlabel('Mês do Contrato', fontsize=12)
                        ax.set_ylabel('Preço Futuro ($/MWh)', fontsize=12)
                        ax.set_title(f'Curva de Preços Futuros ERCOT - {last_date.strftime("%Y-%m-%d")}', 
                                   fontsize=14, fontweight='bold')
                        ax.grid(True, alpha=0.3)
                        plt.xticks(rotation=45)
                        plt.tight_layout()
                        
                        path = self.salvar_grafico(fig, 'curva_precos_futuros')
                        saved_paths.append(path)
                        plt.close()
            
        except Exception as e:
            self.logger.error(f"Erro ao criar visualizações: {e}", exc_info=True)
        
        return saved_paths
    
    # ==========================================================================
    # MÉTODO PRINCIPAL
    # ==========================================================================
    
    def executar(self) -> Dict[str, Any]:
        """
        Executa a análise principal.
        
        Returns:
            Dicionário com resultados da análise
        """
        resultados = {}
        
        # 1. Gerar lista de contratos futuros
        contracts = self._generate_futures_contracts()
        self.logger.info(f"Total de contratos futuros a buscar: {len(contracts)}")
        self._log_resultado('total_contratos_futuros', len(contracts))
        
        # 2. Buscar preço spot
        df_spot = self._fetch_spot_price()
        if not df_spot.empty:
            self.salvar_dados(df_spot, 'dados_spot', ['parquet'])
            self._log_resultado('registros_spot', len(df_spot))
        
        # 3. Buscar preços de futuros
        df_futures_raw = self._fetch_futures_prices(contracts)
        if not df_futures_raw.empty:
            self.salvar_dados(df_futures_raw, 'dados_futuros_brutos', ['parquet'])
            self._log_resultado('registros_futuros_brutos', len(df_futures_raw))
        
        # 4. Processar dados de futuros
        df_futures = self._process_futures_data(df_futures_raw)
        if not df_futures.empty:
            self.salvar_dados(df_futures, 'dados_futuros_processados', ['parquet'])
            self._log_resultado('registros_futuros_processados', len(df_futures))
        
        # 5. Combinar spot e futuros
        df_combined = self._combine_spot_and_futures(df_spot, df_futures)
        if not df_combined.empty:
            self.salvar_dados(df_combined, 'dados_combinados', ['parquet', 'xlsx'])
            self._log_resultado('registros_combinados', len(df_combined))
            resultados['df_final'] = df_combined
        
        # 6. Criar visualizações
        if not df_combined.empty:
            saved_charts = self._create_visualizations(df_combined)
            resultados['graficos_salvos'] = len(saved_charts)
        
        # 7. Resumo
        self.logger.info("")
        self.logger.info("RESUMO:")
        self.logger.info(f"  Contratos futuros: {len(contracts)}")
        if not df_spot.empty:
            self.logger.info(f"  Registros spot: {len(df_spot)}")
        if not df_futures.empty:
            self.logger.info(f"  Registros futuros: {len(df_futures)}")
        if not df_combined.empty:
            self.logger.info(f"  Registros combinados: {len(df_combined)}")
        
        resultados['total_registros'] = len(df_combined) if not df_combined.empty else 0
        resultados['sucesso'] = True
        
        return resultados


# =============================================================================
# PONTO DE ENTRADA
# =============================================================================

if __name__ == "__main__":
    # Executar análise diretamente
    analise = PriceFuturesERCOTAnalise()
    resultados = analise.run()
    
    # Imprimir resultados
    print("\nResultados:")
    for key, value in resultados.items():
        if key != 'df_final':
            print(f"  {key}: {value}")
