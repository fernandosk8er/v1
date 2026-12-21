#!/usr/bin/env python3
"""
BASE_ESTRATEGIA.PY - Interfaz abstracta para todas las estrategias

Cada estrategia DEBE heredar de BaseEstrategia e implementar:
- eval(vela) - Evaluar si vela cumple filtros
- obtener_monto(nivel_martingala) - Calcular monto a apostar

La estrategia NUNCA ejecuta operación, solo pide via QUEUE_ORDENES
El resultado lo retorna RAÍZ via QUEUE_RESULTADOS
"""

from abc import ABC, abstractmethod
import logging
import csv
import time
from pathlib import Path
from config import (
    QUEUE_ORDENES,
    FILES,
    obtener_config_estrategia,
    MONTO_OPERACION,
)


class BaseEstrategia(ABC):
    """
    Clase base abstracta para todas las estrategias.
    
    Las estrategias solo EVALÚAN velas y PIDEN operaciones.
    NO ejecutan operaciones (eso es trabajo de RAÍZ).
    """
    
    def __init__(self, nombre):
        """
        Inicializa la estrategia.
        
        Args:
            nombre (str): Identificador único (ej: 'normal', 'conservador')
        """
        self.nombre = nombre
        self.logger = logging.getLogger(f"Estrategia.{nombre}")
        
        # Config de esta estrategia
        self.config = obtener_config_estrategia(nombre)
        
        if not self.config:
            self.logger.error(f"❌ Configuración no encontrada para {nombre}")
            raise ValueError(f"Estrategia desconocida: {nombre}")
        
        # Estado
        self.vela_ultima_id = 0
        self.operaciones_lanzadas = 0
        self.ultimo_heartbeat = time.time()
        
        self.logger.info(f"✅ Estrategia iniciada: {self.config['nombre']}")
    
    # ===== MÉTODOS ABSTRACTOS - DEBEN IMPLEMENTARSE =====
    
    @abstractmethod
    def eval(self, vela):
        """
        Evalúa si una vela cumple los filtros de esta estrategia.
        
        Este es el CORAZÓN de la estrategia. Aquí va toda la lógica
        de decisión: análisis de FC/FV, DIF, retroceso, etc.
        
        Args:
            vela (dict): Diccionario con métricas de la vela:
                {
                    'vela_id': int,
                    'open': float,
                    'close': float,
                    'high': float,
                    'low': float,
                    'fc': float,          # Fuerza compradora
                    'fv': float,          # Fuerza vendedora
                    'dif': float,         # Diferencia (FC - FV)
                    'md': float,          # Máxima diferencia
                    'mr': float,          # Máximo retroceso
                    'retros': int,        # Número de retrocesos
                    ...
                }
        
        Returns:
            dict o None:
                Si vela CUMPLE filtros:
                    {
                        'lado': 'CALL' o 'PUT',
                        'confianza': float (0.0-1.0),  # Qué tan segura estoy
                        'razon': str,  # Por qué evalué así
                    }
                Si vela NO cumple:
                    None
        
        Example:
            def eval(self, vela):
                # Filtro 1: DIF en rango
                if not (30 <= vela['dif'] <= 40):
                    return None
                
                # Filtro 2: MD mínimo
                if vela['md'] < 32:
                    return None
                
                # Decidir lado
                lado = 'CALL' if vela['fc'] > vela['fv'] else 'PUT'
                
                # Calcular confianza (0.0 a 1.0)
                ratio_fc_fv = vela['fc'] / vela['fv'] if vela['fv'] > 0 else 1.0
                confianza = min(ratio_fc_fv, 1.0)
                
                return {
                    'lado': lado,
                    'confianza': confianza,
                    'razon': f'DIF={vela["dif"]:.1f}, ratio_fc/fv={ratio_fc_fv:.2f}',
                }
        """
        pass
    
    @abstractmethod
    def obtener_monto(self, nivel_martingala):
        """
        Calcula el monto a apostar para un nivel de martingala.
        
        Args:
            nivel_martingala (int): Nivel actual (0=base, 1=1º pérdida, etc)
        
        Returns:
            float: Monto a apostar (en USD o moneda de cuenta)
        
        Example:
            def obtener_monto(self, nivel_martingala):
                ladder = [1.0, 2.0, 4.0, 7.0, 15.0, 33.0]
                idx = min(nivel_martingala, len(ladder) - 1)
                return ladder[idx]
        """
        pass
    
    # ===== MÉTODOS HELPER - NO SOBRESCRIBIR =====
    
    def pedir_operacion(self, vela, eval_resultado):
        """
        Pide a RAÍZ que lance una operación.
        
        NUNCA ejecuta directamente, solo pone en QUEUE_ORDENES.
        RAÍZ ejecutará cuando pueda.
        
        Args:
            vela (dict): La vela que generó la señal
            eval_resultado (dict): Resultado de eval()
                {'lado': 'CALL'/'PUT', 'confianza': float, 'razon': str}
        
        Returns:
            str: ID de la operación generada
        """
        
        nivel_martingala = 0  # Siempre empieza en 0 (TODO: obtener de checkpoint)
        monto = self.obtener_monto(nivel_martingala)
        
        operacion_id = f"{self.nombre}_{vela['vela_id']}_{int(time.time()*1000)}"
        
        # Crear orden
        orden = {
            'operacion_id': operacion_id,
            'estrategia': self.nombre,
            'vela_id': vela['vela_id'],
            'lado': eval_resultado['lado'],
            'monto': monto,
            'confianza': eval_resultado.get('confianza', 0.5),
            'razon': eval_resultado.get('razon', 'sin motivo'),
            'timestamp_orden': time.time(),
            'nivel_martingala': nivel_martingala,
        }
        
        # Pedir a RAÍZ
        try:
            QUEUE_ORDENES.put(orden, timeout=1.0)
            
            self.operaciones_lanzadas += 1
            self.logger.info(
                f"✅ ORDEN ENVIADA | ID:{operacion_id} | "
                f"{eval_resultado['lado']} | ${monto:.2f} | "
                f"Confianza:{eval_resultado.get('confianza', 0.5):.2f}"
            )
            
            return operacion_id
        
        except Exception as e:
            self.logger.error(f"❌ Error enviando orden: {e}")
            return None
    
    def habilitada(self):
        """Verifica si la estrategia está habilitada."""
        return self.config.get('habilitada', False)
    
    def nombre_completo(self):
        """Retorna nombre completo de la estrategia."""
        return self.config.get('nombre', self.nombre)
    
    def obtener_filtros_config(self):
        """Retorna los filtros específicos de esta estrategia."""
        return {
            'dif_min': self.config.get('dif_min'),
            'dif_max': self.config.get('dif_max'),
            'retro_min': self.config.get('retro_min'),
            'retro_max': self.config.get('retro_max'),
            'md_min': self.config.get('md_min'),
        }
    
    def obtener_martingala_config(self):
        """Retorna configuración de martingala para esta estrategia."""
        return self.config.get('martingala', {})
    
    def log_heartbeat(self):
        """Log periódico de estado (cada 5 min)."""
        ahora = time.time()
        
        if ahora - self.ultimo_heartbeat > 300:  # 5 min
            self.logger.info(
                f"♥️  HEARTBEAT | Operaciones lanzadas: {self.operaciones_lanzadas} | "
                f"Última vela: {self.vela_ultima_id}"
            )
            self.ultimo_heartbeat = ahora


# ===== REGISTRO DE ESTRATEGIAS =====

ESTRATEGIAS_DISPONIBLES = {}

def registrar_estrategia(nombre, clase):
    """Registra una estrategia en el diccionario global."""
    ESTRATEGIAS_DISPONIBLES[nombre] = clase
    logging.getLogger('Estrategia').info(f"✅ Estrategia registrada: {nombre}")

def obtener_estrategia(nombre):
    """Obtiene clase de estrategia registrada."""
    return ESTRATEGIAS_DISPONIBLES.get(nombre)

def listar_estrategias():
    """Lista todas las estrategias registradas."""
    return list(ESTRATEGIAS_DISPONIBLES.keys())


if __name__ == '__main__':
    print("="*80)
    print("BASE_ESTRATEGIA - Interfaz para todas las estrategias")
    print("="*80)
    print("\nEsta clase NO debe ejecutarse directamente.")
    print("Heredar de ella e implementar eval() y obtener_monto().")
    print("\nEjemplo:")
    print("""
    class MiEstrategia(BaseEstrategia):
        def __init__(self):
            super().__init__('mi_estrategia')
        
        def eval(self, vela):
            # Lógica aquí
            if vela['dif'] > 30:
                return {'lado': 'CALL', 'confianza': 0.8, 'razon': 'DIF alto'}
            return None
        
        def obtener_monto(self, nivel):
            ladder = [1, 2, 4, 7, 15, 33]
            return ladder[min(nivel, len(ladder)-1)]
    """)
    print("="*80)
