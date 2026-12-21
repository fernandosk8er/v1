# 📊 MARTINGALA vs KELLY - GUÍA COMPLETA

## 🎯 RESUMEN EJECUTIVO

| Aspecto | Martingala | Kelly |
|---------|-----------|-------|
| **Propósito** | Recuperar pérdidas | Maximizar crecimiento |
| **Riesgo** | Alto (si falla racha) | Bajo (matemático) |
| **Fase** | Acumular capital | Capital establecido |
| **WR mínimo** | > 53.5% | > 53.5% |
| **Implementación** | Ahora | Después |

---

## 📈 FASE 1: MARTINGALA (Tu situación actual)

### ¿Qué es?
Estrategia donde aumentas apuesta después de cada pérdida, buscando recuperar.

### Ladder (tu configuración actual)
```
Nivel 0: $1.00   (ganas 0.87 si acierta, pierdes 1.00 si falla)
Nivel 1: $2.00
Nivel 2: $4.00
Nivel 3: $7.00
Nivel 4: $15.00
Nivel 5: $33.00  (CAPPED - máximo)
```

### ¿Cómo funciona?

**Ejemplo: Racha de 3 pérdidas + 1 ganancia**

```
Op1: PIERDE $1.00  → Racha=1, próximo monto=$2.00
Op2: PIERDE $2.00  → Racha=2, próximo monto=$4.00
Op3: PIERDE $4.00  → Racha=3, próximo monto=$7.00
Op4: GANA   $7.00  → Racha=0, próximo monto=$1.00

Resultado neto: -1 - 2 - 4 + 7*0.87 = -1 - 2 - 4 + 6.09 = -0.91
```

**Con WR=60%**, esperarías más ganancias que eso.

### Ventajas de Martingala

✅ Recupera pérdidas rápidamente
✅ Fácil implementar
✅ Psicológicamente satisfactoria (ver ganancias)
✅ Ideal para acumular capital inicial

### Desventajas de Martingala

❌ Riesgo de racha larga de pérdidas
❌ Puede quebrar si racha > 5-6 pérdidas
❌ No es óptimo matemáticamente
❌ Requiere capital suficiente

---

## 💹 PROBABILIDADES DE RACHAS LARGAS

### Con WR = 60% (bueno)

```
Racha de 2 pérdidas: 16.00% (1 en 6.25 ops)
Racha de 3 pérdidas: 6.40% (1 en 15.6 ops)
Racha de 4 pérdidas: 2.56% (1 en 39.1 ops)
Racha de 5 pérdidas: 1.02% (1 en 97.7 ops)
Racha de 6 pérdidas: 0.41% (1 en 244.1 ops)
Racha de 7 pérdidas: 0.16% (1 en 610.3 ops)
```

### Con WR = 53.5% (break-even)

```
Racha de 2 pérdidas: 21.62% (1 en 4.6 ops)
Racha de 3 pérdidas: 10.05% (1 en 9.9 ops)
Racha de 4 pérdidas: 4.67% (1 en 21.4 ops)
Racha de 5 pérdidas: 2.17% (1 en 46.1 ops)
Racha de 6 pérdidas: 1.01% (1 en 99.0 ops)
Racha de 7 pérdidas: 0.47% (1 en 213.0 ops)
```

---

## ⚠️ MARTINGALA CON TU LADDER

Con ladder [1, 2, 4, 7, 15, 33] y max_racha=5:

### Pérdida máxima si golpeas
```
Nivel 0: $1.00
Nivel 1: $2.00
Nivel 2: $4.00
Nivel 3: $7.00
Nivel 4: $15.00
Nivel 5: $33.00 (RESETEA acá)
────────────────
Total: $62.00
```

**Interpretación:**
- Si tienes racha de 6 pérdidas, pierdes $62
- Probabilidad: 1 en ~100 operaciones (1%)
- Con balance $500, es riesgo manejable

### Recomendación de Capital para Martingala

```
Balance mínimo = Pérdida máxima × 10

En tu caso:
Balance mínimo = $62 × 10 = $620

Recomendado:
Balance prudente = $62 × 15-20 = $930-$1240
```

---

## 💎 FASE 2: KELLY CRITERION (Para después)

### ¿Qué es?

Fórmula matemática para determinar % óptimo del capital a arriesgar por operación.

**Fórmula:**
```
Kelly % = (WR × Payout - 1) / (Payout - 1)

Con WR=60%, Payout=87% (1.87x):
Kelly % = (0.60 × 1.87 - 1) / (1.87 - 1)
Kelly % = (1.122 - 1) / 0.87
Kelly % = 0.122 / 0.87
Kelly % = 14.02%
```

### Interpretación

**Kelly 14.02% significa:**
- Con balance $500: arriesgar $70.10 por operación
- Con balance $1000: arriesgar $140.20 por operación

### Kelly vs Martingala

| Métrica | Martingala | Kelly |
|---------|-----------|-------|
| **Crecimiento esperado** | Lento (comisiones) | Exponencial |
| **Risk/Reward** | Alto/Medio | Óptimo |
| **Drawdown máximo** | -10% a -30% | -5% a -15% |
| **Capital inicial** | $500-1000 | $2000+ |
| **Seguridad** | Media | Alta |

### Kelly en práctica

Normalmente usas **QUARTER-KELLY** (25% de Kelly) por conservador:

```
Kelly completo: 14.02%
Quarter-Kelly:  14.02% / 4 = 3.51%

Con balance $500:
Quarter-Kelly = $500 × 0.0351 = $17.55 por operación
```

---

## 🔄 MIGRACIÓN: MARTINGALA → KELLY

### Fase 1: AHORA (Martingala)

**Meta:** Llegar a $1000-2000 de capital

```
Ladder:           [1, 2, 4, 7, 15, 33]
Max racha:        5
Reset automático: Sí
Esperado:         +5-10% mensual
```

### Fase 2: INTERMEDIA ($1000-2000)

**Meta:** Validar que WR > 55%

```
Cambiar a:        Martingala conservadora + Kelly hibrid
Ladder:           [0.5, 1, 2, 4, 7, 15]
Max racha:        4
Monto base:       Quarter-Kelly (3-4%)
Esperado:         +10-20% mensual
```

### Fase 3: FINAL ($2000+)

**Meta:** Full Kelly

```
Cambiar a:        Pure Kelly (Full o Half-Kelly)
Monto por op:     3-7% del capital
No martingala:    Sobreescribe Kelly
Esperado:         +20-50% mensual (con volatilidad)
```

---

## 📊 SIMULACIÓN: TU ESCENARIO

### Martingala con WR=60%, Balance=$500

```
Operación 1:  GANA  $1.00   → Balance: $501.00
Operación 2:  GANA  $1.00   → Balance: $502.00
Operación 3:  FALLO -$1.00  → Balance: $501.00
Operación 4:  FALLO -$2.00  → Balance: $499.00
Operación 5:  GANA  $4.00   → Balance: $503.00
Operación 6:  GANA  $1.00   → Balance: $504.00
Operación 7:  GANA  $1.00   → Balance: $505.00
Operación 8:  FALLO -$1.00  → Balance: $504.00
...

Después de 100 ops (con WR 60%):
Balance esperado: ~$510-520
Ganancia: +2-4%
```

### Kelly con WR=60%, Balance=$500

```
Quarter-Kelly monto = $500 × 0.0351 = $17.55

Operación 1:  GANA  $17.55×0.87  → Balance: $515.24
Operación 2:  GANA  $15.24×0.87  → Balance: $528.52
Operación 3:  FALLO -$17.55      → Balance: $510.97
Operación 4:  GANA  $17.96×0.87  → Balance: $526.63
...

Después de 100 ops (con WR 60%):
Balance esperado: ~$850-1200
Ganancia: +70-140%
```

---

## 🎲 CÓMO CALCULAR RACHAS TÚ MISMO

### Fórmula simple

```
P(racha de N pérdidas) = (1 - WR)^N

Ejemplo: WR=60%
P(5 pérdidas) = (1 - 0.60)^5
P(5 pérdidas) = 0.40^5
P(5 pérdidas) = 0.01024 = 1.024%
```

### Con tu calculadora `calcular_rachas.py`

```bash
# Ejecuta el script
python calcular_rachas.py

# Te muestra:
# - Tabla de rachas
# - Comparativa entre WR
# - Análisis de martingala
# - Simulación de trading
```

---

## ✅ CHECKLIST: TU IMPLEMENTACIÓN

### AHORA (Martingala)

- [ ] Balance entre $500-1000
- [ ] WR comprobado > 55%
- [ ] Ladder: [1, 2, 4, 7, 15, 33]
- [ ] Max racha: 5
- [ ] Documentar cada mes: Balance, WR, operaciones

### CUANDO TENGAS $1000-2000

- [ ] Calcular Kelly: (WR × 1.87 - 1) / 0.87
- [ ] Quarter-Kelly: Kelly / 4
- [ ] Cambiar a hibrid (Martingala + Kelly)

### CUANDO TENGAS $2000+

- [ ] Evaluar Full Kelly o Half-Kelly
- [ ] Mantener drawdown < 5%
- [ ] Apuntar a +20% mensual

---

## 📝 PARÁMETROS DE MARTINGALA POR ESTRATEGIA

Tu configuración en `config.py`:

```python
ESTRATEGIAS_CONFIG = {
    "normal": {
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0, 33.0],
            "max_nivel": 5,      # Usar índices 0-5
            "max_racha": 3,      # Resetear después de 3 pérdidas
        }
    },
    "conservador": {
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0],
            "max_nivel": 4,      # Más conservador
            "max_racha": 2,      # Resetea antes
        }
    },
    "fuerza": {
        "martingala": {
            "monto_base": 1.0,
            "ladder": [1.0, 2.0, 4.0, 7.0, 15.0, 33.0],
            "max_nivel": 5,
            "max_racha": 5,      # Más agresiva
        }
    }
}
```

---

## 🔐 REGLA DE ORO

```
Nunca arriesgues más del 10% de tu balance en una operación (martingala)
Cuando uses Kelly, nunca arriesgues más del 10-15% tampoco
```

---

## 📚 REFERENCIAS

- Kelly Criterion: https://en.wikipedia.org/wiki/Kelly_criterion
- Martingale (concept): https://en.wikipedia.org/wiki/Martingale_(probability_theory)
- Probability of ruin: https://en.wikipedia.org/wiki/Gambler's_ruin

---

**RESUMEN:**

1. **Ahora**: Usa Martingala con ladder [1, 2, 4, 7, 15, 33], max_racha=5
2. **Después**: Calcula Kelly cuando tengas $2000+
3. **Sempre**: Monitorea WR, documenta resultados, sé paciente

¿Necesitas que recalcule algo para tus valores específicos de martingala?

