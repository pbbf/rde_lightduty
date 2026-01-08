import pandas as pd
from src.core import emissions
from pathlib import Path

# Define onde estão os arquivos de teste
data_path = Path(__file__).resolve().parent / 'dados_teste.parquet'

def test_instantaneous_em_CO2():
    """
    Teste de emissão instantânea de CO2 para Conc: 72622.41 ppm e vazão: 0.011248 kg/s
    """

    func = emissions.calc_massa_inst_CO2()

    assert abs(func(72622.41, 0.011248) - 1.243256153) <= 0.000000001

def test_calc_massa():
    """
    Teste do cálculo total de emissões - Usado o CO para referência
    Valor de referência do relatório AVL
    """
    
    df = pd.read_parquet(data_path)

    val_CO = emissions.calc_massa(df, 'Conc_CO_ppm', 'ExhaustFlow_kgs', 'CO', 'E22', coluna_fator='Fator correção')

    assert abs(val_CO - 3.23077) <= 0.00001