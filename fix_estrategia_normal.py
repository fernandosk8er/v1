#!/usr/bin/env python3
"""
FIX_ESTRATEGIA_NORMAL.py - Arregla automáticamente el import

Ejecuta en tu carpeta Bot modular:
    python fix_estrategia_normal.py
"""

from pathlib import Path

print("\n" + "="*80)
print("FIX AUTOMÁTICO: estrategia_normal.py")
print("="*80 + "\n")

archivo = Path("estrategias/estrategia_normal.py")

if not archivo.exists():
    print(f"❌ No encontrado: {archivo}")
    exit(1)

print(f"Leyendo: {archivo}")

# Leer contenido
with open(archivo, 'r', encoding='utf-8') as f:
    contenido = f.read()

# Verificar si ya está arreglado
if "from .base_estrategia import" in contenido:
    print("✅ Archivo ya está correcto (tiene el punto)")
    exit(0)

print("⚠️  Archivo tiene import incorrecto (sin punto)")
print("   Arreglando...\n")

# Reemplazar import incorrecto
contenido_nuevo = contenido.replace(
    "from base_estrategia import BaseEstrategia, registrar_estrategia",
    "from .base_estrategia import BaseEstrategia, registrar_estrategia"
)

# Guardar
with open(archivo, 'w', encoding='utf-8') as f:
    f.write(contenido_nuevo)

print("✅ ARREGLADO:\n")
print("   from .base_estrategia import BaseEstrategia, registrar_estrategia")
print("                ↑ Ahora tiene el PUNTO\n")

print("="*80)
print("Ahora ejecuta: python main.py")
print("="*80 + "\n")
