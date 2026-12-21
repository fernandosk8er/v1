# raiz.py
"""
RAÍZ DEL BOT - Módulo Principal
- Única conexión a IQ Option
- Captura ticks en tiempo real
- Construye velas (60 segundos)
- Escribe vela_formacion.csv
- Registra balance y operaciones
"""

import os
import sys
import time
import logging
import csv
import queue
import threading
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from iqoptionapi.api import IQOptionAPI

from config import (
    FILES, 
    BOT_CONFIG, 
    IQOPTION_CONFIG,
    FILTROS,
    LOGGING_CONFIG,
    QUEUE_ORDENES,
    QUEUE_RESULTADOS,
    MONTO_OPERACION,
    PAYOUT,
)

# ===== CARGAR VARIABLES DE ENTORNO =====
load_dotenv()

# ===== SETUP LOGGING =====
# Crear handlers con encoding UTF-8 para Windows
file_handler = logging.FileHandler(FILES['log'], encoding='utf-8')
console_handler = logging.StreamHandler()
try:
    console_handler.stream.reconfigure(encoding='utf-8')
except:
    pass  # Algunos entornos no soportan reconfigure

logging.basicConfig(
    level=LOGGING_CONFIG['level'],
    format=LOGGING_CONFIG['format'],
    datefmt=LOGGING_CONFIG['date_format'],
    handlers=[
        file_handler,
        console_handler
    ]
)

logger = logging.getLogger(__name__)


class Vela:
    """Representa una vela en construcción"""
    
    def __init__(self, vela_id, timestamp_apertura):
        self.vela_id = vela_id
        self.timestamp_apertura = timestamp_apertura
        self.ticks = []
        self.precios = []
        
        # Métricas
        self.open = None
        self.close = None
        self.high = None
        self.low = None
        self.fc = 0.0  # Fuerza compradora
        self.fv = 0.0  # Fuerza vendedora
        self.md = 0.0  # Máxima diferencia
        self.mr = 0.0  # Máximo retroceso
        self.dif = 0.0  # Diferencia
        self.estado = 'en_formacion'
    
    def agregar_tick(self, precio, timestamp):
        """Agrega tick a la vela"""
        
        self.ticks.append((timestamp, precio))
        self.precios.append(precio)
        
        if self.open is None:
            self.open = precio
        
        self.close = precio
        self.high = max(self.precios)
        self.low = min(self.precios)
    
    def calcular_metricas(self):
        """Calcula FC, FV, DIF, etc."""
        
        if len(self.precios) < 2:
            return
        
        # Resetear
        self.fc = 0.0
        self.fv = 0.0
        prev = self.precios[0]
        
        # Calcular FC/FV
        for precio in self.precios[1:]:
            movimiento = (precio - prev) * 100000  # Convertir a pips
            
            if movimiento > FILTROS['MIN_PIPS']:
                self.fc += abs(movimiento)
            elif movimiento < -FILTROS['MIN_PIPS']:
                self.fv += abs(movimiento)
            
            prev = precio
        
        # MD, MR, DIF
        if self.fc > 0 or self.fv > 0:
            self.md = max(self.fc, self.fv)
            self.mr = abs(self.fc - self.fv)  # Retroceso
            self.dif = abs(self.fc - self.fv)
        
        # Estado
        elapsed = self.precios[-1] - self.precios[0] if len(self.precios) > 0 else 0
        # Estado se establece al finalizar
    
    def completar(self):
        """Marca la vela como completada"""
        self.calcular_metricas()
        self.estado = 'completada'
    
    def to_csv_row(self):
        """Convierte vela a fila para CSV"""
        return {
            'vela_id': self.vela_id,
            'timestamp_apertura': self.timestamp_apertura,
            'timestamp_cierre': self.ticks[-1][0] if self.ticks else self.timestamp_apertura,
            'precio': self.close,
            'open': self.open,
            'close': self.close,
            'high': self.high,
            'low': self.low,
            'fc': round(self.fc, 2),
            'fv': round(self.fv, 2),
            'md': round(self.md, 2),
            'mr': round(self.mr, 2),
            'dif': round(self.dif, 2),
            'estado': self.estado,
            'num_ticks': len(self.ticks),
        }


class RaizBot:
    """
    RAÍZ - Única conectada a IQ Option
    Captura ticks, construye velas, escribe vela_formacion.csv
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Credenciales desde .env
        username = os.getenv('IQOPTION_EMAIL')  # Se usa como username en IQOptionAPI
        password = os.getenv('IQOPTION_PASSWORD')
        
        if not username or not password:
            self.logger.error("Email o password no configurados en .env")
            sys.exit(1)
        
        # Conectar a IQ Option
        # Firma correcta: IQOptionAPI(host, username, password, proxies=None)
        try:
            self.iqapi = IQOptionAPI(
                host='iqoption.com',
                username=username,
                password=password
            )
        except Exception as e:
            self.logger.error(f"Error inicializando IQOptionAPI: {e}")
            sys.exit(1)
        
        self.logger.info("🔗 Conectando a IQ Option...")
        
        if not self.iqapi.connect():
            self.logger.error("❌ No se pudo conectar a IQ Option")
            sys.exit(1)
        
        self.logger.info("✅ Conectado a IQ Option")
        
        # Estado
        self.vela_actual = None
        self.vela_id = 0
        self.timestamp_vela_apertura = None
        self.balance = 0.0
        self.ultima_operacion = None
        
        # Archivos
        self.archivo_vela = FILES['vela_formacion']
        self.archivo_log = FILES['log']
        
        # Inicializar CSV de velas
        self._inicializar_csv_velas()
        
        # Heartbeat
        self.ultimo_heartbeat = time.time()
    
    def _inicializar_csv_velas(self):
        """Crea/inicializa archivo CSV de velas"""
        
        try:
            Path(self.archivo_vela).parent.mkdir(parents=True, exist_ok=True)
            
            # Si existe, añadir; si no, crear con headers
            if not Path(self.archivo_vela).exists():
                with open(self.archivo_vela, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=[
                        'vela_id', 'timestamp_apertura', 'timestamp_cierre',
                        'precio', 'open', 'close', 'high', 'low',
                        'fc', 'fv', 'md', 'mr', 'dif', 'estado', 'num_ticks'
                    ])
                    writer.writeheader()
                
                self.logger.info(f"✅ Archivo CSV creado: {self.archivo_vela}")
        
        except Exception as e:
            self.logger.error(f"❌ Error inicializando CSV: {e}")
    
    def obtener_balance(self):
        """Obtiene balance actual de IQ Option"""
        
        try:
            self.balance = self.iqapi.get_balance()
            return self.balance
        except Exception as e:
            self.logger.error(f"❌ Error obteniendo balance: {e}")
            return None
    
    def ejecutar_operacion(self, orden):
        """
        Ejecuta operación en IQ Option
        
        orden = {
            'operacion_id': str,
            'estrategia': str,
            'lado': 'CALL' o 'PUT',
            'monto': float,
            'timestamp_orden': float
        }
        """
        
        try:
            operacion_id = orden.get('operacion_id')
            estrategia = orden.get('estrategia')
            lado = orden.get('lado')
            monto = orden.get('monto', MONTO_OPERACION)
            
            # Convertir lado a tipo IQ
            tipo_op = 'call' if lado == 'CALL' else 'put'
            
            # Ejecutar en IQ Option
            resultado = self.iqapi.buy(
                amount=monto,
                active=IQOPTION_CONFIG['asset'],
                direction=tipo_op,
                expiration=60  # 1 minuto (60 segundos)
            )
            
            if resultado:
                self.logger.info(
                    f"✅ OPERACIÓN LANZADA | ID:{operacion_id} | "
                    f"{estrategia} | {lado} | ${monto:.2f}"
                )
                
                # Reportar éxito a checkpoint
                QUEUE_RESULTADOS.put({
                    'operacion_id': operacion_id,
                    'estado': 'lanzada',
                    'timestamp': time.time(),
                    'monto': monto,
                    'estrategia': estrategia,
                    'lado': lado,
                })
                
                return True
            else:
                self.logger.error(f"❌ FALLO al lanzar operación {operacion_id}")
                QUEUE_RESULTADOS.put({
                    'operacion_id': operacion_id,
                    'estado': 'fallo',
                    'timestamp': time.time(),
                    'razon': 'IQ Option rechazó',
                })
                return False
        
        except Exception as e:
            self.logger.error(f"❌ Error ejecutando operación: {e}")
            QUEUE_RESULTADOS.put({
                'operacion_id': orden.get('operacion_id'),
                'estado': 'error',
                'timestamp': time.time(),
                'razon': str(e),
            })
            return False
    
    def procesar_ordenes_operacion(self):
        """
        Loop independiente que escucha QUEUE_ORDENES
        Se ejecuta en thread separado
        """
        
        self.logger.info("🎧 Escuchador de órdenes iniciado")
        
        while True:
            try:
                # Esperar orden con timeout
                orden = QUEUE_ORDENES.get(timeout=5)
                
                if orden is None:
                    break
                
                # Ejecutar operación
                self.ejecutar_operacion(orden)
            
            except queue.Empty:
                # Timeout normal, continuar escuchando
                pass
            except Exception as e:
                self.logger.error(f"❌ Error procesando orden: {e}")
    
    def capturar_ticks(self):
        """
        Loop principal: captura ticks y construye velas
        Inicia thread separado para escuchar órdenes de operación
        """
        
        self.logger.info("🚀 INICIANDO CAPTURA DE TICKS")
        self.logger.info(f"   Asset: {IQOPTION_CONFIG['asset']}")
        self.logger.info(f"   Tiempo vela: {BOT_CONFIG['tiempo_vela']}s")
        self.logger.info(f"   Intervalo tick: {BOT_CONFIG['intervalo_tick']}s")
        
        # Iniciar thread para escuchar órdenes de operación
        thread_ordenes = threading.Thread(
            target=self.procesar_ordenes_operacion,
            daemon=True,
            name='Listener-Ordenes'
        )
        thread_ordenes.start()
        self.logger.info("🎧 Thread escuchador de órdenes iniciado")
        
        try:
            while True:
                # Heartbeat cada 5 min
                self._heartbeat()
                
                # Obtener precio actual
                try:
                    precio = self.iqapi.get_digital_spot_profit_amount(
                        IQOPTION_CONFIG['asset'],
                        1,  # 1 minuto
                        'call'
                    )
                    
                    if precio is None:
                        self.logger.warning("⚠️  Precio None, esperando...")
                        time.sleep(BOT_CONFIG['intervalo_tick'])
                        continue
                    
                except Exception as e:
                    self.logger.warning(f"⚠️  Error obteniendo precio: {e}")
                    time.sleep(BOT_CONFIG['intervalo_tick'])
                    continue
                
                timestamp_actual = time.time()
                
                # CREAR NUEVA VELA (cada 60s)
                if self.vela_actual is None:
                    self.vela_id += 1
                    self.vela_actual = Vela(self.vela_id, timestamp_actual)
                    self.timestamp_vela_apertura = timestamp_actual
                    self.logger.info(f"📊 VELA #{self.vela_id} ABIERTA a ${precio:.5f}")
                
                # AGREGAR TICK A VELA ACTUAL
                self.vela_actual.agregar_tick(precio, timestamp_actual)
                
                # COMPLETAR VELA (después de 60s)
                tiempo_transcurrido = timestamp_actual - self.timestamp_vela_apertura
                
                if tiempo_transcurrido >= BOT_CONFIG['tiempo_vela']:
                    self.vela_actual.completar()
                    self._escribir_vela_csv()
                    self.logger.info(
                        f"✅ VELA #{self.vela_id} CERRADA | "
                        f"Open: ${self.vela_actual.open:.5f} | "
                        f"Close: ${self.vela_actual.close:.5f} | "
                        f"FC: {self.vela_actual.fc:.1f} | "
                        f"FV: {self.vela_actual.fv:.1f} | "
                        f"DIF: {self.vela_actual.dif:.1f}"
                    )
                    
                    # Reset para próxima vela
                    self.vela_actual = None
                
                # Esperar intervalo
                time.sleep(BOT_CONFIG['intervalo_tick'])
        
        except KeyboardInterrupt:
            self.logger.info("\n🛑 Bot detenido por usuario")
            self.finalizar()
        
        except Exception as e:
            self.logger.error(f"❌ ERROR CRÍTICO: {e}", exc_info=True)
            self.finalizar()
    
    def _escribir_vela_csv(self):
        """Escribe vela completada en CSV"""
        
        try:
            with open(self.archivo_vela, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'vela_id', 'timestamp_apertura', 'timestamp_cierre',
                    'precio', 'open', 'close', 'high', 'low',
                    'fc', 'fv', 'md', 'mr', 'dif', 'estado', 'num_ticks'
                ])
                writer.writerow(self.vela_actual.to_csv_row())
        
        except Exception as e:
            self.logger.error(f"❌ Error escribiendo vela: {e}")
    
    def _heartbeat(self):
        """Log periódico para verificar que el bot está vivo"""
        
        tiempo_actual = time.time()
        
        if tiempo_actual - self.ultimo_heartbeat > BOT_CONFIG['intervalo_heartbeat']:
            balance = self.obtener_balance()
            self.logger.info(
                f"♥️  HEARTBEAT | "
                f"Vela ID: {self.vela_id} | "
                f"Balance: ${balance:.2f} | "
                f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            self.ultimo_heartbeat = tiempo_actual
    
    def finalizar(self):
        """Finaliza conexión y cierra archivos"""
        
        self.logger.info("🏁 Finalizando bot...")
        
        # Guardar vela actual si existe
        if self.vela_actual is not None:
            self.vela_actual.completar()
            self._escribir_vela_csv()
            self.logger.info(f"✅ Vela final #{self.vela_id} guardada")
        
        # Obtener balance final
        balance_final = self.obtener_balance()
        self.logger.info(f"💰 Balance final: ${balance_final:.2f}")
        
        # Desconectar
        try:
            self.iqapi.close()
            self.logger.info("✅ Desconectado de IQ Option")
        except:
            pass


def main():
    """Función principal"""
    
    print("\n" + "="*80)
    print("RAÍZ - Bot de Trading Modular")
    print("="*80)
    print(f"Hora inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Asset: {IQOPTION_CONFIG['asset']}")
    print(f"Payout: {IQOPTION_CONFIG['payout']*100:.0f}%")
    print("="*80 + "\n")
    
    # Validar .env
    if not os.getenv('IQOPTION_EMAIL'):
        print("❌ ERROR: IQOPTION_EMAIL no configurado en .env")
        print("Crea archivo .env con:")
        print("  IQOPTION_EMAIL=tu_email@gmail.com")
        print("  IQOPTION_PASSWORD=tu_password")
        print("  IQOPTION_SSID=tu_ssid (opcional)")
        sys.exit(1)
    
    # Iniciar raíz
    raiz = RaizBot()
    raiz.capturar_ticks()


if __name__ == '__main__':
    main()
