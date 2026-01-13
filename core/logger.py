# -*- coding: utf-8 -*-
"""
Logger Module
=============

Configuração centralizada de logging para todo o sistema.
"""

import os
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger(
    name: str = "us_power_system",
    log_file: str = None,
    level: str = "INFO",
    formato: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    max_bytes: int = 10485760,
    backup_count: int = 5
) -> logging.Logger:
    """
    Configura e retorna um logger.
    
    Args:
        name: Nome do logger
        log_file: Caminho do arquivo de log (opcional)
        level: Nível de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        formato: Formato das mensagens de log
        max_bytes: Tamanho máximo do arquivo de log antes de rotacionar
        backup_count: Número de backups a manter
        
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    
    # Evitar duplicação de handlers
    if logger.handlers:
        return logger
    
    formatter = logging.Formatter(formato)
    
    # Handler para console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para arquivo (se especificado)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Obtém um logger existente ou cria um novo.
    
    Args:
        name: Nome do logger (se None, usa o root logger do sistema)
        
    Returns:
        Logger
    """
    if name is None:
        name = "us_power_system"
    return logging.getLogger(name)

"""
Logger Module
=============

Configuração centralizada de logging para todo o sistema.
"""

import os
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger(
    name: str = "us_power_system",
    log_file: str = None,
    level: str = "INFO",
    formato: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    max_bytes: int = 10485760,
    backup_count: int = 5
) -> logging.Logger:
    """
    Configura e retorna um logger.
    
    Args:
        name: Nome do logger
        log_file: Caminho do arquivo de log (opcional)
        level: Nível de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        formato: Formato das mensagens de log
        max_bytes: Tamanho máximo do arquivo de log antes de rotacionar
        backup_count: Número de backups a manter
        
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    
    # Evitar duplicação de handlers
    if logger.handlers:
        return logger
    
    formatter = logging.Formatter(formato)
    
    # Handler para console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para arquivo (se especificado)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Obtém um logger existente ou cria um novo.
    
    Args:
        name: Nome do logger (se None, usa o root logger do sistema)
        
    Returns:
        Logger
    """
    if name is None:
        name = "us_power_system"
    return logging.getLogger(name)

