# 🏗️ ARQUITECTURA MODULAR - DISEÑO COMPLETO

## 📊 ESTRUCTURA GENERAL

```
bot_modular/
├── raiz.py                    ← Única conectada a IQ Option
├── estrategias.py             ← Lee vela, decide operación
├── checkpoint.py              ← Registra todo
├── martingala.py              ← Gestor de martingala por estrategia
├── config.py                  ← Configuración compartida
├── vela_formacion.csv         ← Vela en construcción (compartido)
├── datos/
│   ├── operaciones.csv        ← Log de todas las operaciones
│   ├── martingala_estado.json ← Estado de martingala por estrategia
│   └── balance.json           ← Balance actual
└── logs/
    └── bot.log                ← Logs del sistema
```

---

## 🔄 FLUJO DE DATOS

```
RAÍZ
├─ Lee API (iqoptionapi)
├─ Captura ticks
├─ Construye vela (60s)
├─ Escribe: vela_formacion.csv
│
ESTRATEGIAS
├─ Lee: vela_formacion.csv
├─ Evalúa filtros
├─ Decide: ¿Operar?
│  └─ Sí: Pide a CHECKPOINT
│
MARTINGALA
├─ Lee martingala_estado.json
├─ Calcula monto según racha
├─ Escribe martingala_estado.json
│
CHECKPOINT
├─ Recibe petición de ESTRATEGIAS
├─ Consulta MARTINGALA → monto
├─ Pide confirmación a RAÍZ
├─ RAÍZ lanza operación
├─ CHECKPOINT registra en operaciones.csv
├─ MARTINGALA actualiza racha (win/lose)
└─ Actualiza balance.json
```

---

## 📁 FILES COMPARTIDOS (Archivos de comunicación)

### 1. vela_formacion.csv
```csv
vela_id,timestamp,precio,fc,fv,md,mr,dif,estado
1,1724806800,1.12345,45.0,30.0,75.0,8.0,15.0,completada
2,1724806860,1.12355,52.0,35.0,87.0,9.0,17.0,en_formacion
```

### 2. martingala_estado.json
```json
{
  "estrategia_1": {
    "nombre": "normal",
    "monto_base": 1.0,
    "racha_actual": 0,
    "racha_perdidas": 0,
    "nivel_martingala": 0,
    "monto_proximo": 1.0,
    "historial": [
      {"fecha": "2026-08-27T10:00:00", "resultado": "gana", "monto": 1.0},
      {"fecha": "2026-08-27T10:01:00", "resultado": "gana", "monto": 1.0}
    ]
  },
  "estrategia_2": {
    "nombre": "conservador",
    ...
  }
}
```

### 3. balance.json
```json
{
  "saldo_inicial": 500.0,
  "saldo_actual": 502.80,
  "ganancia_neta": 2.80,
  "ganancia_pct": 0.56,
  "total_operaciones": 28,
  "operaciones_ganadoras": 17,
  "operaciones_perdedoras": 11,
  "drawdown_maximo": 1.00,
  "drawdown_pct": 0.20,
  "ultima_actualizacion": "2026-08-27T10:05:30"
}
```

---

## 🎯 MARTINGALA INDIVIDUAL POR ESTRATEGIA

### Ladder (Escala de Martingala)
```
Nivel 0: $1.00   (monto base)
Nivel 1: $2.00   
Nivel 2: $4.00   
Nivel 3: $7.00   
Nivel 4: $15.00  
Nivel 5: $33.00  (CAPPED - máximo)
```

### Lógica por Estrategia

```python
# Estrategia "normal" (DIF >= 30)
martingala_normal = {
    "racha_perdidas": 0,    # Incrementa en cada pérdida
    "nivel": 0,              # Índice en ladder
    "monto": 1.0,            # Monto actual
    "max_nivel": 5,          # Cap
    "max_racha": 3           # Resete después de 3 pérdidas? (configurable)
}

# Estrategia "conservador" (DIF >= 40)
martingala_conservador = {
    "racha_perdidas": 0,
    "nivel": 0,
    "monto": 1.0,
    "max_nivel": 4,          # Más restrictivo
    "max_racha": 2
}

# Estrategia "fuerza" (DIF >= 50, retro 6-10)
martingala_fuerza = {
    "racha_perdidas": 0,
    "nivel": 0,
    "monto": 1.0,
    "max_nivel": 5,
    "max_racha": 5           # Más agresiva
}
```

### Flujo de Martingala

**Si GANA:**
```
racha_perdidas = 0
nivel = 0
monto = 1.0  (vuelve a base)
```

**Si PIERDE:**
```
racha_perdidas += 1
nivel = min(racha_perdidas, max_nivel)
monto = ladder[nivel]
```

**Si racha_perdidas > max_racha:**
```
# Resetear (evitar bancarrota)
racha_perdidas = 0
nivel = 0
monto = 1.0
# Log: "MARTINGALA RESETADA POR EXCESO DE RACHAS"
```

---

## 📜 PARÁMETROS POR ESTRATEGIA

```python
ESTRATEGIAS_CONFIG = {
    "normal": {
        "dif_min": 30,
        "dif_max": 40,
        "martingala_base": 1.0,
        "martingala_max_nivel": 5,
        "martingala_max_racha": 3,
        "activo": True,
    },
    "conservador": {
        "dif_min": 40,
        "dif_max": 100,
        "martingala_base": 1.0,
        "martingala_max_nivel": 4,
        "martingala_max_racha": 2,
        "activo": True,
    },
    "fuerza": {
        "dif_min": 50,
        "retro_min": 6,
        "retro_max": 10,
        "martingala_base": 1.0,
        "martingala_max_nivel": 5,
        "martingala_max_racha": 5,
        "activo": True,
    },
    "fuerza_monotono": {
        "dif_min": 50,
        "retro_max": 3,
        "martingala_base": 1.0,
        "martingala_max_nivel": 4,
        "martingala_max_racha": 2,
        "activo": True,
    },
}
```

---

## 🔧 COMPONENTES DETALLADOS

### 1. RAÍZ (raiz.py)

**Responsabilidades:**
- Conectar a IQ Option
- Capturar ticks en tiempo real
- Construir velas (60 segundos)
- Escribir vela_formacion.csv
- Lanzar operaciones (cuando CHECKPOINT lo pida)
- Chequear resultados (win/lose)
- Reportar balance

**Pseudocódigo:**
```python
class RaizBot:
    def __init__(self):
        self.iqapi = IQOptionAPI()
        self.vela_actual = {}
        self.balance = 0.0
    
    def capturar_ticks(self):
        # Lee API cada 100ms
        while True:
            precio = self.iqapi.get_candle()
            self.vela_actual.agregar_tick(precio)
            
            if self.vela_actual.tiempo_completado(60s):
                # Escribe vela_formacion.csv
                self.escribir_vela()
                self.vela_actual.reset()
    
    def procesar_peticion_operacion(self, peticion):
        # Recibe de CHECKPOINT: {"estrategia": "normal", "lado": "CALL", "monto": 2.0}
        resultado = self.iqapi.buy(lado, monto, tiempo=60)
        return resultado
    
    def obtener_balance(self):
        return self.iqapi.get_balance()
```

---

### 2. ESTRATEGIAS (estrategias.py)

**Responsabilidades:**
- Leer vela_formacion.csv
- Evaluar si vela cumple condiciones
- Pedir operación a CHECKPOINT
- Registrar si fue operada

**Pseudocódigo:**
```python
class Estrategias:
    def __init__(self):
        self.config = ESTRATEGIAS_CONFIG
        self.vela_ultima = None
    
    def evaluar_velas(self):
        while True:
            vela = self.leer_vela_formacion()
            
            if vela != self.vela_ultima:
                # Vela nueva
                for nombre_est, config_est in self.config.items():
                    if config_est["activo"]:
                        if self.cumple_filtros(vela, config_est):
                            # Decidir operación
                            lado = "CALL" if vela.fc > vela.fv else "PUT"
                            
                            # Pedir a CHECKPOINT
                            self.pedir_operacion({
                                "estrategia": nombre_est,
                                "lado": lado,
                                "dif": vela.dif,
                                "retro": vela.mr,
                                "vela_id": vela.id
                            })
                
                self.vela_ultima = vela
```

---

### 3. MARTINGALA (martingala.py)

**Responsabilidades:**
- Gestionar estado de martingala por estrategia
- Calcular monto basado en racha
- Actualizar racha (win/lose)
- Persistir estado en JSON

**Pseudocódigo:**
```python
class GestorMartingala:
    def __init__(self):
        self.estado = self.cargar_estado()  # Desde martingala_estado.json
        self.ladder = [1.0, 2.0, 4.0, 7.0, 15.0, 33.0]
    
    def obtener_monto(self, estrategia):
        # Retorna monto a usar según racha actual
        racha = self.estado[estrategia]["racha_perdidas"]
        max_nivel = self.estado[estrategia]["max_nivel"]
        nivel = min(racha, max_nivel)
        return self.ladder[nivel]
    
    def registrar_resultado(self, estrategia, resultado):
        # resultado = "gana" o "fallo"
        if resultado == "gana":
            self.estado[estrategia]["racha_perdidas"] = 0
        else:
            self.estado[estrategia]["racha_perdidas"] += 1
            
            # Resetear si excede max_racha
            if self.estado[estrategia]["racha_perdidas"] > self.estado[estrategia]["max_racha"]:
                self.estado[estrategia]["racha_perdidas"] = 0
        
        self.guardar_estado()
    
    def cargar_estado(self):
        with open('martingala_estado.json') as f:
            return json.load(f)
    
    def guardar_estado(self):
        with open('martingala_estado.json', 'w') as f:
            json.dump(self.estado, f, indent=2)
```

---

### 4. CHECKPOINT (checkpoint.py)

**Responsabilidades:**
- Recibir petición de operación de ESTRATEGIAS
- Consultar MARTINGALA por monto
- Confirmar con RAÍZ (esperar resultado)
- Registrar en operaciones.csv
- Actualizar martingala
- Actualizar balance.json

**Pseudocódigo:**
```python
class Checkpoint:
    def __init__(self):
        self.raiz = None  # Conexión a raiz.py
        self.martingala = GestorMartingala()
        self.operaciones = []
    
    def procesar_peticion(self, peticion):
        # Petición: {"estrategia": "normal", "lado": "CALL", "dif": 35, ...}
        
        estrategia = peticion["estrategia"]
        lado = peticion["lado"]
        
        # 1. Obtener monto de martingala
        monto = self.martingala.obtener_monto(estrategia)
        
        # 2. Pedir a RAÍZ que lance operación
        resultado_api = self.raiz.procesar_peticion_operacion({
            "estrategia": estrategia,
            "lado": lado,
            "monto": monto
        })
        
        # 3. Registrar operación
        operacion = {
            "timestamp": datetime.now(),
            "estrategia": estrategia,
            "lado": lado,
            "dif": peticion["dif"],
            "retro": peticion.get("retro", 0),
            "monto": monto,
            "resultado": resultado_api["resultado"],  # "gana" o "fallo"
            "ganancia": resultado_api["ganancia"]
        }
        
        self.registrar_operacion(operacion)
        
        # 4. Actualizar martingala
        self.martingala.registrar_resultado(estrategia, resultado_api["resultado"])
        
        # 5. Actualizar balance
        self.actualizar_balance(resultado_api["ganancia"])
    
    def registrar_operacion(self, operacion):
        # Escribe en operaciones.csv
        ...
    
    def actualizar_balance(self, ganancia):
        # Actualiza balance.json
        ...
```

---

## 📋 CONFIGURACIÓN COMPARTIDA (config.py)

```python
# config.py

# Filtros (Combo Óptima - validada)
FILTROS = {
    'MIN_PIPS': 1.5,
    'MD_MIN': 32,
    'DIF_MIN': 28,
    'DIF_MAX': 45,
    'MR_MAX': 8,
}

# Estrategias con martingala individual
ESTRATEGIAS_CONFIG = {
    "normal": {
        "dif_min": 30,
        "dif_max": 40,
        "martingala_base": 1.0,
        "martingala_max_nivel": 5,
        "martingala_max_racha": 3,
        "activo": True,
    },
    "conservador": {
        "dif_min": 40,
        "dif_max": 100,
        "martingala_base": 1.0,
        "martingala_max_nivel": 4,
        "martingala_max_racha": 2,
        "activo": True,
    },
    "fuerza": {
        "dif_min": 50,
        "retro_min": 6,
        "retro_max": 10,
        "martingala_base": 1.0,
        "martingala_max_nivel": 5,
        "martingala_max_racha": 5,
        "activo": True,
    },
    "fuerza_monotono": {
        "dif_min": 50,
        "retro_max": 3,
        "martingala_base": 1.0,
        "martingala_max_nivel": 4,
        "martingala_max_racha": 2,
        "activo": True,
    },
}

# IQ Option
IQOPTION_CONFIG = {
    'email': 'tu_email@gmail.com',
    'password': 'tu_password',
    'asset': 'EURUSD-OTC',
    'payout': 0.87,
    'balance_inicial': 500.0,
}

# Archivos compartidos
FILES = {
    'vela_formacion': 'vela_formacion.csv',
    'martingala_estado': 'datos/martingala_estado.json',
    'balance': 'datos/balance.json',
    'operaciones': 'datos/operaciones.csv',
    'log': 'logs/bot.log',
}
```

---

## 🚀 FLUJO DE EJECUCIÓN

```
1. Inicia RAÍZ
   └─ Conecta a IQ Option
   └─ Empieza a capturar ticks
   └─ Escribe vela_formacion.csv cada 60s

2. Inicia ESTRATEGIAS
   └─ Lee vela_formacion.csv
   └─ Evalúa si cumple filtros
   └─ Pide operación a CHECKPOINT

3. Inicia CHECKPOINT
   └─ Escucha peticiones de ESTRATEGIAS
   └─ Consulta MARTINGALA por monto
   └─ Pide a RAÍZ que lance
   └─ Registra resultado
   └─ Actualiza martingala y balance

4. Inicia REPRODUCTOR (opcional)
   └─ Lee vela_formacion.csv
   └─ Muestra vela en tiempo real

5. Inicia PANEL (opcional)
   └─ Lee balance.json
   └─ Muestra stats en vivo
```

---

## ✅ VENTAJAS DE ESTA ARQUITECTURA

✅ **Modular:** Cada componente responsable de una cosa
✅ **Escalable:** Agregar estrategias sin modificar existentes
✅ **Eficiente:** RAÍZ conectada 1 vez, estrategias leen archivo
✅ **Martingala independiente:** Cada estrategia con su propia racha
✅ **Fácil debug:** Logs separados por componente
✅ **Bajo CPU:** Sin multiplicar conexiones IQ Option
✅ **Reproducible:** Todo basado en archivos compartidos

---

## 🔄 PRÓXIMOS PASOS

1. Crear config.py (compartido)
2. Crear raiz.py (captura ticks)
3. Crear martingala.py (gestor de rachas)
4. Crear estrategias.py (evalúa velas)
5. Crear checkpoint.py (registra y lanza)
6. Adaptar reproductor_velas.py (lee vela_formacion)
7. Crear panel.py (muestra stats)

¿Vamos implementando por partes?

