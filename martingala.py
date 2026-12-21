# martingala.py
"""
Gestor de Martingala Individual por Estrategia
Mantiene racha de pérdidas/ganancias y calcula monto para cada estrategia
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from config import (
    FILES, 
    ESTRATEGIAS_CONFIG, 
    obtener_config_estrategia,
    obtener_estrategias_activas
)

logger = logging.getLogger(__name__)


class GestorMartingala:
    """
    Gestiona martingala individual para cada estrategia
    
    Cada estrategia tiene:
    - Racha de pérdidas consecutivas
    - Nivel actual en ladder (1x, 2x, 4x, 7x, 15x, 33x)
    - Monto a apostar en próxima operación
    - Historial de operaciones
    """
    
    def __init__(self):
        self.archivo_estado = FILES['martingala_estado']
        self.estado = self.cargar_estado()
        self.logger = logging.getLogger(__name__)
    
    def cargar_estado(self):
        """Carga estado de martingala desde archivo JSON"""
        
        if Path(self.archivo_estado).exists():
            try:
                with open(self.archivo_estado, 'r', encoding='utf-8') as f:
                    estado = json.load(f)
                    self.logger.info(f"✅ Estado de martingala cargado desde {self.archivo_estado}")
                    return estado
            except Exception as e:
                self.logger.error(f"❌ Error cargando martingala: {e}")
        
        # Si no existe, crear estado inicial
        return self.crear_estado_inicial()
    
    def crear_estado_inicial(self):
        """Crea estado inicial de martingala para todas las estrategias"""
        
        estado = {}
        
        for nombre_est in obtener_estrategias_activas():
            config = obtener_config_estrategia(nombre_est)
            
            estado[nombre_est] = {
                "nombre": config['nombre'],
                "monto_base": config['martingala']['monto_base'],
                "ladder": config['martingala']['ladder'],
                "max_nivel": config['martingala']['max_nivel'],
                "max_racha": config['martingala']['max_racha'],
                
                # Estado actual
                "racha_perdidas": 0,
                "nivel_actual": 0,
                "monto_proximo": config['martingala']['monto_base'],
                "ultima_actualizacion": datetime.now().isoformat(),
                
                # Estadísticas
                "total_operaciones": 0,
                "total_ganancias": 0,
                "total_perdidas": 0,
                "racha_positiva_max": 0,
                "racha_negativa_max": 0,
                
                # Historial
                "historial": [],
                "ultima_ganancia": None,
                "ultima_perdida": None,
            }
        
        self.guardar_estado(estado)
        self.logger.info(f"✅ Estado inicial de martingala creado")
        return estado
    
    def guardar_estado(self, estado=None):
        """Guarda estado en JSON"""
        
        if estado is None:
            estado = self.estado
        
        try:
            Path(self.archivo_estado).parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.archivo_estado, 'w', encoding='utf-8') as f:
                json.dump(estado, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"❌ Error guardando martingala: {e}")
    
    def obtener_monto(self, estrategia):
        """
        Obtiene monto a apostar para una estrategia
        Basado en racha actual y ladder de martingala
        
        Args:
            estrategia (str): Nombre de la estrategia
        
        Returns:
            float: Monto a apostar
        """
        
        if estrategia not in self.estado:
            self.logger.error(f"❌ Estrategia desconocida: {estrategia}")
            return 1.0
        
        config = self.estado[estrategia]
        
        # Obtener nivel actual (min entre racha y max_nivel)
        nivel = min(config['racha_perdidas'], config['max_nivel'])
        
        # Obtener monto del ladder
        ladder = config['ladder']
        monto = ladder[nivel] if nivel < len(ladder) else ladder[-1]
        
        self.logger.debug(f"📊 {estrategia}: racha={config['racha_perdidas']} nivel={nivel} monto=${monto:.2f}")
        
        return monto
    
    def registrar_resultado(self, estrategia, resultado, ganancia_neta=0):
        """
        Registra resultado de operación y actualiza martingala
        
        Args:
            estrategia (str): Nombre de la estrategia
            resultado (str): 'gana' o 'fallo'
            ganancia_neta (float): Ganancia o pérdida en dinero
        """
        
        if estrategia not in self.estado:
            self.logger.error(f"❌ Estrategia desconocida: {estrategia}")
            return
        
        config = self.estado[estrategia]
        timestamp = datetime.now().isoformat()
        
        # Actualizar racha
        if resultado == 'gana':
            config['racha_perdidas'] = 0
            config['total_ganancias'] += 1
            config['ultima_ganancia'] = timestamp
            
            self.logger.info(f"✅ {estrategia}: GANA | Racha reset | Ganancia: ${ganancia_neta:.2f}")
        
        else:  # fallo
            config['racha_perdidas'] += 1
            config['total_perdidas'] += 1
            config['ultima_perdida'] = timestamp
            
            # Resetear si excede max_racha
            if config['racha_perdidas'] > config['max_racha']:
                self.logger.warning(
                    f"⚠️  {estrategia}: Racha de {config['racha_perdidas']} pérdidas. "
                    f"Reseteando (max={config['max_racha']})"
                )
                config['racha_perdidas'] = 0
            
            self.logger.warning(f"❌ {estrategia}: FALLO | Racha: {config['racha_perdidas']} | Pérdida: ${abs(ganancia_neta):.2f}")
        
        # Actualizar próximo monto
        nivel = min(config['racha_perdidas'], config['max_nivel'])
        config['monto_proximo'] = config['ladder'][nivel] if nivel < len(config['ladder']) else config['ladder'][-1]
        
        # Actualizar estadísticas generales
        config['total_operaciones'] += 1
        config['ultima_actualizacion'] = timestamp
        
        # Registrar en historial (último 100 registros)
        config['historial'].append({
            "timestamp": timestamp,
            "resultado": resultado,
            "racha": config['racha_perdidas'],
            "monto": self.obtener_monto(estrategia),
            "ganancia_neta": ganancia_neta
        })
        
        # Mantener solo últimas 100 operaciones en historial
        if len(config['historial']) > 100:
            config['historial'] = config['historial'][-100:]
        
        # Guardar estado
        self.guardar_estado()
    
    def resetear_estrategia(self, estrategia):
        """Resetea martingala de una estrategia específica"""
        
        if estrategia not in self.estado:
            self.logger.error(f"❌ Estrategia desconocida: {estrategia}")
            return
        
        config = self.estado[estrategia]
        config['racha_perdidas'] = 0
        config['nivel_actual'] = 0
        
        self.logger.info(f"🔄 Martingala de {estrategia} reseteada")
        self.guardar_estado()
    
    def resetear_todas(self):
        """Resetea martingala de todas las estrategias"""
        
        for estrategia in self.estado:
            self.resetear_estrategia(estrategia)
        
        self.logger.info(f"🔄 Todas las martingalas reseteadas")
    
    def obtener_stats_estrategia(self, estrategia):
        """Obtiene estadísticas de una estrategia"""
        
        if estrategia not in self.estado:
            return None
        
        config = self.estado[estrategia]
        total = config['total_operaciones']
        
        if total == 0:
            win_rate = 0
        else:
            win_rate = (config['total_ganancias'] / total) * 100
        
        return {
            'nombre': config['nombre'],
            'racha_actual': config['racha_perdidas'],
            'monto_proximo': config['monto_proximo'],
            'total_operaciones': total,
            'total_ganancias': config['total_ganancias'],
            'total_perdidas': config['total_perdidas'],
            'win_rate': win_rate,
            'ultima_ganancia': config.get('ultima_ganancia'),
            'ultima_perdida': config.get('ultima_perdida'),
        }
    
    def obtener_stats_todas(self):
        """Obtiene estadísticas de todas las estrategias"""
        
        stats = {}
        for estrategia in self.estado:
            stats[estrategia] = self.obtener_stats_estrategia(estrategia)
        
        return stats
    
    def mostrar_stats(self):
        """Muestra estadísticas en pantalla"""
        
        print("\n" + "="*100)
        print("MARTINGALA - ESTADÍSTICAS")
        print("="*100)
        
        for estrategia, stats in self.obtener_stats_todas().items():
            print(f"\n{stats['nombre']}")
            print(f"  Racha actual:         {stats['racha_actual']}")
            print(f"  Monto próximo:        ${stats['monto_proximo']:.2f}")
            print(f"  Total operaciones:    {stats['total_operaciones']}")
            print(f"  Ganancias:            {stats['total_ganancias']}")
            print(f"  Pérdidas:             {stats['total_perdidas']}")
            print(f"  Win Rate:             {stats['win_rate']:.2f}%")
            print(f"  Última ganancia:      {stats.get('ultima_ganancia', 'N/A')}")
            print(f"  Última pérdida:       {stats.get('ultima_perdida', 'N/A')}")


if __name__ == '__main__':
    # Test básico
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("\n🧪 TEST DE MARTINGALA\n")
    
    # Crear gestor
    gestor = GestorMartingala()
    
    # Mostrar estado inicial
    gestor.mostrar_stats()
    
    # Simular operaciones
    print("\n" + "="*100)
    print("SIMULANDO OPERACIONES")
    print("="*100)
    
    gestor.registrar_resultado('normal', 'gana', 1.0)
    gestor.registrar_resultado('normal', 'fallo', -1.0)
    gestor.registrar_resultado('normal', 'fallo', -2.0)
    gestor.registrar_resultado('normal', 'fallo', -4.0)
    gestor.registrar_resultado('normal', 'gana', 7.0)
    
    gestor.registrar_resultado('conservador', 'gana', 1.0)
    gestor.registrar_resultado('conservador', 'gana', 1.0)
    
    # Mostrar estado final
    gestor.mostrar_stats()
