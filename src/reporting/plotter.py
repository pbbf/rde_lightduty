import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from ..core import moving_avg as maws
from typing import Callable
from pathlib import Path

def graf_janelas(janelas: maws.janela, curva_esp: Callable[[float], float],
                 tipo_carro: str, output_dir: Path = None, tol_reclassificação_urbana: int = 0,
                 tol_reclassificação_rural: int = 0):
    
    """
    Gerador do gráfico de MAW's
    
    :param janelas: Lista de janelas (não classificadas)
    :param curva_esp: Função que determina curva específica de CO2
    :param tipo_carro: Informar se o veículo é 'ICE', 'HEV' ou 'PHEV'
    :param salvar: O nome do arquivo para salvar, ou 'n' para exibir o gráfico na tela
    :param tol_reclassificação_urbana: Valor usado na reclassificação de janelas urbanas
    :param tol_reclassificação_rural: Valor usado na reclassificação de janelas rurais
    :return: O gráfico em matplotlib das MAWS, curva padrão e limites inferior e superior
    """    

    #Pontos das janelas do ensaio
    xj = []
    yj = []
    for jnl in janelas:
        xj.append(jnl['vel. média'])
        yj.append(jnl['Massa específica CO2'])
    
    #Eixos da curva padrão
    xp = np.linspace(0,90,100)
    yp = [curva_esp(x) for x in xp]

    # Coeficientes para cálculo dos limites superior e inferior de emissões de CO2
    coefs = maws.calc_tol_maws(tipo_carro, tol_reclassificação_urbana, tol_reclassificação_rural)
    coeficiente_superior_urbano = coefs['coef_superior_urbana']
    coeficiente_superior_rural = coefs['coef_superior_rural']
    coeficiente_inferior = coefs['coef_inferior']

    # Limite superior da curva
    ys = [curva_esp(x) * coeficiente_superior_urbano if x < 50.0 else curva_esp(x) * coeficiente_superior_rural for x in xp]

    # Limite inferior da curva
    yi = [curva_esp(x) * coeficiente_inferior for x in xp]

    #Criação da figura, inserção de dados e configuração dos eixos no matplotlib
    fig, ax = plt.subplots(figsize=(10, 5.4), layout='constrained')
    ax.plot(xp,yp,label='curva padrão',color='blue')
    ax.plot(xp,ys,label='tolerância superior',color='red')
    ax.plot(xp,yi,label='tolerância inferior',color='m')
    ax.scatter(xj,yj,s=2,linewidth=0,color='green')
    ax.set_ylabel('Emissão CO2')
    ax.set_title('Janelas Móveis')
    ax.legend()
    if output_dir == None:
        plt.show()
    else:
        plt.savefig(output_dir)

def plot_speed_profile(df: pd.DataFrame, output_dir: Path = None):

    """
    Gerador de gráfico do pefil de velocidades
    
    :param df: Data Frame pandas do ensaio RDE
    :param output_dir: Path para salvar o arquivo
    """
    
    plt.style.use('ggplot')
    plt.figure(figsize=(10, 4))
    plt.plot(df['tempo_s'], df['GPS_VehicleSpeed_kmh'], label='Velocidade (km/h)', color='#2c3e50', linewidth=1)
    plt.title('Perfil de Velocidade do Ensaio RDE', fontsize=12)    
    plt.xlabel('Tempo (s)')
    plt.ylabel('Velocidade (km/h)')
    plt.legend()
    plt.tight_layout()

    if output_dir == None:
        plt.show()
    else:
        plt.savefig(output_dir, dpi=300)