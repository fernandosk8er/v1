#!/usr/bin/env python3
"""
estrategias/__init__.py

Descubrimiento y carga dinámica de estrategias.
Import automático de todas las estrategias en la carpeta.
"""

import sys
import logging
from pathlib import Path

# Setup logging
logger = logging.getLogger('Estrategias')

# Agregar carpeta padre al PATH para imports
ESTRATEGIAS_DIR = Path(__file__).parent
sys.path.insert(0, str(ESTRATEGIAS_DIR.parent))

# Importar base
from base_estrategia import registrar_estrategia, obtener_estrategia, listar_estrategias

# ===== AUTO-DESCUBRIMIENTO DE ESTRATEGIAS =====

def cargar_estrategias():
    """
    Descubre y carga todas las estrategias disponibles.
    
    Busca archivos estrategia_*.py en esta carpeta y los importa.
    Cada archivo debe tener una clase que herede de BaseEstrategia.
    """
    
    estrategias_encontradas = 0
    errores = []
    
    # Listar todos los archivos .py en esta carpeta
    archivos = sorted(ESTRATEGIAS_DIR.glob('estrategia_*.py'))
    
    if not archivos:
        logger.warning("⚠️  No se encontraron estrategias (busca estrategia_*.py)")
        return
    
    logger.info(f"🔍 Descubriendo estrategias en {ESTRATEGIAS_DIR}")
    
    for archivo in archivos:
        nombre_archivo = archivo.stem
        nombre_modulo = f"estrategias.{nombre_archivo}"
        
        try:
            # Importar módulo dinámicamente
            modulo = __import__(nombre_modulo, fromlist=[nombre_archivo])
            
            # Buscar clase que herede de BaseEstrategia
            for atributo_nombre in dir(modulo):
                atributo = getattr(modulo, atributo_nombre)
                
                # Verificar que sea una clase y que herede de BaseEstrategia
                if (isinstance(atributo, type) and 
                    atributo_nombre.startswith('Estrategia') and
                    atributo.__module__ == nombre_modulo):
                    
                    # Crear instancia
                    try:
                        instancia = atributo()
                        nombre_estrategia = instancia.nombre
                        
                        # Registrar
                        registrar_estrategia(nombre_estrategia, atributo)
                        
                        logger.info(f"  ✅ {nombre_estrategia:<20} → {archivo.name}")
                        estrategias_encontradas += 1
                    
                    except Exception as e:
                        errores.append(f"{nombre_archivo}: {e}")
                        logger.error(f"  ❌ Error instanciando {atributo_nombre}: {e}")
        
        except ImportError as e:
            errores.append(f"{nombre_archivo}: ImportError - {e}")
            logger.error(f"  ❌ Error importando {nombre_archivo}: {e}")
        except Exception as e:
            errores.append(f"{nombre_archivo}: {e}")
            logger.error(f"  ❌ Error cargando {nombre_archivo}: {e}")
    
    logger.info(f"✅ Cargadas {estrategias_encontradas} estrategias")
    
    if errores:
        logger.warning(f"⚠️  {len(errores)} errores durante carga")
    
    return estrategias_encontradas


# ===== CARGA AUTOMÁTICA AL IMPORTAR =====

# Descomenta cuando agregues estrategias reales
# cargar_estrategias()

# Por ahora: lista vacía (estrategias serán agregadas después)
ESTRATEGIAS_ACTIVAS = []


if __name__ == '__main__':
    print("="*80)
    print("ESTRATEGIAS - Auto-descubrimiento dinámico")
    print("="*80)
    print(f"\nCarpeta: {ESTRATEGIAS_DIR}")
    print(f"Estrategias disponibles: {listar_estrategias()}")
    print("\nPara agregar una estrategia:")
    print("  1. Crea estrategia_nombre.py en esta carpeta")
    print("  2. Hereda de BaseEstrategia")
    print("  3. Implementa eval() y obtener_monto()")
    print("  4. Descomenta cargar_estrategias() en __init__.py")
    print("="*80)
