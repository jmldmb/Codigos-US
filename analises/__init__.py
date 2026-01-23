# -*- coding: utf-8 -*-
"""
Módulo de Análises - US Power Sector
=====================================

Análises modulares do setor elétrico americano.
Cada análise é independente e pode ser executada separadamente.

Análises disponíveis:
- cap_instalada: Capacidade instalada histórica agregada (1990-2024)
- cap_projetada: Projeção de capacidade (bottom-up)
- cap_historica: Capacidade histórica por usina (2020-2024)
- geracao: Geração de energia por usina (2020-2024)
- fator_capacidade: Fator de capacidade (combina cap_historica + geracao)
- precos_wholesale: Preços wholesale por hub/RTO (2024-2026)
- precos_retail: Preços retail por estado/setor (2024-2025)
- spark_spread: Spark spread (margem bruta teórica de usinas a gás natural)
- carga_demanda_pjm: Carga/demanda horária do PJM
- carga_demanda_ercot: Carga/demanda horária do ERCOT
- price_futures_ercot: Preços de contratos futuros ERCOT (2025-2027)

Uso:
    # Executar análise específica
    python -m analises.cap_instalada.analise
    python -m analises.cap_projetada.analise
    python -m analises.cap_historica.analise
    python -m analises.geracao.analise
    python -m analises.fator_capacidade.analise
    python -m analises.precos_wholesale.analise
    python -m analises.precos_retail.analise
    python -m analises.spark_spread.analise
    python -m analises.carga_demanda_pjm.analise
    python -m analises.carga_demanda_ercot.analise
    python -m analises.price_futures_ercot.analise
    
    # Via código
    from analises.cap_instalada import CapacidadeInstaladaAnalise
    analise = CapacidadeInstaladaAnalise()
    analise.run()
"""

from .base_analise import BaseAnalise
from .cap_instalada import CapacidadeInstaladaAnalise
from .cap_projetada import CapacidadeProjetadaAnalise
from .cap_historica import CapacidadeHistoricaAnalise
from .geracao import GeracaoAnalise
from .fator_capacidade import FatorCapacidadeAnalise
from .precos_wholesale import PrecosWholesaleAnalise
from .precos_retail import PrecosRetailAnalise
from .spark_spread import SparkSpreadAnalise
from .carga_demanda_pjm import CargaDemandaPJMAnalise
from .carga_demanda_ercot import CargaDemandaERCOTAnalise
from .price_futures_ercot import PriceFuturesERCOTAnalise

__all__ = [
    'BaseAnalise',
    'CapacidadeInstaladaAnalise',
    'CapacidadeProjetadaAnalise',
    'CapacidadeHistoricaAnalise',
    'GeracaoAnalise',
    'FatorCapacidadeAnalise',
    'PrecosWholesaleAnalise',
    'PrecosRetailAnalise',
    'SparkSpreadAnalise',
    'CargaDemandaPJMAnalise',
    'CargaDemandaERCOTAnalise',
    'PriceFuturesERCOTAnalise',
]

