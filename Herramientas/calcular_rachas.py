# calcular_rachas.py
"""
Calcular probabilidades de rachas largas de pérdidas
Útil para dimensionar martingala y validar Kelly
"""

import math
from scipy import stats
import numpy as np


def probabilidad_racha_perdidas(num_perdidas, win_rate):
    """
    Calcula probabilidad de tener N pérdidas consecutivas
    
    P(N pérdidas) = (1 - WR)^N
    
    Ejemplo: WR=68.5%, P(5 pérdidas) = 0.4^5 = 1.024%
    """
    prob_perdida = 1 - win_rate
    probabilidad = prob_perdida ** num_perdidas
    return probabilidad


def probabilidad_racha_en_N_operaciones(racha_length, num_operaciones, win_rate):
    """
    Probabilidad de tener AL MENOS una racha de N pérdidas 
    en M operaciones totales
    
    Usa aproximación: P(al menos 1 racha) ≈ 1 - (1 - P(una racha))^(M-N+1)
    """
    prob_una_racha = probabilidad_racha_perdidas(racha_length, win_rate)
    num_posiciones = num_operaciones - racha_length + 1
    
    if num_posiciones <= 0:
        return 0
    
    # Aproximación: probabilidad de al menos 1 racha
    prob_al_menos_una = 1 - (1 - prob_una_racha) ** num_posiciones
    
    return prob_al_menos_una


def simular_rachas(win_rate, num_operaciones, num_simulaciones=10000):
    """
    Simula operaciones y cuenta rachas máximas
    Más preciso que la fórmula para casos complejos
    """
    rachas_maximas = []
    
    for _ in range(num_simulaciones):
        # Generar resultados (1=gana, 0=pierde)
        resultados = np.random.rand(num_operaciones) < win_rate
        
        # Encontrar racha máxima de pérdidas
        racha_actual = 0
        racha_maxima = 0
        
        for resultado in resultados:
            if not resultado:  # Perdida
                racha_actual += 1
                racha_maxima = max(racha_maxima, racha_actual)
            else:  # Ganancia
                racha_actual = 0
        
        rachas_maximas.append(racha_maxima)
    
    return {
        'racha_promedio': np.mean(rachas_maximas),
        'racha_mediana': np.median(rachas_maximas),
        'racha_max': np.max(rachas_maximas),
        'racha_p95': np.percentile(rachas_maximas, 95),
        'racha_p99': np.percentile(rachas_maximas, 99),
    }


def tabla_rachas(win_rate, max_racha=10):
    """
    Muestra tabla de probabilidades para diferentes largos de racha
    """
    print("\n" + "="*80)
    print(f"PROBABILIDADES DE RACHAS DE PÉRDIDAS (WR={win_rate*100:.1f}%)")
    print("="*80)
    print(f"\n{'Racha':<10} {'Probabilidad':<20} {'1 en':<15} {'Porcentaje':<15}")
    print("-"*80)
    
    for racha in range(1, max_racha + 1):
        prob = probabilidad_racha_perdidas(racha, win_rate)
        uno_en = 1 / prob if prob > 0 else float('inf')
        
        if uno_en == float('inf'):
            uno_en_str = "∞"
        else:
            uno_en_str = f"1 en {uno_en:.0f}"
        
        print(f"{racha:<10} {prob:<20.6f} {uno_en_str:<15} {prob*100:<14.4f}%")


def comparar_win_rates(rachas_a_probar=[3, 5, 7, 10]):
    """
    Compara probabilidades para diferentes win rates
    """
    win_rates = [0.535, 0.55, 0.60, 0.685, 0.70, 0.75]
    
    print("\n" + "="*100)
    print("COMPARATIVA: PROBABILIDAD DE RACHAS SEGÚN WIN RATE")
    print("="*100)
    
    for win_rate in win_rates:
        print(f"\n📊 WR = {win_rate*100:.1f}%")
        print("-"*100)
        print(f"{'Racha':<10}", end='')
        for racha in rachas_a_probar:
            print(f"| {racha}-pérdidas", end='')
        print()
        print("-"*100)
        
        for racha in rachas_a_probar:
            prob = probabilidad_racha_perdidas(racha, win_rate)
            print(f"{racha:<10}", end='')
            print(f"| {prob*100:>8.4f}% (1 en {1/prob:.0f})", end='')
        print()


def analizar_martingala(win_rate, ladder, max_racha_permitida):
    """
    Analiza si la martingala es segura para el win rate
    
    Con WR y max_racha, calcula:
    - Probabilidad de golpear el límite
    - Pérdida máxima si golpea
    - Kelly criterion
    """
    print("\n" + "="*80)
    print(f"ANÁLISIS DE MARTINGALA (WR={win_rate*100:.1f}%)")
    print("="*80)
    
    print(f"\nLadder: {ladder}")
    print(f"Max racha permitida: {max_racha_permitida}")
    
    # Probabilidad de golpear el límite
    prob_golpear = probabilidad_racha_perdidas(max_racha_permitida + 1, win_rate)
    
    print(f"\n📊 Probabilidad de racha > {max_racha_permitida}: {prob_golpear*100:.4f}% (1 en {1/prob_golpear:.0f})")
    
    # Pérdida máxima si golpea
    perdida_max = sum(ladder[:max_racha_permitida])
    print(f"💰 Pérdida máxima si golpea: ${perdida_max:.2f}")
    
    # Kelly criterion
    kelly = (win_rate * 1.82 - 1) / 0.82  # Asumiendo payout 82%
    kelly_percentual = kelly * 100
    quarter_kelly = kelly / 4
    
    print(f"\n📈 KELLY CRITERION (payout 82%):")
    print(f"  Full Kelly: {kelly_percentual:.2f}% del balance")
    print(f"  1/4 Kelly (recomendado): {quarter_kelly*100:.2f}% del balance")
    
    print(f"\n  Ejemplo con balance $100:")
    print(f"    Full Kelly: ${100 * kelly:.2f} por operación")
    print(f"    1/4 Kelly: ${100 * quarter_kelly:.2f} por operación")
    
    # Recomendación
    print(f"\n✅ RECOMENDACIÓN:")
    print(f"  - Martingala es segura para racha de {max_racha_permitida}")
    print(f"  - Riesgo: 1 en {1/prob_golpear:.0f} operaciones")
    print(f"  - Cuando tengas {kelly_percentual:.1f}% balance extra, cambiar a Kelly")


def simular_trading_con_martingala(win_rate, balance_inicial, ladder, 
                                   max_racha, num_operaciones=1000, 
                                   num_simulaciones=100):
    """
    Simula trading con martingala y muestra resultados
    """
    print("\n" + "="*80)
    print(f"SIMULACIÓN: Trading con Martingala (WR={win_rate*100:.1f}%)")
    print("="*80)
    
    resultados = []
    
    for sim in range(num_simulaciones):
        balance = balance_inicial
        racha = 0
        
        for _ in range(num_operaciones):
            # Determinar resultado
            gana = np.random.rand() < win_rate
            
            # Calcular monto
            nivel = min(racha, len(ladder) - 1)
            monto = ladder[nivel]
            
            # Aplicar resultado
            if gana:
                balance += monto * 0.82
                racha = 0
            else:
                balance -= monto
                racha += 1
                
                # Resetear si golpea límite
                if racha > max_racha:
                    racha = 0
        
        resultados.append(balance)
    
    # Estadísticas
    resultados = np.array(resultados)
    
    print(f"\n💰 ESTADÍSTICAS DE BALANCE FINAL:")
    print(f"  Balance inicial:    ${balance_inicial:.2f}")
    print(f"  Balance promedio:   ${np.mean(resultados):.2f}")
    print(f"  Balance mediano:    ${np.median(resultados):.2f}")
    print(f"  Balance mínimo:     ${np.min(resultados):.2f}")
    print(f"  Balance máximo:     ${np.max(resultados):.2f}")
    print(f"  Desviación estándar: ${np.std(resultados):.2f}")
    
    # Porcentaje rentable
    rentable = np.sum(resultados > balance_inicial) / num_simulaciones * 100
    print(f"\n  % simulaciones rentables: {rentable:.1f}%")
    
    # Drawdown
    print(f"\n📉 DRAWDOWN:")
    drawdowns = (resultados - balance_inicial) / balance_inicial * 100
    print(f"  Drawdown promedio: {np.mean(drawdowns):.2f}%")
    print(f"  Drawdown máximo:   {np.min(drawdowns):.2f}%")
    print(f"  Drawdown p95:      {np.percentile(drawdowns, 5):.2f}%")


if __name__ == '__main__':
    print("\n" + "="*100)
    print("CALCULADORA DE RACHAS Y MARTINGALA")
    print("="*100)
    
    # Parámetros
    win_rate = 0.685  # 68.5% WR
    ladder = [2.0, 7.0, 27.0, 72.0, 144.0, 314.0, 688.0]
    max_racha = 6
    
    # Test 1: Tabla de rachas
    tabla_rachas(win_rate, max_racha=10)
    
    # Test 2: Comparativa de WR
    print("\n\n")
    comparar_win_rates(rachas_a_probar=[2, 3, 4, 5, 6, 7])
    
    # Test 3: Análisis de martingala
    print("\n\n")
    analizar_martingala(win_rate, ladder, max_racha)
    
    # Test 4: Simulación
    print("\n\n")
    simular_trading_con_martingala(
        win_rate=win_rate,
        balance_inicial=500.0,
        ladder=ladder,
        max_racha=max_racha,
        num_operaciones=100,
        num_simulaciones=1000
    )
    
    # Test 5: Rachas en simulación
    print("\n\n")
    stats = simular_rachas(win_rate, num_operaciones=100, num_simulaciones=10000)
    print("\n" + "="*80)
    print(f"SIMULACIÓN DE RACHAS ({win_rate*100:.1f}% WR, 100 operaciones)")
    print("="*80)
    print(f"Racha promedio máxima:  {stats['racha_promedio']:.2f}")
    print(f"Racha mediana máxima:   {stats['racha_mediana']:.2f}")
    print(f"Racha máxima observada: {stats['racha_max']:.0f}")
    print(f"Racha P95:              {stats['racha_p95']:.2f}")
    print(f"Racha P99:              {stats['racha_p99']:.2f}")
