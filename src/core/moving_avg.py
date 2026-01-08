from typing import List, Iterable, TypedDict, Callable
import pandas as pd
from ..compliance import rules
from ..core import emissions

def curva_co2(mf2: float, mf3: float) -> Callable[[float], float]:

    """
    Retorna uma função que indica a emissão específica para cada
    velocidade que lhe for informada
    
    :param mf2: Massa específica de CO2 da fase 2 do ensaio de referência
    :param mf3: Massa específica de CO2 da fase 3 do ensaio de referência
    :return: Retorna uma função cujo parâmetro de entrada é uma velocidade, e ela
    retorna o valor de emissão específica de referência para essa velocidade.
    """

    m = (mf3 - mf2 * rules.FCP1) / (rules.VP2 - rules.VP1)
    resp = lambda x: m * x - m * rules.VP2 + mf3 if x < rules.VP2 else mf3
    return resp

#Tipo padrão do dicionário contendo informações das janelas móveis de CO2
janela = TypedDict('janela', {'vel. média': float, 'Massa de CO2': float, 'Massa específica CO2': float})

def gerar_janelas(df: pd.DataFrame, col_velocidade: str, col_conc_co2: str, col_fluxo: str,
                  massa_f2f3: float, combustível: str, ordem_reversa: chr = 'n') -> List[janela]:
    
    """
    Função para gerar uma lista com as janelas - Cada janela será representada como um dicionário:
    {'vel. média': vm, 'massa de CO2': MCO2, 'massa específica de CO2': mCO2}
    O retorno da função será uma lista contendo todas as janelas (em dicionários)
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param col_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :param col_conc_co2: Nome da coluna no Data Frame contendo as concentrações de CO2
    :param col_fluxo: Nome da coluna no Data Frame contendo o fluxo mássico do escapamento em kg/s
    :param massa_f2f3: Massa em gramas da fase 2 e fase 3 do ensaio (NBR 6601 ou NBR 16567) de referência
    :param combustível: Combustível do ensaio: E0, E22, E61, E100, B7 ou GNV
    :param ordem_reversa: Informa se a contagem de janelas deve ser feita do início para o fim ('n'),
    ou do final para o início ('s')
    :return: Lista contendo todas as janelas
    """

    #Só as linhas referentes a pontos com velocidade a partir de 1km/h interessam.
    linhas_validas: List[int] = df[df[col_velocidade] >= rules.IDLE_SPEED_THRESHOLD].index.to_list()
    #Criar os iteradores que funcionaram como pointers de inicio e fim das janelas.
    #As janelas poderão ser verificadas do início para o fim, ou vice-versa.
    if ordem_reversa == 'n':
        pointer_inicio: Iterable[int] = iter(linhas_validas)
        pointer_final: Iterable[int] = iter(linhas_validas)
    else:
        linhas_validas.reverse()
        pointer_inicio: Iterable[int] = iter(linhas_validas)
        pointer_final: Iterable[int] = iter(linhas_validas)
    
    #lambda para cálculo na massa instantânea de CO2
    m_inst = emissions.calc_massa_inst_CO2(combustível)

    #Criar variáveis locais de interesse
    velocidade_acumulada: float = 0.0
    massa_CO2_acumulada: float = 0.0
    quantidade_pontos:int = 0
    resposta: List[janela] = []
    #Variáveis secundárias
    distancia_janela: float
    tempo_janela: float

    #Criar a primeira janela separadamente
    while(True):
        i: int = next(pointer_final)
        velocidade_acumulada += df[col_velocidade][i]
        massa_CO2_acumulada += m_inst(df[col_conc_co2][i], df[col_fluxo][i])
        quantidade_pontos += 1
        if massa_CO2_acumulada >= massa_f2f3:
            distancia_janela = (velocidade_acumulada / (3.6 * 1000) )
            tempo_janela = quantidade_pontos / 3600
            janela_atual = {'vel. média': distancia_janela / tempo_janela,
                            'Massa de CO2': massa_CO2_acumulada,
                            'Massa específica CO2': massa_CO2_acumulada / distancia_janela}
            resposta.append(janela_atual)
            break
    #Agora continua a gerar as janelas com um loop externo controlando o pointer de inicio e um laço interno
    #controlando o pointer do final
    while(True):
        #Primeiro passo é mover o pointer de inicio para a próxima linha do data frame para iniciar
        #nova janela, descontando os acumulados
        j: int = next(pointer_inicio)
        velocidade_acumulada -= df[col_velocidade][j]
        massa_CO2_acumulada -= m_inst(df[col_conc_co2][j], df[col_fluxo][j])
        quantidade_pontos -= 1
        #Antes de avançar o pointer de final verificar se a janela ainda não atende ao critério de
        #massa de CO2
        if massa_CO2_acumulada >= massa_f2f3:
            distancia_janela = (velocidade_acumulada / (3.6 * 1000) )
            tempo_janela = quantidade_pontos / 3600
            janela_atual = {'vel. média': distancia_janela / tempo_janela,
                            'Massa de CO2': massa_CO2_acumulada,
                            'Massa específica CO2': massa_CO2_acumulada / distancia_janela}
            resposta.append(janela_atual)
        else:
            #Avançar o pointer de final até atingir o critério de massa de CO2 da janela e
            #acrescentar a janela na lista ou até acabar o data frame
            while(True):
                try:
                    i = next(pointer_final)
                except (StopIteration):
                    return resposta
                velocidade_acumulada += df[col_velocidade][i]
                massa_CO2_acumulada += m_inst(df[col_conc_co2][i], df[col_fluxo][i])
                quantidade_pontos += 1
                if massa_CO2_acumulada >= massa_f2f3:
                    distancia_janela = (velocidade_acumulada / (3.6 * 1000) )
                    tempo_janela = quantidade_pontos / 3600
                    janela_atual = {'vel. média': distancia_janela / tempo_janela,
                                    'Massa de CO2': massa_CO2_acumulada,
                                    'Massa específica CO2': massa_CO2_acumulada / distancia_janela}
                    resposta.append(janela_atual)
                    break

# Tipo padrão do dicionário contendo os coeficientes para cálculo das tolerâncias de emissões
# de CO2 para as MAWS
tol_janelas = TypedDict('tol_janelas',
                        {'coef_superior_urbana': float, 'coef_superior_rural': float,
                         'coef_inferior': float})

def calc_tol_maws(tipo_carro: str, reclass_urban: int, reclass_rural: int) -> tol_janelas:

    """
    Determinação dos coeficeientes das tolerâncias inferior e superior para as MAW's, conforme item E.4.5.1
    
    :param tipo_carro: Informar se o veículo é 'ICE', 'HEV' ou 'PHEV'
    :param reclass_urban: Como é permitido aumentar a tolerância superior, informar o valor de acréscimo para parte urbana
    :param reclass_rural: Como é permitido aumentar a tolerância superior, informar o valor de acréscimo para parte rural
    :return: Dicionário com os coeficientes para cálculo dos limites inferior e superior de emissões específicas de CO2
    """
    
    # Determinação das tolerâncias inferior e superior para as MAW's, conforme item E.4.5.1    
    if tipo_carro.upper() == 'ICE':
        TOL_INFERIOR = rules.TOL_1L_ICE
    elif tipo_carro.upper() == 'HEV':
        TOL_INFERIOR = rules.TOL_1L_HEV
    elif tipo_carro.upper() == 'PHEV':
        TOL_INFERIOR = rules.TOL_1L_PHEV
    else:
        raise ValueError(f"Tipo {tipo_carro} inexistente: Deve ser ICE, HEV ou PHEV")
    
    # Coeficiente para tolerância inferior
    coeficiente_para_tol_inferior = 1 - TOL_INFERIOR / 100
    
    """
    Como a tolerância superior para PHEV's pode ser aumentada conforme item E.4.5.2, segue parte
    com possível acréscimo de valor.
    """
    coeficiente_para_tol_superior_urbano = 1 + (rules.TOL_1H_URBAN + reclass_urban) / 100
    coeficiente_para_tol_superior_rural = 1 + (rules.TOL_1H_RURAL + reclass_rural) / 100

    return {'coef_superior_urbana': coeficiente_para_tol_superior_urbano,
            'coef_superior_rural': coeficiente_para_tol_superior_rural,
            'coef_inferior': coeficiente_para_tol_inferior}

#Tipo padrão do dicionário contendo informações das janelas móveis de CO2 classificadas
janela_classificada = TypedDict('janela_classificada',
                                {'urbanas': int, 'rurais': int, 'urbanas aprovadas': int, 'rurais aprovadas': int,
                                 'reclassificação_urbana': float, 'reclassificação_rural': float})

def classificar_janelas(janelas: janela, curva_esp: Callable[[float], float], tipo_carro: str= 'ICE',
                        reclassificar_urbano: int=0, reclassificar_rural: int=0) -> janela_classificada:

    """
    Função para classificar as janelas 
    
    :param janelas: Description
    :type janelas: janela
    :param curva_esp: Description
    :type curva_esp: Callable[[float], float]
    :param PHEV: Description
    :type PHEV: chr
    :param reclassificar: Description
    :type reclassificar: chr
    """
    
    # Parâmetros internos
    j_urbanas = 0
    j_rurais = 0
    urb_aprovadas = 0
    rur_aprovadas = 0
    tol_superior = 0
    tol_inferior = 0

    # Determinação das tolerâncias inferior e superior para as MAW's, conforme item E.4.5.1
    tols = calc_tol_maws(tipo_carro, reclassificar_urbano, reclassificar_rural)
    coef_tol_inferior = tols['coef_inferior']
    tol_superior_urbano = tols['coef_superior_urbana']
    tol_superior_rural = tols['coef_superior_rural']

    #Laço para realizar a classificação das janelas
    for jnl in janelas:
        vmedia = jnl['vel. média']
        mespec = jnl['Massa específica CO2']
        ref = curva_esp(vmedia)
        if vmedia < 50:
            j_urbanas += 1
            tol_superior = tol_superior_urbano * ref
            tol_inferior = coef_tol_inferior * ref
            if mespec <= tol_superior and mespec >= tol_inferior:
                urb_aprovadas += 1
        else:
            j_rurais += 1
            tol_superior = tol_superior_rural * ref
            tol_inferior = coef_tol_inferior * ref
            if mespec <= tol_superior and mespec >= tol_inferior:
                rur_aprovadas += 1
    else:
        if tipo_carro != 'ICE' and (urb_aprovadas / j_urbanas) < 0.5 and tol_superior_urbano < 1.5:
            # Chamada recursiva da função para aumentar a tolerância superior urbana, para HEV's e PHEV's
            return classificar_janelas(janelas, curva_esp, tipo_carro, reclassificar_urbano + 1, reclassificar_rural)
        elif tipo_carro != 'ICE' and (rur_aprovadas / j_rurais) < 0.5 and tol_superior_rural < 1.5:
            # Chamada recursiva da função para aumentar a tolerância superior rural, para HEV's e PHEV's
            return classificar_janelas(janelas, curva_esp, tipo_carro, reclassificar_urbano, reclassificar_rural + 1)
        else:
            return {'urbanas': j_urbanas, 'rurais': j_rurais, 'urbanas aprovadas': urb_aprovadas, 'rurais aprovadas': rur_aprovadas,
                    'reclassificação_urbana': reclassificar_urbano, 'reclassificação_rural': reclassificar_rural}