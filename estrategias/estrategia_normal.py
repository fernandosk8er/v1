#!/usr/bin/env python3
"""
ESTRATEGIA_NORMAL.PY - Ejemplo completo de estrategia

Hereda de BaseEstrategia e implementa:
- eval(vela): Lógica de evaluación
- obtener_monto(nivel): Cálculo de monto por martingala

Esta estrategia se activa cuando:
- DIF entre 30 y 40
- MD mínimo de 32
- Retroceso entre 6 y 8

NO ejecuta operación: solo pide via QUEUE_ORDENES
"""

import logging

# Import relativo (estrategias es un paquete Python)
from .base_estrategia import BaseEstrategia, registrar_estrategia


class EstrategiaNormal(BaseEstrategia):
    """
    Estrategia Normal - Activación en rangos DIF moderados
    
    Filtros:
    - 30 <= DIF <= 40
    - MD >= 32
    - 6 <= MR <= 8
    - Min pips >= 1.5
    
    Monto: Martingala estándar [1, 2, 4, 7, 15, 33]
    """
    
    def __init__(self):
        """Inicializa estrategia normal."""
        super().__init__('normal')
        
        # Configuración específica (heredada de config.py)
        self.dif_min = self.config.get('dif_min', 30)
        self.dif_max = self.config.get('dif_max', 40)
        self.md_min = 32  # Mínimo MD
        self.mr_min = 6
        self.mr_max = 8
        self.min_pips = 1.5
        
        # Ladder martingala
        self.ladder = [1.0, 2.0, 4.0, 7.0, 15.0, 33.0]
        
        self.logger.info(
            f"Configuración: DIF {self.dif_min}-{self.dif_max}, "
            f"MD>={self.md_min}, MR {self.mr_min}-{self.mr_max}"
        )
    
    def eval(self, vela):
        """
        Evalúa si la vela cumple filtros de estrategia normal.
        
        Criterios:
        1. Rango DIF válido (30-40)
        2. MD mínimo alcanzado (>=32)
        3. Retroceso en rango (6-8)
        4. Movimiento mínimo (>=1.5 pips)
        
        Args:
            vela (dict): Métricas de la vela
        
        Returns:
            dict con {'lado': 'CALL'/'PUT', 'confianza': float, 'razon': str}
            o None si no cumple
        """
        
        # Guardar ID última vela evaluada
        self.vela_ultima_id = vela.get('vela_id', 0)
        
        # ===== FILTRO 1: Rango DIF =====
        dif = vela.get('dif', 0)
        
        if not (self.dif_min <= dif <= self.dif_max):
            return None  # DIF fuera de rango
        
        # ===== FILTRO 2: MD mínimo =====
        md = vela.get('md', 0)
        
        if md < self.md_min:
            return None  # MD insuficiente
        
        # ===== FILTRO 3: Retroceso en rango =====
        mr = vela.get('mr', 0)
        
        if mr > 0 and (mr < self.mr_min or mr > self.mr_max):
            return None  # Retroceso fuera de rango
        
        # ===== FILTRO 4: Movimiento mínimo =====
        fc = vela.get('fc', 0)
        fv = vela.get('fv', 0)
        
        if fc < self.min_pips and fv < self.min_pips:
            return None  # Movimiento muy pequeño
        
        # ===== TODOS LOS FILTROS PASARON =====
        
        # Decidir lado (CALL si FC > FV, PUT si FV > FC)
        lado = 'CALL' if fc > fv else 'PUT'
        
        # Calcular confianza (0.0 a 1.0)
        # Mayor diferencia entre FC y FV = mayor confianza
        max_fuerza = max(fc, fv)
        min_fuerza = min(fc, fv)
        
        if max_fuerza > 0:
            ratio = min_fuerza / max_fuerza
            confianza = 1.0 - ratio  # Si ratio=0 (uno domina) → confianza=1.0
        else:
            confianza = 0.5
        
        # Normalizar a rango [0.5, 0.95] (nunca 0 ó 1)
        confianza = max(0.5, min(0.95, confianza))
        
        # Razón del análisis
        razon = (
            f"DIF={dif:.1f}({self.dif_min}-{self.dif_max}) "
            f"MD={md:.1f}(>={self.md_min}) "
            f"MR={mr:.1f}({self.mr_min}-{self.mr_max}) "
            f"Ratio={min_fuerza/max_fuerza:.2f}"
        )
        
        return {
            'lado': lado,
            'confianza': confianza,
            'razon': razon,
        }
    
    def obtener_monto(self, nivel_martingala):
        """
        Calcula monto para este nivel de martingala.
        
        Ladder: [1.0, 2.0, 4.0, 7.0, 15.0, 33.0]
        
        Args:
            nivel_martingala (int): Nivel (0=base, 1=1ª pérdida, etc)
        
        Returns:
            float: Monto a apostar
        
        Ejemplo:
            Nivel 0 (primera orden): $1.00
            Nivel 1 (después 1 pérdida): $2.00
            Nivel 2 (después 2 pérdidas): $4.00
            Nivel 5 (después 5 pérdidas): $33.00
            Nivel 6+ (tope): $33.00
        """
        
        # Asegurar que nivel no exceda ladder
        idx = min(nivel_martingala, len(self.ladder) - 1)
        
        monto = self.ladder[idx]
        
        return monto


# ===== REGISTRO AUTOMÁTICO =====

# Descomenta cuando estrategia esté lista
# registrar_estrategia('normal', EstrategiaNormal)


if __name__ == '__main__':
    print("="*80)
    print("ESTRATEGIA_NORMAL - Ejemplo de estrategia")
    print("="*80)
    print("\nEstructura:")
    print("  1. Hereda de BaseEstrategia")
    print("  2. Implementa eval(vela) - Lógica de decisión")
    print("  3. Implementa obtener_monto(nivel) - Cálculo de apuesta")
    print("  4. Se registra automáticamente en carpeta")
    print("\nUso:")
    print("  - No ejecuta operaciones directamente")
    print("  - Llama pedir_operacion(vela, resultado)")
    print("  - RAÍZ ejecuta en IQ Option")
    print("  - CHECKPOINT gestiona resultados")
    print("="*80)
