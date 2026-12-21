#!/usr/bin/env python3
"""
CHECKPOINT.PY - Hub central de operaciones

Responsabilidades:
- Escucha QUEUE_RESULTADOS (operaciones ejecutadas)
- Consulta martingala.py para nivel siguiente
- Registra operaciones en operaciones.csv
- Actualiza balance.json
- Gestiona estado de estrategias
- [FUTURO] Panel/Dashboard

Estructura base lista para extensión:
- Métodos skeleton con TODO para agregar funcionalidad
- Logging detallado
- Thread-safe
"""

import os
import sys
import time
import logging
import json
import csv
import queue
import threading
from pathlib import Path
from datetime import datetime

from config import (
    FILES,
    QUEUE_RESULTADOS,
    MONTO_OPERACION,
    PAYOUT,
    BOT_CONFIG,
    crear_directorios,
)
from martingala import GestorMartingala


class Checkpoint:
    """
    Hub central que procesa todas las operaciones ejecutadas.
    
    Flujo:
    1. RAÍZ ejecuta operación → QUEUE_RESULTADOS
    2. CHECKPOINT escucha → Procesa resultado
    3. Consulta MARTINGALA → Calcula próximo nivel
    4. Registra en OPERACIONES.CSV
    5. Actualiza BALANCE.JSON
    """
    
    def __init__(self, saldo_inicial=500.0):
        """Inicializa checkpoint."""
        
        self.logger = logging.getLogger('Checkpoint')
        
        # Setup logging
        self._setup_logging()
        
        # Estado
        self.saldo_inicial = saldo_inicial
        self.saldo_actual = saldo_inicial
        self.activo = True
        
        # Contadores
        self.operaciones_procesadas = 0
        self.ganadas = 0
        self.perdidas = 0
        self.ultimo_heartbeat = time.time()
        
        # Martingala por estrategia
        self.martingalas = {}  # {estrategia: GestorMartingala}
        
        # Datos
        self._inicializar_archivos()
        
        self.logger.info("="*80)
        self.logger.info("🎯 CHECKPOINT INICIADO")
        self.logger.info("="*80)
        self.logger.info(f"Saldo inicial: ${self.saldo_inicial:.2f}")
    
    def _setup_logging(self):
        """Configura logging para checkpoint."""
        
        log_dir = Path(FILES['log']).parent
        log_dir.mkdir(exist_ok=True, parents=True)
        
        handler_archivo = logging.FileHandler(
            log_dir / 'checkpoint.log',
            encoding='utf-8'
        )
        handler_archivo.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        handler_consola = logging.StreamHandler(sys.stdout)
        handler_consola.setFormatter(
            logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        )
        
        logging.getLogger('Checkpoint').addHandler(handler_archivo)
        logging.getLogger('Checkpoint').addHandler(handler_consola)
        logging.getLogger('Checkpoint').setLevel(logging.INFO)
    
    def _inicializar_archivos(self):
        """Inicializa archivos de datos."""
        
        crear_directorios()
        
        # Inicializar CSV de operaciones
        self._inicializar_csv_operaciones()
        
        # Inicializar JSON de balance
        self._inicializar_json_balance()
    
    def _inicializar_csv_operaciones(self):
        """Crea/inicializa operaciones.csv."""
        
        try:
            ruta = Path(FILES['operaciones'])
            ruta.parent.mkdir(exist_ok=True, parents=True)
            
            if not ruta.exists():
                with open(ruta, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=[
                        'timestamp',
                        'operacion_id',
                        'estrategia',
                        'vela_id',
                        'lado',
                        'monto',
                        'confianza',
                        'nivel_martingala',
                        'resultado',
                        'saldo_antes',
                        'saldo_despues',
                        'ganancia_operacion',
                    ])
                    writer.writeheader()
                
                self.logger.info(f"✅ CSV creado: {ruta.name}")
        
        except Exception as e:
            self.logger.error(f"❌ Error inicializando CSV: {e}")
    
    def _inicializar_json_balance(self):
        """Crea/inicializa balance.json."""
        
        try:
            ruta = Path(FILES['balance'])
            ruta.parent.mkdir(exist_ok=True, parents=True)
            
            if not ruta.exists():
                estado = {
                    'timestamp_inicio': datetime.now().isoformat(),
                    'saldo_inicial': self.saldo_inicial,
                    'saldo_actual': self.saldo_actual,
                    'operaciones_totales': 0,
                    'ganadas': 0,
                    'perdidas': 0,
                    'win_rate': 0.0,
                    'ganancia_neta': 0.0,
                    'roi': 0.0,
                }
                
                with open(ruta, 'w', encoding='utf-8') as f:
                    json.dump(estado, f, indent=2)
                
                self.logger.info(f"✅ JSON creado: {ruta.name}")
        
        except Exception as e:
            self.logger.error(f"❌ Error inicializando JSON: {e}")
    
    def procesar_resultados(self):
        """
        Loop independiente que escucha QUEUE_RESULTADOS.
        Se ejecuta en thread separado.
        """
        
        self.logger.info("🎧 Escuchador de resultados iniciado")
        
        while self.activo:
            try:
                # Esperar resultado con timeout
                resultado = QUEUE_RESULTADOS.get(timeout=5)
                
                if resultado is None:
                    break
                
                # Procesar
                self._procesar_resultado(resultado)
            
            except queue.Empty:
                # Timeout normal, continuar
                pass
            except Exception as e:
                self.logger.error(f"❌ Error procesando resultado: {e}")
    
    def _procesar_resultado(self, resultado):
        """
        Procesa un resultado de operación.
        
        resultado = {
            'operacion_id': str,
            'estado': 'lanzada' / 'fallo' / 'error',
            'timestamp': float,
            'monto': float,
            'estrategia': str,
            'lado': 'CALL' / 'PUT',
            'razon': str (opcional),
        }
        
        TODO: Agregar procesamiento real
        """
        
        operacion_id = resultado.get('operacion_id')
        estado = resultado.get('estado')
        estrategia = resultado.get('estrategia')
        monto = resultado.get('monto', MONTO_OPERACION)
        
        self.logger.info(
            f"📊 OPERACIÓN | ID:{operacion_id} | "
            f"Estrategia:{estrategia} | Estado:{estado} | Monto:${monto:.2f}"
        )
        
        # TODO: Implementar lógica real de procesamiento
        # - Consultar martingala para próximo nivel
        # - Registrar en CSV
        # - Actualizar balance
        # - Notificar a estrategia (si needed)
        
        self.operaciones_procesadas += 1
    
    def registrar_operacion(self, operacion_id, estrategia, vela_id, lado, 
                           monto, confianza, nivel_martingala, resultado):
        """
        Registra operación en operaciones.csv.
        
        Args:
            operacion_id: ID único de operación
            estrategia: Nombre de estrategia que la generó
            vela_id: ID de vela
            lado: 'CALL' o 'PUT'
            monto: Monto apostado
            confianza: Confianza (0-1)
            nivel_martingala: Nivel actual (0, 1, 2, ...)
            resultado: 'GANA' o 'PIERDE'
        
        TODO: Implementar y llamar desde _procesar_resultado
        """
        
        try:
            ruta = Path(FILES['operaciones'])
            
            ganancia = monto * PAYOUT if resultado == 'GANA' else -monto
            saldo_antes = self.saldo_actual
            saldo_despues = saldo_antes + ganancia
            
            with open(ruta, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'timestamp',
                    'operacion_id',
                    'estrategia',
                    'vela_id',
                    'lado',
                    'monto',
                    'confianza',
                    'nivel_martingala',
                    'resultado',
                    'saldo_antes',
                    'saldo_despues',
                    'ganancia_operacion',
                ])
                
                writer.writerow({
                    'timestamp': datetime.now().isoformat(),
                    'operacion_id': operacion_id,
                    'estrategia': estrategia,
                    'vela_id': vela_id,
                    'lado': lado,
                    'monto': f"{monto:.2f}",
                    'confianza': f"{confianza:.2f}",
                    'nivel_martingala': nivel_martingala,
                    'resultado': resultado,
                    'saldo_antes': f"{saldo_antes:.2f}",
                    'saldo_despues': f"{saldo_despues:.2f}",
                    'ganancia_operacion': f"{ganancia:.2f}",
                })
            
            # Actualizar saldo y contadores
            self.saldo_actual = saldo_despues
            
            if resultado == 'GANA':
                self.ganadas += 1
            else:
                self.perdidas += 1
            
            self.logger.info(
                f"✅ REGISTRADA | {operacion_id} | {resultado} | "
                f"${ganancia:+.2f} | Balance:${self.saldo_actual:.2f}"
            )
        
        except Exception as e:
            self.logger.error(f"❌ Error registrando operación: {e}")
    
    def actualizar_balance(self):
        """
        Actualiza balance.json con estado actual.
        
        TODO: Llamar periódicamente (cada N segundos)
        """
        
        try:
            ruta = Path(FILES['balance'])
            
            total_ops = self.ganadas + self.perdidas
            wr = (self.ganadas / total_ops * 100) if total_ops > 0 else 0
            ganancia_neta = self.saldo_actual - self.saldo_inicial
            roi = (ganancia_neta / self.saldo_inicial * 100) if self.saldo_inicial > 0 else 0
            
            estado = {
                'timestamp_actualizacion': datetime.now().isoformat(),
                'saldo_inicial': self.saldo_inicial,
                'saldo_actual': self.saldo_actual,
                'operaciones_totales': total_ops,
                'ganadas': self.ganadas,
                'perdidas': self.perdidas,
                'win_rate': wr,
                'ganancia_neta': ganancia_neta,
                'roi': roi,
            }
            
            with open(ruta, 'w', encoding='utf-8') as f:
                json.dump(estado, f, indent=2)
        
        except Exception as e:
            self.logger.error(f"❌ Error actualizando balance: {e}")
    
    def obtener_martingala(self, estrategia):
        """
        Obtiene o crea gestor de martingala para estrategia.
        
        Args:
            estrategia: Nombre de la estrategia
        
        Returns:
            GestorMartingala para esa estrategia
        
        TODO: Listar desde config.py
        """
        
        if estrategia not in self.martingalas:
            self.martingalas[estrategia] = GestorMartingala(estrategia)
        
        return self.martingalas[estrategia]
    
    def heartbeat(self):
        """Log periódico de estado (cada 5 min)."""
        
        ahora = time.time()
        
        if ahora - self.ultimo_heartbeat > 300:
            self.logger.info(
                f"♥️  HEARTBEAT | Operaciones: {self.operaciones_procesadas} | "
                f"Ganadas: {self.ganadas} | Perdidas: {self.perdidas} | "
                f"Balance: ${self.saldo_actual:.2f}"
            )
            self.ultimo_heartbeat = ahora
    
    def iniciar(self):
        """Inicia checkpoint."""
        
        # Inicializar archivos
        self._inicializar_archivos()
        
        # Iniciar thread escuchador
        thread = threading.Thread(
            target=self.procesar_resultados,
            daemon=True,
            name='Checkpoint-Listener'
        )
        thread.start()
        
        self.logger.info("✅ CHECKPOINT LISTO")
        
        return True
    
    def detener(self):
        """Detiene checkpoint."""
        
        self.logger.info("🛑 Deteniendo checkpoint...")
        self.activo = False
        
        # Actualizar balance final
        self.actualizar_balance()
        
        self.logger.info("✅ Checkpoint detenido")
    
    def status(self):
        """Retorna estado actual."""
        
        total_ops = self.ganadas + self.perdidas
        wr = (self.ganadas / total_ops * 100) if total_ops > 0 else 0
        ganancia_neta = self.saldo_actual - self.saldo_inicial
        
        return {
            'activo': self.activo,
            'saldo_inicial': self.saldo_inicial,
            'saldo_actual': self.saldo_actual,
            'ganancia_neta': ganancia_neta,
            'operaciones_totales': total_ops,
            'ganadas': self.ganadas,
            'perdidas': self.perdidas,
            'win_rate': wr,
            'operaciones_procesadas': self.operaciones_procesadas,
        }


# ===== PANEL/DASHBOARD (BASE PARA FUTURO) =====

class PanelCheckpoint:
    """
    Panel de control para monitoreo en tiempo real.
    
    TODO: Implementar
    - Web UI (Flask/Django)
    - Gráficos en vivo
    - Alertas
    - Control manual
    """
    
    def __init__(self, checkpoint):
        """Inicializa panel."""
        self.checkpoint = checkpoint
        self.logger = logging.getLogger('Panel')
    
    def mostrar_estado(self):
        """Muestra estado actual en consola."""
        
        status = self.checkpoint.status()
        
        print("\n" + "="*80)
        print("📊 ESTADO CHECKPOINT")
        print("="*80)
        print(f"Saldo: ${status['saldo_actual']:.2f} (Inicial: ${status['saldo_inicial']:.2f})")
        print(f"Ganancia: ${status['ganancia_neta']:+.2f}")
        print(f"Operaciones: {status['operaciones_totales']} | "
              f"Ganadas: {status['ganadas']} | "
              f"Perdidas: {status['perdidas']}")
        print(f"Win Rate: {status['win_rate']:.2f}%")
        print("="*80 + "\n")
    
    # TODO: Agregar métodos web UI


def main():
    """Punto de entrada."""
    
    checkpoint = Checkpoint(saldo_inicial=500.0)
    panel = PanelCheckpoint(checkpoint)
    
    try:
        # Iniciar
        if not checkpoint.iniciar():
            sys.exit(1)
        
        # Loop principal
        print("\n✅ Checkpoint en marcha. Presiona Ctrl+C para detener.\n")
        
        while True:
            checkpoint.heartbeat()
            checkpoint.actualizar_balance()
            
            # Mostrar estado cada 30s
            time.sleep(30)
            panel.mostrar_estado()
    
    except KeyboardInterrupt:
        print("\n\n🛑 Deteniendo...")
        checkpoint.detener()
    except Exception as e:
        print(f"❌ Error: {e}")
        checkpoint.detener()
        sys.exit(1)


if __name__ == '__main__':
    main()
