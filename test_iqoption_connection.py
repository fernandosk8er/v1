#!/usr/bin/env python3
"""
TEST_IQOPTION_CONNECTION.PY - Diagnosticar problema de conexión

Verifica:
1. Variables de entorno correctas
2. Firma de IQOptionAPI
3. Conexión a IQ Option
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

print("\n" + "="*80)
print("TEST: Diagnosticar IQOptionAPI Connection")
print("="*80 + "\n")

# Cargar .env
load_dotenv()

# ===== PASO 1: Verificar variables de entorno =====
print("PASO 1: Verificar variables de entorno")
print("-" * 80)

email = os.getenv('IQOPTION_EMAIL')
password = os.getenv('IQOPTION_PASSWORD')

print(f"IQOPTION_EMAIL: {email}")
print(f"IQOPTION_PASSWORD: {password}")

if not email:
    print("ERROR: IQOPTION_EMAIL no está en .env")
    sys.exit(1)

if not password:
    print("ERROR: IQOPTION_PASSWORD no está en .env")
    sys.exit(1)

print("OK: Ambas variables configuradas\n")

# ===== PASO 2: Ver firma de IQOptionAPI =====
print("PASO 2: Inspeccionar firma de IQOptionAPI")
print("-" * 80)

try:
    from iqoptionapi.api import IQOptionAPI
    import inspect
    
    sig = inspect.signature(IQOptionAPI.__init__)
    print(f"Firma: IQOptionAPI{sig}")
    print(f"Parámetros: {list(sig.parameters.keys())}\n")
    
except Exception as e:
    print(f"ERROR importando IQOptionAPI: {e}")
    sys.exit(1)

# ===== PASO 3: Intentar conexión =====
print("PASO 3: Intentar conexión a IQ Option")
print("-" * 80)

try:
    print(f"Conectando con email={email[:10]}... y password=***")
    
    # Probar diferentes formas de inicialización
    print("\n  Intento 1: IQOptionAPI(email, password)")
    try:
        iqapi = IQOptionAPI(email, password)
        print("  ✓ Exitoso")
        del iqapi
    except TypeError as e:
        print(f"  ✗ Error: {e}")
        
        print("\n  Intento 2: IQOptionAPI(email=email, password=password)")
        try:
            iqapi = IQOptionAPI(email=email, password=password)
            print("  ✓ Exitoso")
            del iqapi
        except TypeError as e2:
            print(f"  ✗ Error: {e2}")

except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)

print("\n" + "="*80)
print("TEST COMPLETADO")
print("="*80 + "\n")
