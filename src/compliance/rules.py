"""
Este arquivo contém as definições de constantes e tolerâncias dos ensaio ETR,
conforme a norma ABNT NBR 17011 - 2025
"""

# Definições de Velocidade (km/h)
# Confome item 5.4.3, 5.4.4 e 5.4.6
SPEED_LIMITS = {
    'URBAN_MAX': 60.0,
    'RURAL_MAX': 110.0,
    'RURAL_MAX_ESTENDIDA': 120.0
}

RURAL_TIME_MAX_ESTENDIDA = 3.0 # Porcentagem do tempo da condução rural


# Requisitos de Composição do Percurso (Distância %)
# Conforme item 5.4.5 e 5.4.9
TRIP_COMPOSITION = {
    'URBAN_MIN': 55.0,    # 65% - 10%
    'URBAN_MAX': 75.0, # 65% + 10%
    'RURAL_MIN': 25.0,    # 35% - 10%
    'RURAL_MAX': 45.0  # 35% + 10%
}

RURAL_DISTANCE_MIN = 16.0 # Distância em km

# Requisitos de velocidade média e tempo de parada
# Confome item 5.4.6
SPEED_AVERAGE = {
    'URBAN_MIN': 15.0,
    'URBAN_MAX': 40.0,
}

STOP_TIME = {
    'URBAN_MIN': 6.0, # Porcentagem mínimo do tempo de paradas em trajeto urbano
    'URBAN_MAX': 30.0 # Porcentagem máximo do tempo de paradas em trajeto urbano
    }

INDIVIDUAL_STOP_TIME_MAX = 300.0 # Tempo em segundos

# Requisitos de temperatura e altitude do ensaio
# Item 5.1
ALTITUDE = {
    'MAX': 1000.0,
    'MAX_ESTENDIDA': 1300.0
}

TEMPERATURA = {
    'MIN': 15.0,
    'MAX': 35.0,
    'MIN_ESTENDIDA': 10.0,
    'MAX_ESTENDIDA': 40.0
}

# Tolerância para considerar o veículo parado (km/h)
IDLE_SPEED_THRESHOLD = 1.0

# Requisitos de tempo de percurso
# Conforme item 5.4.7
DRIVE_TIME = {
    'MIN': 60, # Tempo em minutos
    'MAX': 120 # Tempo em minutos
    }

# Requisitos de ganho de altitude e pontos inicial x final
# Conforme item 5.4.8
GANHO_ALTITUDE_POSITIVO = {
    'MIN': 600.0, # Em m/100km
    'MAX': 1200.0
}

DIF_MAX_ALTITUDE_PONTO_INICIAL_FINAL = 100.0

# Requisitos de partida a frio
# Conforme item 5.4.10 e D.4
COLD_START_AVG_SPEED = {
    'MIN': 15.0,
    'MAX': 40.0
}

TEMP_MAX_ARREFECIMENTO = 70.0 # Tempeatura em °C do líquido de arrefecimento

TEMPO_MAX_COLD_START = 5.0 * 60 # Tempo em segundos

# Critério de determinação de parada do motor
# Conforme item 
RPM_MOTOR = 50.0
FLOW_MIN = 3.0 / 3600 # Em kg/s (divisão de 3600 para converter de kg/h)
FLOW_IDLE = 0.15 # Porcentagem do fluxo em marcha lenta

# Fatores de determinação de valores finais
# Confome item F.2

RFL1 = 1.2
RFL2 = 1.25
A1 = (RFL2 - 1) / (RFL2 * (RFL1 - RFL2))
B1 = 1 - A1 * RFL1

# Fatores para MAW's
# Conforme item E
VP1 = 25.82
VP2 = 41.03
VP3 = 120.0
FCP1 = 1.2

TOL_1H_URBAN = 45
TOL_1H_RURAL = 40
TOL_1L_ICE = 25
TOL_1L_HEV = 50
TOL_1L_PHEV = 100

# Dados de condições dinâmicas
# Conforme anexo H

MIN_ACELER_POSITIVAS = 100

VK_MAX = 74.6