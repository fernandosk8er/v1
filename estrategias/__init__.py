#!/usr/bin/env python3
"""
ESTRATEGIAS/__INIT__.PY - Carga explícita (SIN import dinámico)

Simple y robusto:
1. Importa cada estrategia manualmente
2. Las agrega a una lista
3. El orquestador itera la lista

Para AGREGAR nueva estrategia:
1. Crea estrategia_nombre.py en esta carpeta
2. Agrega import aquí
3. Agrega a la lista

Sin complejidad de imports dinámicos.
"""

import logging

logger = logging.getLogger('Estrategias')

# ===== IMPORTAR ESTRATEGIAS EXPLÍCITAMENTE =====

estrategias_cargadas = []
errores = []

# Estrategia Normal
try:
    from .estrategia_normal import EstrategiaNormal
    estrategias_cargadas.append(EstrategiaNormal())
    logger.info("✅ Cargada: EstrategiaNormal")
except Exception as e:
    errores.append(f"EstrategiaNormal: {e}")
    logger.error(f"❌ Error cargando EstrategiaNormal: {e}")

# Futuras estrategias (descomenta cuando las crees):
# try:
#     from .estrategia_conservador import EstrategiaConservador
#     estrategias_cargadas.append(EstrategiaConservador())
#     logger.info("✅ Cargada: EstrategiaConservador")
# except Exception as e:
#     errores.append(f"EstrategiaConservador: {e}")
#     logger.error(f"❌ Error cargando EstrategiaConservador: {e}")
#
# try:
#     from .estrategia_fuerza import EstrategiaFuerza
#     estrategias_cargadas.append(EstrategiaFuerza())
#     logger.info("✅ Cargada: EstrategiaFuerza")
# except Exception as e:
#     errores.append(f"EstrategiaFuerza: {e}")
#     logger.error(f"❌ Error cargando EstrategiaFuerza: {e}")


# ===== FUNCIONES PÚBLICAS =====

def obtener_estrategias():
    """Retorna lista de estrategias cargadas"""
    return estrategias_cargadas


def contar_estrategias():
    """Retorna cantidad de estrategias"""
    return len(estrategias_cargadas)


def hay_errores():
    """Retorna True si hubo errores en carga"""
    return len(errores) > 0


def obtener_errores():
    """Retorna lista de errores"""
    return errores
