import numpy as np
import pandas as pd
from typing import TypedDict
from ..compliance import rules

#Tipo padrão do dicionário contendo informações dinâmicas do ensaio de RDE
dinamica = TypedDict('dinamica', 
                     {'vk urbano': float, 'vk rural': float, 'v.apos[95] urbano': float,
                      'v.apos[95] rural': float, 'aceleração positiva urbana': int,
                      'aceleração positiva rural': int, 'RPA urbano': float, 'RPA rural': float})

def dinamica_rde(df: pd.DataFrame, col_velocidade: str) -> dinamica:

    """
    Verificação da dinâmica do percurso - Anexo H da norma
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :return: Retorna dicionário Python com os dados requisitados no Anexo H calculados.
    """
    
    vk_urb = (df[df[col_velocidade] <= rules.SPEED_LIMITS['URBAN_MAX']][col_velocidade].sum() /
              df[df[col_velocidade] <= rules.SPEED_LIMITS['URBAN_MAX']][col_velocidade].count())
    vk_rur = (df[(df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']) & (df[col_velocidade] <= rules.SPEED_LIMITS['RURAL_MAX_ESTENDIDA'])][col_velocidade].sum() /
              df[(df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']) & (df[col_velocidade] <= rules.SPEED_LIMITS['RURAL_MAX_ESTENDIDA'])][col_velocidade].count())
    # Rotaciona os dados de velocidade a fim de calcular a subtração contida na fórmula de aceleração em H.3.1.2
    # O 'fillna(0.0) insere os zeros, conforme nota desta mesma fórmula
    vel_anterior = df[col_velocidade].shift(periods=1).fillna(0.0)
    vel_posterior = df[col_velocidade].shift(periods=-1).fillna(0.0)
    acel = (vel_posterior - vel_anterior) / (2 * 3.6)
    # Acelerações abaixo de 0.1 m/s² são descartadas
    acel_pos = acel.transform(lambda x: np.float64('NaN') if x < 0.1 else x)
    vapos = (df[col_velocidade] * acel_pos) / 3.6
    # Series de apoio para auxiliar a classificar as acelerações em rurais ou urbanas
    selecionar_urbano = df[col_velocidade].transform(lambda x: np.float64('NaN') if x > rules.SPEED_LIMITS['URBAN_MAX'] else 1.0)
    selecionar_rural = df[col_velocidade].transform(lambda x: np.float64('NaN') if x <= rules.SPEED_LIMITS['URBAN_MAX'] else 1.0)
    acel_urb = (acel_pos * selecionar_urbano).dropna()
    n_acel_urb = acel_urb[acel_urb > 0.1].count()
    acel_rural = (acel_pos * selecionar_rural).dropna()
    n_acel_rur = acel_rural[acel_rural > 0.1].count()
    vapos_urbano = (vapos * selecionar_urbano).dropna()
    vapos_rural = (vapos * selecionar_rural).dropna()
    apos95_urb = np.percentile(vapos_urbano,95)
    apos95_rur = np.percentile(vapos_rural,95)
    rpa_urb = 3.6 * vapos_urbano.sum() / df[df[col_velocidade] <= rules.SPEED_LIMITS['URBAN_MAX']][col_velocidade].sum()
    rpa_rur = (3.6 * vapos_rural.sum() /
               df[(df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']) & (df[col_velocidade] <= rules.SPEED_LIMITS['RURAL_MAX_ESTENDIDA'])][col_velocidade].sum())
    
    return {'vk urbano': vk_urb, 'vk rural': vk_rur, 'v.apos[95] urbano': apos95_urb,
            'v.apos[95] rural': apos95_rur, 'aceleração positiva urbana': n_acel_urb,
            'aceleração positiva rural': n_acel_rur, 'RPA urbano':rpa_urb,  'RPA rural':rpa_rur}
    
#Tipo padrão do dicionário contendo informações sobre a composição do percuso
composition = TypedDict('composition',
                        {'distância total': float, 'distância urbano': float, 'distância rural': float,
                         'tempo total': int, 'tempo urbano': int, 'tempo rural': int,
                         'tempo total de paradas': int, 'tempo de maior parada': int,
                         'quantidade de paradas acima de 10s': int, 'velocidade máxima': float,
                         'porcentagem tempo velocidade acima limite': float})

def comp_percurso(df: pd.DataFrame, col_velocidade: str) -> composition:

    """
    Determina a composição do percurso
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :return: Retorna dicionário Python com os dados de composição do percurso
    """

    dist_urb = (df[(df[col_velocidade] > rules.IDLE_SPEED_THRESHOLD) &
                   (df[col_velocidade] <= rules.SPEED_LIMITS['URBAN_MAX'])][col_velocidade].sum() / 3600) # 3.6 * 1000
    dist_rur = df[df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']][col_velocidade].sum() / 3600
    temp_total = df[col_velocidade].count()
    temp_rur = df[df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']][col_velocidade].count()
    temp_ext = df[df[col_velocidade] > rules.SPEED_LIMITS['RURAL_MAX']][col_velocidade].count()
    velocidade_max = df[col_velocidade].max()
    # Para encontrar as paradas, primeiro transformei todas as velocidades "paradas" em zero
    # Então realizei a soma acumulada - Todo valor que se repetir, significa que não houve incremento
    # de velocidade, logo o veículo está parado
    qtd_acumulado = df[col_velocidade].transform(lambda x: 0.0 if x < rules.IDLE_SPEED_THRESHOLD else x).cumsum().value_counts()
    paradas = qtd_acumulado[qtd_acumulado > 1] - 1 # Para ser uma parada, o valor tem que se repetir mais de uma vez
    temp_paradas_total = paradas.sum()
    max_parada = paradas.max()
    paradas_acima_10 = paradas[paradas > 10].size
    # Mais alguns resultados faltantes...
    dist_total = dist_urb + dist_rur
    temp_urb = temp_total - temp_rur

    return {'distância total': dist_total, 'distância urbano': dist_urb, 'distância rural': dist_rur,
            'tempo total': temp_total, 'tempo urbano': temp_urb, 'tempo rural': temp_rur,
            'tempo total de paradas': temp_paradas_total, 'tempo de maior parada': max_parada,
            'quantidade de paradas acima de 10s': paradas_acima_10, 'velocidade máxima': velocidade_max,
            'porcentagem tempo velocidade acima limite': 100 * (temp_ext / temp_rur)}

#Tipo padrão do dicionário contendo informações sobre as altitudes do trajeto
dados_altitude = TypedDict('dados_altitude',
                        {'altitude máxima': float,
                         'altitude mínima': float,
                         'dif altitude inicial e final': float})

def altitudes(df: pd.DataFrame, coluna_altitudes: str) -> dados_altitude:

    """
    Verificação das altitudes do trajeto
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param coluna_altitudes: Nome da coluna no DF com os dados de altitude do GPS
    :return: Dados de altitude máxima e diferença de altitudes inicial e final
    """

    altitude_inicial = df[coluna_altitudes][0]
    altitude_final = df[coluna_altitudes][df.shape[0] - 1]
    altitude_max = pd.Series(df[coluna_altitudes]).max()
    altitude_min = pd.Series(df[coluna_altitudes]).min()

    return {'altitude máxima': altitude_max, 'altitude mínima': altitude_min,
            'dif altitude inicial e final': abs(altitude_final - altitude_inicial)}


def ganho_cota(df: pd.DataFrame, col_velocidade: str, col_altitude: str) -> float:

    """
    Ganho de cota positivo acumulado para um percurso - Calculado conforme Anexo I
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :param col_altitude: Nome da coluna no Data Frame contendo as altitudes do percurso, registradas pelo GPS
    :return: Valor do ganho de cota positivo do percurso
    """

    #Criar uma vista da coluna de altitudes para facilitar chamada no método
    altitudes = df[col_altitude]
    #Início dos procedimentos de cálculo de ganho
    d = 0
    d0 = 0
    d1 = 0
    h0 = altitudes.loc[0]
    h1 = 0
    hint = 0
    hsm = 0
    corrigidos = []
    ganho = 0
    #Criação de uma lista com os valores discretos de d (0,1,2,3,...), ho, h1 e hint
    for i in df.index:
        d1 += df[col_velocidade][i] / 3.6
        if d1 - d0 >= 1 or (i == df.shape[0] - 1 and d > d0):
            h1 = altitudes.loc[i]
            while d < d1:
                hint = h0 + ((h1-h0) / (d1 - d0)) * (d - d0)
                itens = [d,d0,d1,h0,h1,hint]
                corrigidos.append(itens)
                d += 1
            h0 = h1
            d0 = d1
    else:
        de = len(corrigidos) - 1
        hda = corrigidos[0][5]
        hde = corrigidos[de][5]
        #acréscimo dos valores de alisamento de dados RoadGrade1 e hint,sm
        for j in range(de+1):
            if j <= 200:
                rd = (corrigidos[j+200][5] - hda) / (j+200)
            elif j <= (de - 200):
                rd = (corrigidos[j+200][5] - corrigidos[j-200][5]) / 400
            else:
                rd = (hde - corrigidos[j-200][5]) / (de + 200 - j)
            if j == 0:
                hsm = corrigidos[0][5] + rd
            else:
                hsm = hsm + rd
            corrigidos[j].append(rd)
            corrigidos[j].append(hsm)
        else:
            hda = corrigidos[0][7]
            hde = corrigidos[de][7]
            #calculo de RoadGrade2 já somando os valores positivos
            for j in range(de+1):
                if j <= 200:
                    rd = (corrigidos[j+200][7] - hda) / (j+200)
                elif j <= (de - 200):
                    rd = (corrigidos[j+200][7] - corrigidos[j-200][7]) / 400
                else:
                    rd = (hde - corrigidos[j-200][7]) / (de + 200 - j)
                corrigidos[j].append(rd)
                if rd > 0:
                    ganho += rd
    return (ganho * 100) / (d1 / 1000)

#Tipo padrão do dicionário contendo informações sobre o percurso em partida a frio
percurso_frio = TypedDict('percurso_frio',
                          {'Velocidade média partida a frio': float,
                           'Velocidade máxima de partida a frio': float,
                           'Temperatura máxima de arrefecimento': float,
                           'Distância de partida a frio': float,
                           'Tempo da partida a frio': int})

def partida_frio(df: pd.DataFrame, col_velocidade: str, col_temp_arrefecimento: str) -> percurso_frio:

    """
    Docstring for partida_frio
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :param col_temp_arrefecimento: Nome da coluna no Data Frame contendo as temperaturas do líquido de arrefecimento
    :return: Retorna dicionário Python com os dados de percurso da partida a frio
    """

    #Variáveis internas
    dist_frio = 0
    tempo_frio = 0
    vmax_frio = 0
    vmed_frio = 0
    temperatura_arrefecimento = 0
    #Laço de verificação de condição de fim
    for i in df.index:
        if temperatura_arrefecimento < df[col_temp_arrefecimento][i]:
            temperatura_arrefecimento = df[col_temp_arrefecimento][i]
        #Encerra se temperatura de arrefecimento >=70 ou 5 min.
        if (tempo_frio >= rules.TEMPO_MAX_COLD_START or
            df[col_temp_arrefecimento][i] >= rules.TEMP_MAX_ARREFECIMENTO):
            break
        tempo_frio += 1
        if df[col_velocidade][i] >= rules.IDLE_SPEED_THRESHOLD:
            dist_frio += df[col_velocidade][i] / 3.6
        if df[col_velocidade][i] > vmax_frio:
            vmax_frio = df[col_velocidade][i]

    vmed_frio = (dist_frio / tempo_frio) * 3.6
    return {'Velocidade média partida a frio': vmed_frio, 'Velocidade máxima de partida a frio': vmax_frio,
            'Temperatura máxima de arrefecimento': temperatura_arrefecimento, 'Distância de partida a frio': dist_frio/1000,
            'Tempo da partida a frio': tempo_frio}

#Tipo padrão do dicionário contendo informações sobre a divisão de modo elétrico e combustão no percurso, para VEH e PHEV
share_electric = TypedDict('share_electric',
                          {'Distância urbana em modo combustão': float,
                           'Distância estrada em modo combustão': float,
                           'Distância urbana em modo elétrico': float,
                           'Distância estrada em modo elétrico': float})

def shareEV(df: pd.DataFrame, col_velocidade: str, coluna_status_ice: str=None) -> share_electric:

    """
    Determina quanto o veículo rodou em modo elétrico e quanto em modo combustão
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :param coluna_status_ice: Nome da coluna no Data Frame contendo o status de funcionamento do ICE
    :return: Distâncias de uso em modo elétrico e modo combustão do veículo
    """

    dice_urbano = (df[(df[col_velocidade] <= rules.SPEED_LIMITS['URBAN_MAX']) &
                      (df[coluna_status_ice]) & (df[col_velocidade] > rules.IDLE_SPEED_THRESHOLD)][col_velocidade].sum() / (3.6 * 1000))
    
    dice_estrada = df[(df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']) & (df[coluna_status_ice])][col_velocidade].sum() / (3.6 * 1000)

    dev_urbano = ((df[(df[col_velocidade] <= rules.SPEED_LIMITS['URBAN_MAX']) &
                      (df[col_velocidade] > rules.IDLE_SPEED_THRESHOLD)][col_velocidade].sum() / (3.6 * 1000)) - dice_urbano)
    
    dev_estrada = (df[df[col_velocidade] > rules.SPEED_LIMITS['URBAN_MAX']][col_velocidade].sum() / (3.6 * 1000)) - dice_estrada


    return {'Distância urbana em modo combustão': dice_urbano,
            'Distância estrada em modo combustão': dice_estrada,
            'Distância urbana em modo elétrico': dev_urbano,
            'Distância estrada em modo elétrico': dev_estrada}
    
def temperaturas(df: pd.DataFrame, col_altitudes: str) -> dict:

    """
    Determina os valores mínimos e máximos das temperaturas do trajeto
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_altitudes: Nome da coluna no Data Frame contendo as temperaturas do percurso
    :return: Dicionário com a 'temperatura mínima' e a 'temperatura máxima'
    """
    
    temperatura_minima = pd.Series(df[col_altitudes]).min()
    temperatura_máxima = pd.Series(df[col_altitudes]).max()

    return {'temperatura mínima': temperatura_minima,
            'temperatura máxima': temperatura_máxima}