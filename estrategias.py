# estrategias.py
"""
ESTRATEGIAS - Módulo de Evaluación
- Lee vela_formacion.csv
- Evalúa si cumple filtros
- Pide operación a CHECKPOINT
- Independiente de conexión IQ Option
"""

import os
import csv
import logging
import time
from datetime import datetime
from pathlib import Path
import queue
import threading

from config import (
    FILES,
    FILTROS,
    ESTRATEGIAS_CONFIG,
    obtener_estrategias_activas,
    obtener_config_estrategia
)

logger = logging.getLogger(__name__)


class Vela:
    """Representa una vela leída desde CSV"""
    
    def __init__(self, row):
        self.vela_id = int(row['vela_id'])
        self.timestamp_apertura = float(row['timestamp_apertura'])
        self.timestamp_cierre = float(row['timestamp_cierre'])
        self.open = float(row['open'])
        self.close = float(row['close'])
        self.high = float(row['high'])
        self.low = float(row['low'])
        self.fc = float(row['fc'])
        self.fv = float(row['fv'])
        self.md = float(row['md'])
        self.mr = float(row['mr'])
        self.dif = float(row['dif'])
        self.estado = row['estado']
        self.num_ticks = int(row['num_ticks'])
    
    def __repr__(self):
        return (
            f"Vela(id={self.vela_id}, open={self.open:.5f}, close={self.close:.5f}, "
            f"FC={self.fc:.1f}, FV={self.fv:.1f}, DIF={self.dif:.1f})"
        )


class EvaluadorEstrategias:
    """
    Evalúa estrategias en tiempo real
    Lee vela_formacion.csv y pide operaciones
    """
    
    def __init__(self, cola_peticiones=None):
        self.logger = logging.getLogger(__name__)
        
        # Cola de comunicación con CHECKPOINT
        self.cola_peticiones = cola_peticiones or queue.Queue()
        
        # Archivo de velas
        self.archivo_velas = FILES['vela_formacion']
        
        # Estado
        self.ultima_vela_id = 0
        self.velas_evaluadas = set()
        
        # Estadísticas
        self.stats = {
            "velas_totales": 0,
            "velas_evaluadas": 0,
            "peticiones_enviadas": 0,
            "peticiones_por_estrategia": {},
        }
        
        # Inicializar stats
        for est in obtener_estrategias_activas():
            self.stats["peticiones_por_estrategia"][est] = 0
        
        # Heartbeat
        self.ultimo_heartbeat = time.time()
    
    def leer_velas_nuevas(self):
        """Lee velas nuevas del CSV"""
        
        velas_nuevas = []
        
        try:
            if not Path(self.archivo_velas).exists():
                return velas_nuevas
            
            with open(self.archivo_velas, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    vela_id = int(row['vela_id'])
                    
                    # Solo procesar velas nuevas
                    if vela_id > self.ultima_vela_id:
                        try:
                            vela = Vela(row)
                            velas_nuevas.append(vela)
                        except (ValueError, KeyError) as e:
                            self.logger.error(f"❌ Error parseando vela {vela_id}: {e}")
                
                if velas_nuevas:
                    self.ultima_vela_id = velas_nuevas[-1].vela_id
        
        except Exception as e:
            self.logger.error(f"❌ Error leyendo velas: {e}")
        
        return velas_nuevas
    
    def cumple_filtros_base(self, vela):
        """Valida filtros básicos comunes a todas las estrategias"""
        
        # FILTRO 1: Vela estática
        if vela.md < FILTROS['MD_MIN']:
            return False, "md_bajo"
        
        # FILTRO 2: DIF en rango
        if not (FILTROS['DIF_MIN'] <= vela.dif <= FILTROS['DIF_MAX']):
            return False, "dif_fuera_rango"
        
        # FILTRO 3: Retroceso válido
        if vela.mr > FILTROS['MR_MAX']:
            return False, "retroceso_alto"
        
        # FILTRO 4: Debe haber movimiento
        if vela.fc == 0 and vela.fv == 0:
            return False, "sin_movimiento"
        
        return True, "ok"
    
    def cumple_filtros_estrategia(self, vela, nombre_estrategia):
        """Evalúa filtros específicos de una estrategia"""
        
        config = obtener_config_estrategia(nombre_estrategia)
        
        if not config:
            return False, "estrategia_desconocida"
        
        # Evalúa según el tipo
        if nombre_estrategia == "normal":
            # DIF entre 30-40
            if not (30 <= vela.dif <= 40):
                return False, "dif_fuera_normal"
            return True, "ok"
        
        elif nombre_estrategia == "conservador":
            # DIF >= 40
            if vela.dif < 40:
                return False, "dif_bajo_conservador"
            return True, "ok"
        
        elif nombre_estrategia == "fuerza":
            # DIF >= 50, retroceso 6-10
            if vela.dif < 50:
                return False, "dif_bajo_fuerza"
            if not (6 <= vela.mr <= 10):
                return False, "retroceso_fuera_rango"
            return True, "ok"
        
        elif nombre_estrategia == "fuerza_monotono":
            # DIF >= 50, retroceso <= 3
            if vela.dif < 50:
                return False, "dif_bajo_mono"
            if vela.mr > 3:
                return False, "retroceso_alto_mono"
            return True, "ok"
        
        return False, "estrategia_no_soportada"
    
    def evaluar_vela(self, vela):
        """
        Evalúa una vela con todas las estrategias
        Si cumple, pide operación
        """
        
        # Evitar evaluar vela dos veces
        if vela.vela_id in self.velas_evaluadas:
            return
        
        self.velas_evaluadas.add(vela.vela_id)
        self.stats["velas_evaluadas"] += 1
        
        # Validar filtros base
        cumple_base, razon_base = self.cumple_filtros_base(vela)
        
        if not cumple_base:
            self.logger.debug(f"❌ Vela #{vela.vela_id}: Filtro base fallido ({razon_base})")
            return
        
        # Evaluar cada estrategia
        estrategias_ok = []
        
        for nombre_est in obtener_estrategias_activas():
            cumple, razon = self.cumple_filtros_estrategia(vela, nombre_est)
            
            if cumple:
                estrategias_ok.append(nombre_est)
        
        # Si alguna estrategia cumple, pedir operación
        if estrategias_ok:
            self._pedir_operacion(vela, estrategias_ok)
        else:
            self.logger.debug(f"❌ Vela #{vela.vela_id}: Ninguna estrategia cumple")
    
    def _pedir_operacion(self, vela, estrategias):
        """
        Pide operación a CHECKPOINT para las estrategias que cumplen
        """
        
        # Determinar lado (CALL si fc>fv, PUT si fv>fc)
        lado = "CALL" if vela.fc > vela.fv else "PUT"
        
        # Crear petición
        peticion = {
            "vela_id": vela.vela_id,
            "timestamp": datetime.now().isoformat(),
            "estrategias": estrategias,
            "lado": lado,
            "dif": vela.dif,
            "retro": vela.mr,
            "fc": vela.fc,
            "fv": vela.fv,
            "open": vela.open,
            "close": vela.close,
        }
        
        # Enviar a CHECKPOINT (una petición por estrategia)
        for est in estrategias:
            peticion_est = peticion.copy()
            peticion_est["estrategia"] = est
            
            self.cola_peticiones.put(peticion_est)
            self.stats["peticiones_enviadas"] += 1
            self.stats["peticiones_por_estrategia"][est] += 1
            
            self.logger.info(
                f"✅ SEÑAL: Vela #{vela.vela_id} | "
                f"{est} | {lado} | DIF={vela.dif:.1f} | "
                f"FC={vela.fc:.1f} FV={vela.fv:.1f}"
            )
    
    def loop_evaluacion(self, intervalo=5):
        """
        Loop principal: Lee velas nuevas y evalúa
        """
        
        self.logger.info("🚀 INICIANDO EVALUADOR DE ESTRATEGIAS")
        self.logger.info(f"   Intervalo: {intervalo}s")
        self.logger.info(f"   Estrategias activas: {obtener_estrategias_activas()}")
        self.logger.info(f"   Archivo: {self.archivo_velas}")
        
        try:
            while True:
                # Leer velas nuevas
                velas_nuevas = self.leer_velas_nuevas()
                
                # Evaluar cada vela
                for vela in velas_nuevas:
                    self.evaluar_vela(vela)
                    self.stats["velas_totales"] += 1
                
                # Heartbeat
                self._heartbeat()
                
                # Esperar intervalo
                time.sleep(intervalo)
        
        except KeyboardInterrupt:
            self.logger.info("🛑 Evaluador detenido por usuario")
            self.mostrar_stats()
        
        except Exception as e:
            self.logger.error(f"❌ ERROR: {e}", exc_info=True)
    
    def _heartbeat(self):
        """Log periódico"""
        
        ahora = time.time()
        
        if ahora - self.ultimo_heartbeat > 300:  # Cada 5 min
            self.logger.info(
                f"♥️  HEARTBEAT | "
                f"Velas: {self.stats['velas_totales']} | "
                f"Evaluadas: {self.stats['velas_evaluadas']} | "
                f"Peticiones: {self.stats['peticiones_enviadas']}"
            )
            self.ultimo_heartbeat = ahora
    
    def mostrar_stats(self):
        """Muestra estadísticas en pantalla"""
        
        print("\n" + "="*100)
        print("ESTADÍSTICAS DE ESTRATEGIAS")
        print("="*100)
        
        print(f"\n📊 General:")
        print(f"  Velas procesadas:        {self.stats['velas_totales']}")
        print(f"  Velas evaluadas:         {self.stats['velas_evaluadas']}")
        print(f"  Peticiones totales:      {self.stats['peticiones_enviadas']}")
        
        if self.stats['velas_totales'] > 0:
            pct_evaluadas = (self.stats['velas_evaluadas'] / self.stats['velas_totales']) * 100
            print(f"  % Velas que cumplen:     {pct_evaluadas:.2f}%")
        
        print(f"\n📈 Por Estrategia:")
        for est, count in self.stats["peticiones_por_estrategia"].items():
            config = obtener_config_estrategia(est)
            print(f"  {config['nombre']:<35} {count:>3} peticiones")
        
        print("\n" + "="*100 + "\n")
    
    def obtener_peticion_proxima(self, timeout=0.1):
        """
        Obtiene próxima petición de la cola (para CHECKPOINT)
        Bloquea si no hay peticiones
        """
        
        try:
            return self.cola_peticiones.get(timeout=timeout)
        except queue.Empty:
            return None


def main():
    """Función principal para testing"""
    
    print("\n" + "="*100)
    print("EVALUADOR DE ESTRATEGIAS")
    print("="*100 + "\n")
    
    # Crear evaluador
    evaluador = EvaluadorEstrategias()
    
    # Iniciar loop
    evaluador.loop_evaluacion(intervalo=5)


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(FILES['log'])
        ]
    )
    
    main()
