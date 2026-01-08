import pandas as pd
from ..core import dynamics, moving_avg
from ..compliance import rules
import logging

# Carrega o logger padrão
logger = logging.getLogger(__name__)

# Primeira parte, verifica o passo A da figura 2

def check_trip_composition(trip_share: dynamics.composition) -> list[str]:

    """
    Verificar a composição do percurso - Passo A da figura 2
    
    :param trip_share: Dicionário com a composição do percurso
    :return: Lista com textos descritivos das não conformidades
    """
    
    inconformidades: list[str] = []

    # Verificar porcentagem urbano x estrada
    porcentagem_urbano = 100 * (trip_share['distância urbano'] / trip_share['distância total'])

    if porcentagem_urbano < rules.TRIP_COMPOSITION['URBAN_MIN']:
        inconformidades.append(f'Percurso urbano abaixo de {rules.TRIP_COMPOSITION['URBAN_MIN']}% do total')
    elif porcentagem_urbano > rules.TRIP_COMPOSITION['URBAN_MAX']:
        inconformidades.append((f'Percurso urbano acima de {rules.TRIP_COMPOSITION['URBAN_MAX']}% do total'))
    
    # Verificar distância mínima do percurso estrada
    if trip_share['distância rural'] < rules.RURAL_DISTANCE_MIN:
        inconformidades.append(f'Distância do percurso rural abaixo de {rules.RURAL_DISTANCE_MIN} km')

    # Verificar a velocidade média urbana
    velocidade_media_urbana = trip_share['distância urbano'] / (trip_share['tempo urbano'] / 3600)

    if velocidade_media_urbana < rules.SPEED_AVERAGE['URBAN_MIN']:
        inconformidades.append(f'Velocidade média do percurso urbano abaixo de {rules.SPEED_AVERAGE['URBAN_MIN']} km/h')
    elif velocidade_media_urbana > rules.SPEED_AVERAGE['URBAN_MAX']:
        inconformidades.append(f'Velocidade média do percurso urbano acima de {rules.SPEED_AVERAGE['URBAN_MIN']} km/h')

    # Verificar tempo, proporção e quantidade de paradas no percurso urbano
    if trip_share['tempo de maior parada'] > rules.INDIVIDUAL_STOP_TIME_MAX:
        inconformidades.append(f'Parada com tempo superior a {rules.INDIVIDUAL_STOP_TIME_MAX / 60:.2f} minutos')

    porcentagem_tempo_parado_urbano = 100 * (trip_share['tempo total de paradas'] / trip_share['tempo urbano'])

    if porcentagem_tempo_parado_urbano < rules.STOP_TIME['URBAN_MIN']:
        inconformidades.append(f'Porcentagem do tempo de parada em percurso urbano inferior a {rules.STOP_TIME['URBAN_MIN']}')
    elif porcentagem_tempo_parado_urbano > rules.STOP_TIME['URBAN_MAX']:
        inconformidades.append(f'Porcentagem do tempo de parada em percurso urbano superior a {rules.STOP_TIME['URBAN_MAX']}')

    if trip_share['quantidade de paradas acima de 10s'] < 2:
        inconformidades.append('Quantidade insuficiente de paradas acima de 10 segundos')

    # Verificar velocidade máxima do percurso rural
    if trip_share['velocidade máxima'] > rules.SPEED_LIMITS['RURAL_MAX_ESTENDIDA']:
        inconformidades.append(f'Velocidade máxima do trajeto rural de {trip_share["velocidade máxima"]:.2f} km/h excede o limite \
                               de {rules.SPEED_LIMITS['RURAL_MAX_ESTENDIDA']} km/h')
        
    if trip_share['porcentagem tempo velocidade acima limite'] > rules.RURAL_TIME_MAX_ESTENDIDA:
        inconformidades.append(f'Tempo de velocidade estendida acima do limite de {rules.RURAL_TIME_MAX_ESTENDIDA} porcento')

    # Verificar tempo total de trajeto
    if (trip_share['tempo total'] / 60) < rules.DRIVE_TIME['MIN']:
        inconformidades.append(f'Tempo total de percurso inferior a {rules.DRIVE_TIME['MIN']} minutos')
    elif (trip_share['tempo total'] / 60) > rules.DRIVE_TIME['MAX']:
        inconformidades.append(f'Tempo total de percurso superior a {rules.DRIVE_TIME['MAX']} minutos')

    if len(inconformidades) == 0:
        inconformidades.append('ok')
    else:
        logger.warning('Não conformidade encontrada na composição do percurso')
    
    return inconformidades
    
def check_altitude(dados_altitude: dynamics.dados_altitude) -> str:

    """
    Verificar a altitude máxima do percurso - Passo A da figura 2
    
    :param dados_altitude: Dicionário com os dados de altitude
    :return: Retona str informando se a altitude é 'ok', 'estendida' ou 'inválida'
    """

    # Verificar altitude máxima
    if dados_altitude['altitude máxima'] > rules.ALTITUDE['MAX_ESTENDIDA']:
        logger.warning('Não conformidade encontrada nas altitudes do percurso')
        return 'inválida'
    elif dados_altitude['altitude máxima'] > rules.ALTITUDE['MAX']:
        return 'estendida'
    else:
        return 'ok'
    
def check_dif_altitude(dados_altitude: dynamics.dados_altitude) -> str:

    """
    Verifica a diferença de altitude inicial e final do trajeto
    
    :param dados_altitude: Dicionário com os dados de altitude
    :return: Retorna str informando status da diferença de altitude, se 'ok' ou 'acima'
    """
        
    # Verificar diferença de altitude inicial e final
    if dados_altitude['dif altitude inicial e final'] > rules.DIF_MAX_ALTITUDE_PONTO_INICIAL_FINAL:
        logger.warning('Não conformidade encontrada na diferença de altura do ponto inicial e final')
        return f'Diferença de altitude inicial e final maior \
                               que {rules.DIF_MAX_ALTITUDE_PONTO_INICIAL_FINAL}'
    else:
        return 'ok'
    
def check_temperaturas(df: pd.DataFrame, col_temperaturas: str) -> str:

    """
    Verifica as temperaturas do trajeto
    
    :param df: Data frame Pandas com os dados do ensaio ETR
    :param col_temperaturas: Nome da coluna com as informações das temperaturas do trajeto
    :return: Retorna str informando status das temperaturas, se 'ok', 'estendida' ou 'acima'
    """

    temperatura_max = pd.Series(df[col_temperaturas]).max()
    temperatura_min = pd.Series(df[col_temperaturas]).min()

    if temperatura_max > rules.TEMPERATURA['MAX_ESTENDIDA'] or temperatura_min < rules.TEMPERATURA['MIN_ESTENDIDA']:
        logger.warning('Não conformidade encontrada na temperatura do percurso')
        return 'inválida'
    elif temperatura_max > rules.TEMPERATURA['MAX'] or temperatura_min < rules.TEMPERATURA['MIN']:
        return 'estendida'
    else:
        return 'ok'
    
def check_cold_start(cold_trip: dynamics.percurso_frio) -> list[str]:
    
    inconformidades: list[str] = []

    if cold_trip['Velocidade máxima de partida a frio'] > rules.SPEED_LIMITS['URBAN_MAX']:
        inconformidades.append(f'Limite de velocidade de {rules.SPEED_LIMITS['URBAN_MAX']} excedido no trajeto de partida a frio')

    if cold_trip['Velocidade média partida a frio'] < rules.COLD_START_AVG_SPEED['MIN']:
        inconformidades.append(f'Velocidade média do trajeto em partida a frio inferior a {rules.COLD_START_AVG_SPEED['MIN']}')

    if cold_trip['Velocidade média partida a frio'] > rules.COLD_START_AVG_SPEED['MAX']:
        inconformidades.append(f'Velocidade média do trajeto em partida a frio superior a {rules.COLD_START_AVG_SPEED['MAX']}')

    if len(inconformidades) == 0:
        inconformidades.append('ok')
    else:
        logger.warning('Não conformidade encontrada na partida a frio')

    return inconformidades

# Segunda parte, verifica o passo B da figura 2
def check_dynamic(dinamica: dynamics.dinamica) -> list[str]:

    inconformidades: list[str] = []
    
    # Verifica quantidade de acelerações positivas
    if dinamica['aceleração positiva urbana'] < rules.MIN_ACELER_POSITIVAS:
        inconformidades.append(f'Acelerações positivas no trajeto urbano inferior a {rules.MIN_ACELER_POSITIVAS}')

    if dinamica['aceleração positiva rural'] < rules.MIN_ACELER_POSITIVAS:
        inconformidades.append(f'Acelerações positivas no trajeto rural inferior a {rules.MIN_ACELER_POSITIVAS}')

    # Verificar vapos (H.4.1)

    # Função de apoio para validação de vapos
    def vapos_aprovado(vk, vapos):
        if vk <= 74.6:
            if vapos > (0.136 * vk + 14.44):
                return False
        else:
            if vapos > (0.0742 * vk + 18.966):
                return False
        
        return True
    
    if not(vapos_aprovado(dinamica['vk urbano'], dinamica['v.apos[95] urbano'])):
        inconformidades.append('v.apos urbano inválido')
    
    if not(vapos_aprovado(dinamica['vk rural'], dinamica['v.apos[95] urbano'])):
        inconformidades.append('v.apos rural inválido')

    # Verificar RPA (H.4.2)

     # Função de apoio para validação de RPA
    def rpa_aprovado(vk, rpa):
        if vk <= 94.05:
            if rpa < (-0.0016 * vk + 0.1755):
                return False
        else:
            if rpa < 0.025:
                return False
        
        return True    
    
    if not(rpa_aprovado(dinamica['vk urbano'], dinamica['RPA urbano'])):
        inconformidades.append('RPA urbano inválido')
    
    if not(rpa_aprovado(dinamica['vk rural'], dinamica['RPA rural'])):
        inconformidades.append('RPA rural inválido')

    if len(inconformidades) == 0:
        inconformidades.append('ok')
    else:
        logger.warning('Não conformidade encontrada nas condições dinâmicas do percurso')
    
    return inconformidades
    
def check_ganho_altitude(ganho_altitude: float) -> str:

    if ganho_altitude < rules.GANHO_ALTITUDE_POSITIVO['MIN']:
        logger.warning('Não conformidade encontrada no ganho de altitude')
        return (f'Ganho de altitude inferior a {rules.GANHO_ALTITUDE_POSITIVO['MIN']} m/100km')
    elif ganho_altitude > rules.GANHO_ALTITUDE_POSITIVO['MAX']:
        logger.warning('Não conformidade encontrada no ganho de altitude')
        return (f'Ganho de altitude superior a {rules.GANHO_ALTITUDE_POSITIVO['MAX']} m/100km')
    else:
        return 'ok'
    
# Terceira parte, verifica o passo "C" da figura 2
def check_maws(lista_janelas: moving_avg.janela_classificada) -> list[str]:
    
    inconformidades: list[str] = []

    porcentagem_janelas_urbanas_aprovadas = 100 * (lista_janelas['urbanas aprovadas'] / lista_janelas['urbanas'])
    porcentagem_janelas_rurais_aprovadas = 100 * (lista_janelas['rurais aprovadas'] / lista_janelas['rurais'])

    if porcentagem_janelas_urbanas_aprovadas < 50:
        inconformidades.append('Janelas móveis urbanas aprovadas abaixo de 50 porcento')

    if porcentagem_janelas_rurais_aprovadas < 50:
        inconformidades.append('Janelas móveis rurais aprovadas abaixo de 50 porcento')

    if len(inconformidades) == 0:
        inconformidades.append('ok')
    else:
        logger.warning('Não conformidade encontrada nas MAWs')
    
    return inconformidades