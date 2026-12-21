#!/usr/bin/env python3
"""
ORQUESTADOR_ESTRATEGIAS_V2.PY - Versión simple y robusta

SIN import dinámico, SIN __import__(), SIN magia.

Simplemente:
1. Importa estrategias desde estrategias/ (que __init__.py carga)
2. Ejecuta cada una en su propio thread
3. Listo.

Mucho más fácil de debuggear.
"""

import sys
import time
import logging
import threading
import csv
from pathlib import Path

from config import (
    FILES,
    BOT_CONFIG,
    crear_directorios,
)

# Importar estrategias del paquete estrategias
import estrategias


class OrquestadorEstrategias:
    """
    Orquesta ejecución de estrategias en paralelo.
    
    Muy simple:
    - Obtiene lista de estrategias de estrategias/__init__.py
    - Inicia thread para cada una
    - Cada thread lee vela y evalúa
    """
    
    def __init__(self):
        """Inicializa orquestador."""
        
        self.logger = logging.getLogger('Orquestador')
        
        # Setup logging
        self._setup_logging()
        
        # Estado
        self.estrategias = []
        self.threads = {}
        self.activas = True
        
        # Métricas
        self.evaluaciones_totales = 0
        self.ordenes_totales = 0
        self.ultimo_heartbeat = time.time()
        
        self.logger.info("="*80)
        self.logger.info("ORQUESTADOR DE ESTRATEGIAS INICIADO")
        self.logger.info("="*80)
    
    def _setup_logging(self):
        """Configura logging."""
        
        log_dir = Path(FILES['log']).parent
        log_dir.mkdir(exist_ok=True, parents=True)
        
        handler_archivo = logging.FileHandler(
            log_dir / 'orquestador.log',
            encoding='utf-8'
        )
        handler_archivo.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        handler_consola = logging.StreamHandler(sys.stdout)
        try:
            handler_consola.stream.reconfigure(encoding='utf-8')
        except:
            pass
        handler_consola.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        logging.getLogger('Orquestador').addHandler(handler_archivo)
        logging.getLogger('Orquestador').addHandler(handler_consola)
        logging.getLogger('Orquestador').setLevel(logging.INFO)
    
    def cargar_estrategias(self):
        """
        Carga estrategias del paquete estrategias.
        
        Muy simple: solo obtiene la lista que __init__.py preparó.
        """
        
        self.logger.info("Cargando estrategias...")
        
        # Obtener estrategias que __init__.py cargó
        self.estrategias = estrategias.obtener_estrategias()
        
        if not self.estrategias:
            self.logger.error("ERROR: No se cargaron estrategias")
            if estrategias.hay_errores():
                for error in estrategias.obtener_errores():
                    self.logger.error(f"  - {error}")
            return False
        
        self.logger.info(f"Cargadas {len(self.estrategias)} estrategias:")
        for est in self.estrategias:
            self.logger.info(f"  + {est.nombre}")
        
        return True
    
    def ejecutar_estrategias(self):
        """Inicia thread para cada estrategia."""
        
        if not self.estrategias:
            self.logger.error("ERROR: No hay estrategias para ejecutar")
            return False
        
        self.logger.info(f"Iniciando {len(self.estrategias)} threads...")
        
        for est in self.estrategias:
            thread = threading.Thread(
                target=self._loop_estrategia,
                args=(est,),
                daemon=True,
                name=f'Estrategia-{est.nombre}'
            )
            thread.start()
            self.threads[est.nombre] = thread
            self.logger.info(f"  + Thread iniciado: {est.nombre}")
        
        return True
    
    def _loop_estrategia(self, estrategia):
        """Loop de una estrategia individual."""
        
        logger = logging.getLogger(f'Est.{estrategia.nombre}')
        ultima_vela_id = 0
        intervalo = BOT_CONFIG.get('intervalo_evaluacion', 5)
        
        logger.info(f"Loop iniciado (intervalo: {intervalo}s)")
        
        while self.activas:
            try:
                # Leer vela
                vela = self._leer_vela_formacion()
                
                if not vela:
                    time.sleep(1)
                    continue
                
                vela_id = vela.get('vela_id')
                
                # Evaluar solo si es vela nueva
                if vela_id != ultima_vela_id:
                    ultima_vela_id = vela_id
                    
                    # Evaluar
                    resultado = estrategia.eval(vela)
                    
                    if resultado:
                        # Pedir operación
                        operacion_id = estrategia.pedir_operacion(vela, resultado)
                        if operacion_id:
                            self.ordenes_totales += 1
                    
                    self.evaluaciones_totales += 1
                    estrategia.log_heartbeat()
                
                time.sleep(intervalo)
            
            except Exception as e:
                logger.error(f"Error en loop: {e}")
                time.sleep(intervalo)
    
    def _leer_vela_formacion(self):
        """Lee última vela de vela_formacion.csv."""
        
        try:
            ruta = Path(FILES['vela_formacion'])
            
            if not ruta.exists():
                return None
            
            with open(ruta, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                
                if not rows:
                    return None
                
                ultima_fila = rows[-1]
                
                vela = {
                    'vela_id': int(ultima_fila.get('vela_id', 0)),
                    'open': float(ultima_fila.get('open', 0)),
                    'close': float(ultima_fila.get('close', 0)),
                    'high': float(ultima_fila.get('high', 0)),
                    'low': float(ultima_fila.get('low', 0)),
                    'fc': float(ultima_fila.get('fc', 0)),
                    'fv': float(ultima_fila.get('fv', 0)),
                    'md': float(ultima_fila.get('md', 0)),
                    'mr': float(ultima_fila.get('mr', 0)),
                    'dif': float(ultima_fila.get('dif', 0)),
                    'retros': int(ultima_fila.get('retros', 0)),
                }
                
                return vela
        
        except Exception:
            return None
    
    def heartbeat(self):
        """Log periódico."""
        
        ahora = time.time()
        
        if ahora - self.ultimo_heartbeat > 300:
            self.logger.info(
                f"HEARTBEAT | Evaluaciones: {self.evaluaciones_totales} | "
                f"Ordenes: {self.ordenes_totales}"
            )
            self.ultimo_heartbeat = ahora
    
    def iniciar(self):
        """Inicia orquestador completo."""
        
        crear_directorios()
        
        # Cargar estrategias
        if not self.cargar_estrategias():
            return False
        
        # Ejecutar
        if not self.ejecutar_estrategias():
            return False
        
        self.logger.info("ORQUESTADOR LISTO")
        
        return True
    
    def detener(self):
        """Detiene orquestador."""
        
        self.logger.info("Deteniendo orquestador...")
        self.activas = False
        
        for nombre, thread in self.threads.items():
            thread.join(timeout=5)
        
        self.logger.info("Orquestador detenido")
    
    def status(self):
        """Retorna estado."""
        
        return {
            'activas': self.activas,
            'estrategias_cargadas': len(self.estrategias),
            'threads_activos': len([t for t in self.threads.values() if t.is_alive()]),
            'evaluaciones_totales': self.evaluaciones_totales,
            'ordenes_totales': self.ordenes_totales,
        }


def main():
    """Punto de entrada."""
    
    orquestador = OrquestadorEstrategias()
    
    try:
        if not orquestador.iniciar():
            sys.exit(1)
        
        print("\nOrquestador en marcha. Presiona Ctrl+C para detener.\n")
        
        while True:
            orquestador.heartbeat()
            time.sleep(10)
    
    except KeyboardInterrupt:
        print("\nDeteniendo...")
        orquestador.detener()
    except Exception as e:
        print(f"Error: {e}")
        orquestador.detener()
        sys.exit(1)


if __name__ == '__main__':
    main()
