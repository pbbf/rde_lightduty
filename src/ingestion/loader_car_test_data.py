import yaml
from pathlib import Path
from typing import TypedDict

# Tipo padrão do dicionário contendo os dados do veículo e do ensaio
car_test_data = TypedDict('car_test_data',
                         {'mmv': str, 'mom': float, 'tipo_carro': str, 'power_nominal': float, 'cilindrada': float,
                          'massa de ensaio': float, 'fuel': str, 'porc_etanol': float, 'porc_gasolina': float,
                          'tipo_ensaio': str, 'dia_teste': str, 'realizado_por': str, 'num_report_ref': str, 'massa_CO2_f2': float,
                          'massa_CO2_f3': float, 'dist_f2': float, 'dist_f3': float, 'thc_ref': float, 'nmog_ref': float,
                          "em_CO2_f2": float, "em_CO2_f3": float, "massa_CO2_f2f3": float})

def load_car_test(file_path: Path) -> car_test_data:
    """
    Transforma os dados adicionais do carro e do teste de um arquivo texto do tipo yaml
    para um dicionário Python.
    
    :param file_path: Arquivo do tipo 'yaml' contendo os dados adicionais do carro e do teste
    :return: Dicionário Python contendo as informações adicionais do carro e do teste
    """
        
    # Carregar o arquivo com os dados do carro e adicionais do teste
    with open(file_path, 'r') as f:
        data: car_test_data = yaml.safe_load(f)

    # Validação de alguns dados
    # Verificar se as chaves do arquivo correspondem ao TypeDict car_test_data
    chaves_em_car_test_data = ['mmv', 'mom', 'tipo_carro', 'power_nominal', 'cilindrada', 'massa de ensaio', 'fuel',
                               'porc_etanol', 'porc_gasolina', 'tipo_ensaio', 'dia_teste', 'realizado_por',
                               'num_report_ref', 'massa_CO2_f2', 'massa_CO2_f3', 'dist_f2', 'dist_f3', 'thc_ref',
                               'nmog_ref', "em_CO2_f2", "em_CO2_f3", "massa_CO2_f2f3"]
    
    for chave in chaves_em_car_test_data:
        if chave not in data.keys():
            raise ValueError(f'Chave: {chave} - Não encontrada no arquivo {file_path}')
        
    # Verificar se on nomes de tipo de carro, combustível e tipo de ensaio estão corretos
    if data['tipo_carro'].upper() not in ['ICE', 'HEV', 'PHEV']:
        raise ValueError(f'Tipo de carro deve ser \'ICE\', \'HEV\' ou \'PHEV\'')
    
    if data['fuel'].upper() not in ['E0', 'E22','E61', 'E100', 'B7', 'GNV']:
        raise ValueError(f'O tipo de combustível deve ser \'E0\', \'E22\', \'E61\', \'E100\', \'B7\' ou \'GNV\'')
    
    if data['tipo_ensaio'].upper() not in ['QUENTE', 'FRIO']:
        raise ValueError(f'O tipo de ensaio deve ser \'quente\' ou \'frio\'')
    

    return data