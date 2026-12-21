#!/usr/bin/env python3
"""
MAIN.PY - Punto de entrada del bot modular

Inicia los tres componentes principales:
1. RAÍZ - Conexión IQ Option + captura ticks + listener de órdenes
2. ORQUESTADOR - Ejecuta estrategias en paralelo
3. CHECKPOINT - Hub central de operaciones

Arquitectura:
  RAÍZ (capturador + ejecutor)
    ├─ Captura ticks → vela_formacion.csv
    └─ Thread listener → ejecuta órdenes de QUEUE_ORDENES
       
  ORQUESTADOR (estrategias paralelas)
    ├─ Lee vela_formacion.csv
    └─ Evalúa y pide operaciones → QUEUE_ORDENES
       
  CHECKPOINT (hub de operaciones)
    ├─ Escucha QUEUE_RESULTADOS
    └─ Registra operaciones + actualiza balance
"""

import sys
import time
import logging
import threading
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

from config import crear_directorios, validar_configuracion
from raiz import RaizBot
from orquestador_estrategias_v2 import OrquestadorEstrategias
from checkpoint import Checkpoint, PanelCheckpoint


class BotModular:
    """Orquestador principal del bot."""
    
    def __init__(self):
        """Inicializa bot."""
        
        self.logger = logging.getLogger('BotModular')
        
        # Setup logging
        self._setup_logging()
        
        # Componentes
        self.raiz = None
        self.orquestador = None
        self.checkpoint = None
        self.panel = None
        
        # Threads
        self.thread_raiz = None
        self.thread_orquestador = None
        self.thread_checkpoint = None
        
        # Estado
        self.activo = True
        
        self.logger.info("="*80)
        self.logger.info("🤖 BOT MODULAR - INICIALIZANDO")
        self.logger.info("="*80)
    
    def _setup_logging(self):
        """Configura logging global."""
        
        log_dir = Path('logs')
        log_dir.mkdir(exist_ok=True, parents=True)
        
        # Handler para archivo (UTF-8)
        handler_archivo = logging.FileHandler(
            log_dir / 'main.log',
            encoding='utf-8'
        )
        handler_archivo.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        # Handler para consola (UTF-8 para Windows)
        # En Windows, especificar encoding=utf-8 evita UnicodeEncodeError
        handler_consola = logging.StreamHandler(sys.stdout)
        handler_consola.stream.reconfigure(encoding='utf-8')  # Fuerza UTF-8
        handler_consola.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        logging.getLogger('BotModular').addHandler(handler_archivo)
        logging.getLogger('BotModular').addHandler(handler_consola)
        logging.getLogger('BotModular').setLevel(logging.INFO)
    
    def inicializar(self):
        """Inicializa todos los componentes."""
        
        self.logger.info("\n📋 PASO 1: Validar configuración")
        
        # Validar config
        crear_directorios()
        errores = validar_configuracion()
        
        if errores:
            self.logger.error("❌ Errores de configuración:")
            for error in errores:
                self.logger.error(f"  {error}")
            return False
        
        self.logger.info("✅ Configuración OK\n")
        
        # Inicializar RAÍZ
        self.logger.info("📋 PASO 2: Inicializar RAÍZ (IQ Option)")
        
        try:
            self.raiz = RaizBot()
            self.logger.info("✅ RAÍZ inicializado\n")
        except Exception as e:
            self.logger.error(f"❌ Error inicializando RAÍZ: {e}")
            return False
        
        # Inicializar ORQUESTADOR
        self.logger.info("📋 PASO 3: Inicializar ORQUESTADOR (Estrategias)")
        
        try:
            self.orquestador = OrquestadorEstrategias()
            if not self.orquestador.iniciar():
                self.logger.error("❌ Error inicializando ORQUESTADOR")
                return False
            self.logger.info("✅ ORQUESTADOR inicializado\n")
        except Exception as e:
            self.logger.error(f"❌ Error inicializando ORQUESTADOR: {e}")
            return False
        
        # Inicializar CHECKPOINT
        self.logger.info("📋 PASO 4: Inicializar CHECKPOINT (Hub de Operaciones)")
        
        try:
            self.checkpoint = Checkpoint(saldo_inicial=500.0)
            if not self.checkpoint.iniciar():
                self.logger.error("❌ Error inicializando CHECKPOINT")
                return False
            
            self.panel = PanelCheckpoint(self.checkpoint)
            
            self.logger.info("✅ CHECKPOINT inicializado\n")
        except Exception as e:
            self.logger.error(f"❌ Error inicializando CHECKPOINT: {e}")
            return False
        
        return True
    
    def iniciar(self):
        """Inicia bot completo."""
        
        if not self.inicializar():
            self.logger.error("❌ No se pudo inicializar bot")
            return False
        
        self.logger.info("\n"+"="*80)
        self.logger.info("🚀 INICIANDO BOT MODULAR")
        self.logger.info("="*80 + "\n")
        
        # Iniciar thread RAÍZ
        self.logger.info("▶️  Iniciando RAÍZ...")
        self.thread_raiz = threading.Thread(
            target=self._run_raiz,
            daemon=True,
            name='Thread-Raiz'
        )
        self.thread_raiz.start()
        time.sleep(2)  # Esperar a que RAÍZ se conecte
        
        # Iniciar thread ORQUESTADOR (ya está inicializado)
        self.logger.info("▶️  Iniciando ORQUESTADOR...")
        # El orquestador ya tiene sus threads internos
        
        # Iniciar thread CHECKPOINT
        self.logger.info("▶️  Iniciando CHECKPOINT...")
        # El checkpoint ya está escuchando
        
        self.logger.info("\n" + "="*80)
        self.logger.info("✅ BOT MODULAR EN MARCHA")
        self.logger.info("="*80)
        self.logger.info("\n📊 Arquitectura:")
        self.logger.info("  RAÍZ → captura ticks + ejecuta órdenes")
        self.logger.info("  ORQUESTADOR → estrategias en paralelo")
        self.logger.info("  CHECKPOINT → registra operaciones + balance")
        self.logger.info("\n🎯 Presiona Ctrl+C para detener\n")
        
        return True
    
    def _run_raiz(self):
        """Ejecuta RAÍZ en thread."""
        
        try:
            self.raiz.capturar_ticks()
        except KeyboardInterrupt:
            self.logger.info("RAÍZ detenido")
        except Exception as e:
            self.logger.error(f"❌ Error en RAÍZ: {e}")
    
    def loop_principal(self):
        """Loop principal del bot."""
        
        while self.activo:
            try:
                # Heartbeat cada 30s
                time.sleep(30)
                
                # Mostrar estado
                if self.panel:
                    self.panel.mostrar_estado()
                
                # Verificar threads
                if self.thread_raiz and not self.thread_raiz.is_alive():
                    self.logger.error("❌ RAÍZ crashed")
                    self.activo = False
                
                # Validar que orquestador está activo
                if self.orquestador and not self.orquestador.activas:
                    self.logger.error("❌ ORQUESTADOR crashed")
                    self.activo = False
            
            except KeyboardInterrupt:
                break
            except Exception as e:
                self.logger.error(f"❌ Error en loop principal: {e}")
    
    def detener(self):
        """Detiene bot completo."""
        
        self.logger.info("\n" + "="*80)
        self.logger.info("🛑 DETENIENDO BOT MODULAR")
        self.logger.info("="*80 + "\n")
        
        self.activo = False
        
        # Detener componentes
        if self.orquestador:
            self.logger.info("▶️  Deteniendo ORQUESTADOR...")
            self.orquestador.detener()
        
        if self.checkpoint:
            self.logger.info("▶️  Deteniendo CHECKPOINT...")
            self.checkpoint.detener()
        
        if self.raiz:
            self.logger.info("▶️  Deteniendo RAÍZ...")
            # RAÍZ usa daemon thread, se detiene con el programa
        
        self.logger.info("\n✅ BOT DETENIDO")
        
        # Mostrar resumen final
        if self.checkpoint:
            status = self.checkpoint.status()
            self.logger.info("\n" + "="*80)
            self.logger.info("📊 RESUMEN FINAL")
            self.logger.info("="*80)
            self.logger.info(f"Saldo final: ${status['saldo_actual']:.2f}")
            self.logger.info(f"Ganancia neta: ${status['ganancia_neta']:+.2f}")
            self.logger.info(f"Operaciones: {status['operaciones_totales']}")
            self.logger.info(f"Win Rate: {status['win_rate']:.2f}%")
            self.logger.info("="*80 + "\n")
    
    def run(self):
        """Ejecuta bot completo."""
        
        try:
            # Iniciar
            if not self.iniciar():
                sys.exit(1)
            
            # Loop principal
            self.loop_principal()
        
        except KeyboardInterrupt:
            print("\n")
        except Exception as e:
            self.logger.error(f"❌ Error fatal: {e}")
        finally:
            self.detener()


def main():
    """Punto de entrada."""
    
    bot = BotModular()
    bot.run()


if __name__ == '__main__':
    main()
