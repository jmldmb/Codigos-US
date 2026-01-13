# -*- coding: utf-8 -*-
"""
Providers Module - US Power Sector Data System
===============================================

Implementações de provedores de dados para diferentes ISOs e fontes.
"""

from .eia import EIAProvider
from .pjm import PJMProvider
from .ercot import ERCOTProvider
from .caiso import CAISOProvider
from .miso import MISOProvider
from .nyiso import NYISOProvider
from .isone import ISONEProvider
from .spp import SPPProvider

__all__ = [
    'EIAProvider',
    'PJMProvider',
    'ERCOTProvider',
    'CAISOProvider',
    'MISOProvider',
    'NYISOProvider',
    'ISONEProvider',
    'SPPProvider'
]

# Mapeamento de região para provedor
REGION_PROVIDERS = {
    'pjm': PJMProvider,
    'ercot': ERCOTProvider,
    'caiso': CAISOProvider,
    'miso': MISOProvider,
    'nyiso': NYISOProvider,
    'isone': ISONEProvider,
    'spp': SPPProvider
}

def get_provider(region: str):
    """
    Retorna a classe do provedor para uma região.
    
    Args:
        region: Nome da região (pjm, ercot, etc.)
        
    Returns:
        Classe do provedor
    """
    region = region.lower()
    if region not in REGION_PROVIDERS:
        raise ValueError(f"Região não suportada: {region}. Opções: {list(REGION_PROVIDERS.keys())}")
    return REGION_PROVIDERS[region]

"""
Providers Module - US Power Sector Data System
===============================================

Implementações de provedores de dados para diferentes ISOs e fontes.
"""

from .eia import EIAProvider
from .pjm import PJMProvider
from .ercot import ERCOTProvider
from .caiso import CAISOProvider
from .miso import MISOProvider
from .nyiso import NYISOProvider
from .isone import ISONEProvider
from .spp import SPPProvider

__all__ = [
    'EIAProvider',
    'PJMProvider',
    'ERCOTProvider',
    'CAISOProvider',
    'MISOProvider',
    'NYISOProvider',
    'ISONEProvider',
    'SPPProvider'
]

# Mapeamento de região para provedor
REGION_PROVIDERS = {
    'pjm': PJMProvider,
    'ercot': ERCOTProvider,
    'caiso': CAISOProvider,
    'miso': MISOProvider,
    'nyiso': NYISOProvider,
    'isone': ISONEProvider,
    'spp': SPPProvider
}

def get_provider(region: str):
    """
    Retorna a classe do provedor para uma região.
    
    Args:
        region: Nome da região (pjm, ercot, etc.)
        
    Returns:
        Classe do provedor
    """
    region = region.lower()
    if region not in REGION_PROVIDERS:
        raise ValueError(f"Região não suportada: {region}. Opções: {list(REGION_PROVIDERS.keys())}")
    return REGION_PROVIDERS[region]

