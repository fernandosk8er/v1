# config.py
"""
Configuración centralizada para toda la arquitectura modular
"""

import os
import queue
from pathlib import Path
from multiprocessing import Queue

# ===== DIRECTORIO BASE =====
BASE_DIR = Path(__file__).parent

# ===== QUEUES COMPARTIDOS (Thread-safe) =====
QUEUE_ORDENES = queue.Queue()      # Estrategias → Raíz (ejecutar operación)
QUEUE_RESULTADOS = queue.Queue()   # Raíz → Checkpoint (resultado de operación)

# ===== FILTROS VALIDADOS (COMBO ÓPTIMA) =====
FILTROS = {
    'MIN_PIPS': 1.5,
    'MD_MIN': 32,
    'DIF_MIN': 28,
    'DIF_MAX': 45,
    'MR_MAX': 8,
}

# ===== ESTRATEGIAS CON MARTINGALA INDIVIDUAL =====
ESTRATEGIAS_CONFIG = {
    "normal": {
        "nombre": "Normal (DIF 30-40)",
        "dif_min": 30,
        "dif_max": 40,
        "habilitada": True,
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0, 33.0],
            "max_nivel": 5,      # Máximo nivel en ladder
            "max_racha": 3,      # Resetear después de 3 pérdidas consecutivas
            "reset_timeout": 300, # Resetear si pasa 5 min sin actividad
        }
    },
    
    "conservador": {
        "nombre": "Conservador (DIF 40+)",
        "dif_min": 40,
        "dif_max": 100,
        "habilitada": True,
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0],
            "max_nivel": 4,
            "max_racha": 2,
            "reset_timeout": 300,
        }
    },
    
    "fuerza": {
        "nombre": "Fuerza (DIF 50+, Retro 6-10)",
        "dif_min": 50,
        "dif_max": 100,
        "retro_min": 6,
        "retro_max": 10,
        "habilitada": True,
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0, 33.0],
            "max_nivel": 5,
            "max_racha": 5,      # Más agresiva
            "reset_timeout": 300,
        }
    },
    
    "fuerza_monotono": {
        "nombre": "Fuerza Monótono (DIF 50+, Retro ≤3)",
        "dif_min": 50,
        "dif_max": 100,
        "retro_max": 3,
        "habilitada": True,
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0],
            "max_nivel": 4,
            "max_racha": 2,
            "reset_timeout": 300,
        }
    },
}

# ===== CONFIGURACIÓN IQ OPTION =====
IQOPTION_CONFIG = {
    'email': os.getenv('IQOPTION_EMAIL', 'tu_email@gmail.com'),
    'password': os.getenv('IQOPTION_PASSWORD', 'tu_password'),
    'asset': 'EURUSD-OTC',
    'asset_blitz': 'EURUSD-OTC/1.5',  # Para BLITZ (0.5 min)
    'payout': 0.87,  # 87% confirmado
    'break_even_wr': 0.535,  # 53.5% es break-even
    'connection_timeout': 30,
    'request_timeout': 10,
}

# ===== DIRECTORIOS DE MÓDULOS =====
DIRS = {
    'estrategias': str(BASE_DIR / 'estrategias'),
    'datos': str(BASE_DIR / 'datos'),
    'logs': str(BASE_DIR / 'logs'),
    'ticks': str(BASE_DIR / 'ticks'),
}

# ===== ARCHIVOS COMPARTIDOS =====
FILES = {
    'vela_formacion': str(BASE_DIR / 'vela_formacion.csv'),
    'martingala_estado': str(BASE_DIR / 'datos' / 'martingala_estado.json'),
    'balance': str(BASE_DIR / 'datos' / 'balance.json'),
    'operaciones': str(BASE_DIR / 'datos' / 'operaciones.csv'),
    'log': str(BASE_DIR / 'logs' / 'bot.log'),
}

# ===== PARÁMETROS DE OPERACIÓN =====
MONTO_OPERACION = 1.0  # Monto base por operación (en USD o moneda de cuenta)
PAYOUT = 0.87          # Payout por operación ganada (87%)

# ===== PARÁMETROS DEL BOT =====
BOT_CONFIG = {
    'saldo_inicial': 500.0,
    'tiempo_vela': 60,  # 60 segundos por vela
    'intervalo_tick': 0.1,  # Leer API cada 100ms
    'intervalo_evaluacion': 5,  # Evaluar estrategias cada 5 segundos
    'intervalo_heartbeat': 300,  # Heartbeat cada 5 min
    'max_operaciones_concurrentes': 5,
    'usar_martingala': True,
    'modo_simulacion': False,  # True = PRACTICE, False = REAL
}

# ===== LOGGING =====
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S',
}

# ===== CREAR DIRECTORIOS SI NO EXISTEN =====
def crear_directorios():
    """Crea estructura de directorios necesaria"""
    dirs = [
        BASE_DIR / 'datos',
        BASE_DIR / 'logs',
        BASE_DIR / 'ticks',
        BASE_DIR / 'estrategias',
    ]
    
    for dir_path in dirs:
        dir_path.mkdir(exist_ok=True, parents=True)

# Crear directorios al importar
crear_directorios()


# ===== FUNCIONES DE UTILIDAD =====

def obtener_config_estrategia(nombre_estrategia):
    """Obtiene configuración de una estrategia específica"""
    return ESTRATEGIAS_CONFIG.get(nombre_estrategia)

def obtener_estrategias_activas():
    """Retorna lista de estrategias habilitadas"""
    return [
        nombre for nombre, config in ESTRATEGIAS_CONFIG.items()
        if config.get('habilitada', False)
    ]

def obtener_archivo(tipo_archivo):
    """Obtiene ruta de archivo compartido"""
    ruta = FILES.get(tipo_archivo)
    if not ruta:
        raise ValueError(f"Tipo de archivo desconocido: {tipo_archivo}")
    return ruta

def obtener_monto_base_estrategia(nombre_estrategia):
    """Obtiene monto base de martingala para estrategia"""
    config = obtener_config_estrategia(nombre_estrategia)
    if config:
        return config['martingala']['monto_base']
    return 1.0

def obtener_ladder_estrategia(nombre_estrategia):
    """Obtiene ladder de martingala para estrategia"""
    config = obtener_config_estrategia(nombre_estrategia)
    if config:
        return config['martingala']['ladder']
    return [1.0, 2.0, 4.0, 7.0, 15.0, 33.0]


# ===== VALIDACIÓN DE CONFIGURACIÓN =====

def validar_configuracion():
    """Valida que la configuración sea correcta"""
    errores = []
    
    # Validar IQ Option
    if not IQOPTION_CONFIG['email'] or IQOPTION_CONFIG['email'] == 'tu_email@gmail.com':
        errores.append("❌ Email de IQ Option no configurado. Usa variable de entorno IQOPTION_EMAIL")
    
    if not IQOPTION_CONFIG['password'] or IQOPTION_CONFIG['password'] == 'tu_password':
        errores.append("❌ Contraseña de IQ Option no configurada. Usa variable de entorno IQOPTION_PASSWORD")
    
    # Validar estrategias
    if not ESTRATEGIAS_CONFIG:
        errores.append("❌ No hay estrategias configuradas")
    
    if not obtener_estrategias_activas():
        errores.append("⚠️  No hay estrategias habilitadas")
    
    # Validar directorios
    for dir_path in [BASE_DIR / 'datos', BASE_DIR / 'logs']:
        if not dir_path.exists():
            errores.append(f"⚠️  Directorio faltante: {dir_path}")
    
    return errores


if __name__ == '__main__':
    print("="*80)
    print("VALIDACIÓN DE CONFIGURACIÓN")
    print("="*80)
    
    errores = validar_configuracion()
    
    if errores:
        print("\n❌ ERRORES ENCONTRADOS:\n")
        for error in errores:
            print(f"  {error}")
    else:
        print("\n✅ CONFIGURACIÓN OK")
    
    print("\n📋 ESTRATEGIAS ACTIVAS:")
    for nombre in obtener_estrategias_activas():
        config = obtener_config_estrategia(nombre)
        print(f"  • {config['nombre']}")
        print(f"    - Martingala: {config['martingala']['monto_base']} → {config['martingala']['ladder'][-1]}")
    
    print("\n📁 ARCHIVOS COMPARTIDOS:")
    for tipo, ruta in FILES.items():
        print(f"  • {tipo:<20} → {ruta}")
    
    print("\n" + "="*80)
