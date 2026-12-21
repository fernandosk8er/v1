#!/usr/bin/env python3
"""
ORQUESTADOR_ESTRATEGIAS.PY - Ejecutor de estrategias en paralelo

Responsabilidades:
- Descubrir todas las estrategias en carpeta estrategias/
- Cargar dinámicamente cada una
- Ejecutar cada estrategia en thread separado
- Cada thread lee vela_formacion.csv y evalúa
- Coordinación de estrategias (sin bloqueos entre ellas)

NO ejecuta operaciones (eso es RAÍZ)
NO gestiona resultados (eso es CHECKPOINT)
Solo: Descubre → Carga → Ejecuta en paralelo
"""

import os
import sys
import time
import logging
import threading
import csv
from pathlib import Path
from datetime import datetime

from config import (
    FILES,
    BOT_CONFIG,
    obtener_estrategias_activas,
    crear_directorios,
)


class OrquestadorEstrategias:
    """
    Orquesta la ejecución de múltiples estrategias en paralelo.
    
    Cada estrategia corre en su propio thread, leyendo vela_formacion.csv
    y evaluando independientemente.
    """
    
    def __init__(self):
        """Inicializa orquestador."""
        
        self.logger = logging.getLogger('Orquestador')
        
        # Setup logging
        self._setup_logging()
        
        # Estado
        self.estrategias = {}  # {nombre: instancia}
        self.threads = {}      # {nombre: thread}
        self.activas = True
        
        # Métricas
        self.evaluaciones_totales = 0
        self.ordenes_totales = 0
        self.ultimo_heartbeat = time.time()
        
        self.logger.info("="*80)
        self.logger.info("🚀 ORQUESTADOR DE ESTRATEGIAS INICIADO")
        self.logger.info("="*80)
    
    def _setup_logging(self):
        """Configura logging para orquestador."""
        
        # Crear directorio logs si no existe
        log_dir = Path(FILES['log']).parent
        log_dir.mkdir(exist_ok=True, parents=True)
        
        # Handler para archivo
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
        
        # Handler para consola
        handler_consola = logging.StreamHandler(sys.stdout)
        handler_consola.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        # Agregar handlers
        logging.getLogger('Orquestador').addHandler(handler_archivo)
        logging.getLogger('Orquestador').addHandler(handler_consola)
        logging.getLogger('Orquestador').setLevel(logging.INFO)
    
    def descubrir_estrategias(self):
        """
        Descubre y carga todas las estrategias disponibles.
        
        Busca:
        1. Archivos estrategia_*.py en carpeta estrategias/
        2. Importa dinámicamente
        3. Busca clases que hereden de BaseEstrategia
        4. Las instancia
        """
        
        self.logger.info("🔍 Descubriendo estrategias...")
        
        carpeta_estrategias = Path(__file__).parent / 'estrategias'
        
        if not carpeta_estrategias.exists():
            self.logger.error(f"❌ Carpeta no encontrada: {carpeta_estrategias}")
            return False
        
        archivos = sorted(carpeta_estrategias.glob('estrategia_*.py'))
        
        if not archivos:
            self.logger.warning("⚠️  No se encontraron estrategias (busca estrategia_*.py)")
            return False
        
        estrategias_cargadas = 0
        
        for archivo in archivos:
            nombre_archivo = archivo.stem
            nombre_modulo = f"estrategias.{nombre_archivo}"
            
            try:
                # Importar módulo dinámicamente
                modulo = __import__(nombre_modulo, fromlist=[nombre_archivo])
                
                # Buscar clases que hereden de BaseEstrategia
                for atributo_nombre in dir(modulo):
                    if atributo_nombre.startswith('Estrategia'):
                        atributo = getattr(modulo, atributo_nombre)
                        
                        # Verificar que sea clase
                        if not isinstance(atributo, type):
                            continue
                        
                        # Verificar que sea de este módulo
                        if atributo.__module__ != nombre_modulo:
                            continue
                        
                        try:
                            # Instanciar estrategia
                            instancia = atributo()
                            nombre_estrategia = instancia.nombre
                            
                            # Verificar que esté habilitada
                            if not instancia.habilitada():
                                self.logger.warning(
                                    f"  ⚠️  {nombre_estrategia} deshabilitada en config"
                                )
                                continue
                            
                            # Guardar
                            self.estrategias[nombre_estrategia] = instancia
                            
                            self.logger.info(
                                f"  ✅ {nombre_estrategia:<20} → {archivo.name}"
                            )
                            estrategias_cargadas += 1
                        
                        except Exception as e:
                            self.logger.error(
                                f"  ❌ Error instanciando {atributo_nombre}: {e}"
                            )
            
            except ImportError as e:
                self.logger.error(f"  ❌ Error importando {nombre_archivo}: {e}")
            except Exception as e:
                self.logger.error(f"  ❌ Error cargando {nombre_archivo}: {e}")
        
        self.logger.info(f"✅ Cargadas {estrategias_cargadas} estrategias")
        
        return estrategias_cargadas > 0
    
    def ejecutar_estrategias(self):
        """
        Inicia thread para cada estrategia.
        Cada thread evalúa vela_formacion.csv independientemente.
        """
        
        if not self.estrategias:
            self.logger.error("❌ No hay estrategias para ejecutar")
            return False
        
        self.logger.info("🚀 Iniciando threads de estrategias...")
        
        for nombre, estrategia in self.estrategias.items():
            thread = threading.Thread(
                target=self._loop_estrategia,
                args=(nombre, estrategia),
                daemon=True,
                name=f'Estrategia-{nombre}'
            )
            thread.start()
            self.threads[nombre] = thread
            
            self.logger.info(f"  ✅ Thread iniciado: {nombre}")
        
        self.logger.info(f"✅ {len(self.threads)} threads en ejecución")
        
        return True
    
    def _loop_estrategia(self, nombre, estrategia):
        """
        Loop independiente de una estrategia.
        
        Cada estrategia:
        1. Lee vela_formacion.csv
        2. Extrae última vela
        3. Evalúa con eval()
        4. Si cumple: pide operación via QUEUE
        5. Repite cada N segundos
        """
        
        logger = logging.getLogger(f'Estrategia.{nombre}')
        ultima_vela_id = 0
        intervalo_evaluacion = BOT_CONFIG.get('intervalo_evaluacion', 5)
        
        logger.info(f"🎯 Loop iniciado | Intervalo: {intervalo_evaluacion}s")
        
        while self.activas:
            try:
                # Leer vela_formacion.csv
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
                
                time.sleep(intervalo_evaluacion)
            
            except Exception as e:
                logger.error(f"❌ Error en loop: {e}")
                time.sleep(intervalo_evaluacion)
    
    def _leer_vela_formacion(self):
        """
        Lee última vela de vela_formacion.csv.
        
        Returns:
            dict con métricas de vela, o None si error/vacío
        """
        
        try:
            ruta = Path(FILES['vela_formacion'])
            
            if not ruta.exists():
                return None
            
            # Leer última línea (última vela)
            with open(ruta, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                rows = list(reader)
                if not rows:
                    return None
                
                ultima_fila = rows[-1]
                
                # Convertir tipos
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
        """Log periódico de estado (cada 5 min)."""
        
        ahora = time.time()
        
        if ahora - self.ultimo_heartbeat > 300:  # 5 min
            self.logger.info(
                f"♥️  HEARTBEAT | Estrategias: {len(self.estrategias)} | "
                f"Evaluaciones: {self.evaluaciones_totales} | "
                f"Órdenes: {self.ordenes_totales}"
            )
            self.ultimo_heartbeat = ahora
    
    def iniciar(self):
        """Inicia orquestador completo."""
        
        # Crear directorios
        crear_directorios()
        
        # Descubrir estrategias
        if not self.descubrir_estrategias():
            self.logger.error("❌ No se pudieron cargar estrategias")
            return False
        
        # Ejecutar
        if not self.ejecutar_estrategias():
            self.logger.error("❌ No se pudieron iniciar threads")
            return False
        
        self.logger.info("✅ ORQUESTADOR LISTO")
        
        return True
    
    def detener(self):
        """Detiene orquestador."""
        
        self.logger.info("🛑 Deteniendo orquestador...")
        self.activas = False
        
        # Esperar threads
        for nombre, thread in self.threads.items():
            thread.join(timeout=5)
            self.logger.info(f"  ✅ Thread {nombre} detenido")
        
        self.logger.info("✅ Orquestador detenido")
    
    def status(self):
        """Retorna estado actual."""
        
        return {
            'activas': self.activas,
            'estrategias_cargadas': len(self.estrategias),
            'threads_activos': len([t for t in self.threads.values() if t.is_alive()]),
            'evaluaciones_totales': self.evaluaciones_totales,
            'ordenes_totales': self.ordenes_totales,
            'estrategias': {
                nombre: {
                    'habilitada': estrategia.habilitada(),
                    'operaciones_lanzadas': estrategia.operaciones_lanzadas,
                }
                for nombre, estrategia in self.estrategias.items()
            }
        }


def main():
    """Punto de entrada."""
    
    orquestador = OrquestadorEstrategias()
    
    try:
        # Iniciar
        if not orquestador.iniciar():
            sys.exit(1)
        
        # Loop principal
        print("\n✅ Orquestador en marcha. Presiona Ctrl+C para detener.\n")
        
        while True:
            orquestador.heartbeat()
            time.sleep(10)
    
    except KeyboardInterrupt:
        print("\n\n🛑 Deteniendo...")
        orquestador.detener()
    except Exception as e:
        print(f"❌ Error: {e}")
        orquestador.detener()
        sys.exit(1)


if __name__ == '__main__':
    main()
