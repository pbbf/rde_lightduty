from typing import Callable
import pandas as pd
from ..compliance import rules

def calc_massa(df: pd.DataFrame, coluna_concentracao: str, coluna_fluxo_total: str, poluente: str, combustivel: str, unidade: str='ppm',
               coluna_fator: str = None) -> float:
    
    """
    Calcula a massa total do ensaio RDE em gramas do componente indicado.
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param coluna_concentracao: Nome da coluna no Data Frame contendo as concentrações do poluente que se deseja calcular
    :param coluna_fluxo_total: Nome da coluna no Data Frame contendo o fluxo mássico do escapamento em kg/s
    :param poluente: Nome do poluente que se deseja calcular: NOX, CO, THC, CO2, O2 ou CH4 - Deve ser escrito assim.
    :param combustivel: Combustível usado no ensaio: E0, E22, E61, E100, B7 ou GNV
    :param unidade: Informar se o gás em questão tem sua concentração em '%' ou 'ppm' -> Default é 'ppm'
    :param coluna_fator: Nome da coluna com os fatores de correção para condições estendidas
    :return: Retorna a massa final do poluente / gás durante o ensaio
    """

    massa_final = 0

    # Dicionário com os dados de razões de densidade dos componentes por densidade total dos gases de escape
    # Conforme tabela D.1
    u_gases = {'E0':{'NOX':0.001585, 'CO':0.000965, 'THC':0.000478, 'CO2':0.001516, 'O2':0.001102, 'CH4':0.000553},
                'E22':{'NOX':0.001592, 'CO':0.000969, 'THC':0.000480, 'CO2':0.001522, 'O2':0.001107, 'CH4':0.000555},
                'E61':{'NOX':0.001607, 'CO':0.000978, 'THC':0.000485, 'CO2':0.001537, 'O2':0.001118, 'CH4':0.000560},
                'E100':{'NOX':0.001629, 'CO':0.000992, 'THC':0.000491, 'CO2':0.001559, 'O2':0.001133, 'CH4':0.000568},
                'B7':{'NOX':0.001587, 'CO':0.000966, 'THC':0.000479, 'CO2':0.001518, 'O2':0.001104, 'CH4':0.000553},
                'GNV':{'NOX':0.001652, 'CO':0.001006, 'THC':0.000498, 'CO2':0.001580, 'O2':0.001149, 'CH4':0.000576}}

    
    const_gas = u_gases[combustivel][poluente]

    # Fator de correção da unidade de % para ppm
    if unidade == 'ppm':
        c_unidade = 1
    elif unidade == '%':
        c_unidade = 10000
    
    #Execução dos cálculos
    if poluente == 'CO2':
        massa_final = const_gas * c_unidade * df[coluna_concentracao] * df[coluna_fluxo_total]
    else:
        massa_final = (const_gas * c_unidade * df[coluna_concentracao] * df[coluna_fluxo_total] /
                       df[coluna_fator])
        
    #Soma resultados e retorna valor
    return massa_final.sum()


def consumo7024(mthc: float, mco: float, mco2: float, tipo: str='E22', vetoh=22, vgas=78) -> float:

    """
    Calcula o consumo de combustível conforme NBR7024 - Balanço de carbono

    :param mthc: massa em gramas de THC
    :param mco: massa em gramas de CO
    :param mco2: massa em gramas de CO2
    :param tipo: Combustível do ensaio: diesel, gnv, ehr ou exx (mistura EHR e gasolina)
    :param vetoh: porcentagem de etanol no combustível (para ehr ou exx)
    :param vgas: porcentagem de gasolina no combustível (para exx)
    :return: retorna o consumo de combustível em l/100km
    """
    #Consumo de combustível conforme NBR7024 - Balanço de carbono
    if tipo.upper() == 'B7':
        return ((0.8656 * mthc + 0.4288 * mco + 0.2729 * mco2) * (0.1155 / 0.84))
    elif tipo.upper() == 'GNV':
        return ((0.749 * mthc + 0.4288 * mco + 0.2729 * mco2) * (0.1366 / 0.77))
    elif tipo.upper() == 'E100':
        return ((0.8656 * mthc + 0.4288 * mco + 0.2729 * mco2) * (100 / (4.1102 * vetoh)))
    else:
        return ((0.8656 * mthc + 0.4288 * mco + 0.2729 * mco2) * (100 / (6.4487 * vgas + 4.1102 * vetoh)))

def rfk(df: pd.DataFrame, massa_especifica_co2_etr: float, massa_especifica_co2_f2f3: float, phev: chr='n',
        coluna_status_ice: str=None, coluna_velocidade: str=None) -> float:
    
    """
    Calcula o valor de RFK conforme item F da ABNT NBR 17011
    
    :param df: Data Frame pandas com os dados do ensaio RDE
    :param massa_especifica_co2_etr: massa de CO2 específica por distância em gramas por quilômetro (g/km) emitida durante o percurso ETR
    :param massa_especifica_co2_f2f3: massa de CO2 específica por distância em gramas por quilômetro (g/km) emitida durante o ciclo,
    conforme a ABNT NBR 6601 ou a ABNT NBR 16567, fases 2 e 3
    :param phev: Indicar se é PHEV ('s') ou não ('n')
    :param coluna_status_ice: Nome da coluna no Data Frame informando funcionamento do ICE, para veículos PHEV
    :param coluna_velocidade: Nome da coluna no Data Frame contendo as velocidades do percurso, registradas pelo GPS
    :return: retorna o valor de RFK
    """

    rk = 0
    dev = 0
    dice = 0
    ick = 0

    # Conforme item F.2.2
    if phev == 'n':
        rk = massa_especifica_co2_etr / massa_especifica_co2_f2f3
    # Conforme item F.2.3
    else:
        for i in df[df[coluna_velocidade] >= rules.IDLE_SPEED_THRESHOLD].index:
            if df[coluna_status_ice][i]:
                dice += df[coluna_velocidade][i] / 3.6
            else:
                dev += df[coluna_velocidade][i] / 3.6
        else:
            ick = dice / (dice + dev)
            rk = (massa_especifica_co2_etr / massa_especifica_co2_f2f3) * (0.85 / ick)
    if rk <= rules.RFL1:
        return 1
    elif rk <= rules.RFL2:
        return (rules.A1 * rk + rules.B1)
    else:
        return 1 / rk
    
def calc_massa_inst_CO2(fuel: str = 'E22') -> Callable[[float, float], float]:

    """
    Função de apoio para cálculo de massa de CO2 instantânea, para auxílio das MAW's
    
    :param fuel: Combustível usado no ensaio: E0, E22, E61, E100, B7 ou GNV
    :return: Retorna uma função cujos parâmetros de entrada são o fluxo e a concentração instantânea,
    e a resposta é o valor instantâneo da massa de CO2
    """
    
    #Constante para cálculo da massa instantânea de CO2
    u_co2 = {'E0':0.001516, 'E22':0.001522, 'E61':0.001537, 'E100':0.001559, 'B7':0.001518, 'GNV':0.001580}

    return lambda conc, fluxo: u_co2[fuel] * conc * fluxo