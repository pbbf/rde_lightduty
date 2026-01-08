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
    n_acel_urb = 0
    n_acel_rur = 0
    dist_urb = 0
    dist_rur = 0
    nk_urb = 0
    nk_rur = 0
    vk_urb = 0
    vk_rur = 0
    vapos_urb = []
    vapos_rur = []
    apos95_urb = 0
    apos95_rur = 0
    rpa_urb = 0
    rpa_rur = 0
    index_coluna_velocidade = df.columns.get_loc(col_velocidade)

    for i in df.index:
        if i == 0:
            va = 0
        else:
            va = df.iat[i-1, index_coluna_velocidade]
        if i == (df.shape[0] - 1):
            vp = 0
        else:
            vp = df.iat[i+1, index_coluna_velocidade]
        vi = df.iat[i, index_coluna_velocidade]
        di = vi / 3.6
        ai = (vp - va) / (2 * 3.6)
        av = (vi * ai) / 3.6
        if vi <= rules.SPEED_LIMITS['URBAN_MAX']:
            nk_urb += 1
            vk_urb += vi
            dist_urb += di
            if ai > 0.1:
                n_acel_urb += 1
                vapos_urb.append(av)
            elif ai == 0.1:
                vapos_urb.append(av)
        elif vi <= rules.SPEED_LIMITS['RURAL_MAX_ESTENDIDA']: # Aqui temos um problema na revisão da norma, que no item H.3.1.3 manteve a velocidade rural máxima como 110 km/h e não 120 km/h
            nk_rur += 1
            vk_rur += vi
            dist_rur += di
            if ai > 0.1:
                n_acel_rur += 1
                vapos_rur.append(av)
            elif ai == 0.1:
                vapos_rur.append(av)
    else:
        vk_urb = vk_urb / nk_urb
        vk_rur = vk_rur / nk_rur
        apos95_urb = np.percentile(vapos_urb,95)
        apos95_rur = np.percentile(vapos_rur,95)
        rpa_urb = np.sum(vapos_urb) / dist_urb
        rpa_rur = np.sum(vapos_rur) / dist_rur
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

    dist_urb = 0
    dist_rur = 0
    dist_ext = 0
    dist_total = 0
    temp_urb = 0
    temp_rur = 0
    temp_ext = 0
    temp_total = 0
    temp_parada = 0
    paradas = []
    paradas_acima_10 = 0
    andando = False
    velocidade_max = 0

    #Laço para verificar composição do percurso
    for i in df.index:
        velocidade = df[col_velocidade][i]
        if velocidade > velocidade_max:
            velocidade_max = velocidade
        if velocidade < rules.IDLE_SPEED_THRESHOLD:
            temp_parada += 1
            andando = False
        elif velocidade <= rules.SPEED_LIMITS['URBAN_MAX']:
            dist_urb += velocidade / 3.6
            temp_urb += 1
            if not andando:
                paradas.append(temp_parada)
                temp_parada = 0
                andando = True
        elif velocidade <= rules.SPEED_LIMITS['RURAL_MAX']:
            dist_rur += velocidade / 3.6
            temp_rur += 1
        else:
            dist_rur += velocidade / 3.6
            dist_ext += velocidade / 3.6
            temp_rur += 1
            temp_ext += 1
    else:
        paradas.append(temp_parada)
        dist_urb = dist_urb / 1000
        dist_rur = dist_rur / 1000
        dist_ext = dist_ext / 1000
        dist_total = dist_urb + dist_rur
        temp_urb += np.sum(paradas)
        temp_total = temp_urb + temp_rur
        Paradas = pd.Series(paradas)
        paradas_acima_10 = len(Paradas[Paradas >= 10])

    return {'distância total': dist_total, 'distância urbano': dist_urb, 'distância rural': dist_rur,
            'tempo total': temp_total, 'tempo urbano': temp_urb, 'tempo rural': temp_rur,
            'tempo total de paradas': np.sum(paradas), 'tempo de maior parada': np.max(paradas),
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

    dev_urbano = 0
    dev_estrada = 0
    dice_urbano = 0
    dice_estrada = 0

    for i in df[df[col_velocidade] >= rules.IDLE_SPEED_THRESHOLD].index:
        ice_ligado = df[coluna_status_ice][i]
        velocidade = df[col_velocidade][i]
        if not(ice_ligado) and velocidade > rules.SPEED_LIMITS['URBAN_MAX']:
            dev_estrada += velocidade / 3.6
        elif not(ice_ligado) and velocidade <= rules.SPEED_LIMITS['URBAN_MAX']:
            dev_urbano += velocidade / 3.6
        elif ice_ligado and velocidade > rules.SPEED_LIMITS['URBAN_MAX']:
            dice_estrada += velocidade / 3.6
        else:
            dice_urbano += velocidade / 3.6
    else:
        return {'Distância urbana em modo combustão': dice_urbano / 1000, 'Distância estrada em modo combustão': dice_estrada / 1000,
                'Distância urbana em modo elétrico': dev_urbano / 1000, 'Distância estrada em modo elétrico': dev_estrada / 1000}
    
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