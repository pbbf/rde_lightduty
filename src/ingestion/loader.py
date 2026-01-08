import pandas as pd
import yaml
from pathlib import Path
from ..compliance import rules
import logging

# Define o diretório base para que o script encontre a pasta 'reports', local default para salvar relatório final
BASE_DIR = Path(__file__).resolve().parents[2]

# Carrega o logger padrão
logger = logging.getLogger(__name__)

def load_config(instrument_name: str) -> dict:
    """Carrega as regras de mapeamento de colunas e leitura do instrumento."""
    config_path = BASE_DIR / "config" / "instruments.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {config_path}")
    
    with open(config_path, 'r') as f:
        full_config = yaml.safe_load(f)
        
    # Busca a configuração específica para o instrumento (em maiúsculas)
    instrument_config = full_config.get(instrument_name.upper())
    
    if instrument_config is None:
        raise ValueError(f"Configuração não encontrada para o instrumento: '{instrument_name}'.")
        
    return instrument_config


def check_standard_data(df: pd.DataFrame) -> None:

    """
    Verifica se o Data Frame possui os dados mínimos requeridos
    
    :param df: Data Frame de dados brutos
    """

    requireds_columns = ['tempo_s', 'GPS_Altitude_m', 'GPS_Latitude_deg', 'GPS_Longitude_deg', 'GPS_VehicleSpeed_kmh',
                         'temp_ambiente_degC', 'Conc_CO_ppm', 'Conc_CO2_ppm', 'Conc_NOx_ppm', 'Conc_THC_ppmC',
                         'Conc_CH4_ppmC', 'EngineCoolantTemp_degC', 'EngineSpeed_rpm', 'VehicleSpeed_kmh',
                         'ExhaustFlow_kgs', 'Fator correção', 'ICE running']
    
    colunas_existentes = list(df)

    # Verificação da existência da coluna e nome correto
    for col in requireds_columns:
        if col not in colunas_existentes:
            raise ValueError(f'Dados de \'{col}\' não encontrados ou nome incorreto no DataFrame.')
            

def load_and_standardize_data(file_path: Path, instrument_name: str) -> pd.DataFrame:
    """
    Lê o arquivo de dados brutos e padroniza as colunas de acordo com o instrumento.
    
    Args:
        file_path: O caminho completo do arquivo de dados brutos.
        instrument_name: O nome do fabricante (ex: 'Horiba', 'AVL').
        
    Returns:
        Um DataFrame do Pandas com as colunas padronizadas.
    """
    
    # Caso já seja um arquivo já tratado e em formato parquet,
    # o sistema já devolve ele como está
    if instrument_name.upper() == 'STANDARD':
        try:
            df = pd.read_parquet(file_path)
            check_standard_data(df)
            logger.info(f'Dados de ensaio em {file_path} carregados com sucesso')
            return df
        except Exception as e:
            raise e
    
    config = load_config(instrument_name)
    
    # 1. Parâmetros de Leitura
    headers = config['headers']
    separator = config['separator']
    
    # Decide o método de leitura (CSV ou Excel)
    if file_path.suffix.lower() in ('.csv', '.txt'):
        # Tentativa de leitura de CSV
        df = pd.read_csv(
            file_path,
            sep=separator,
            header=headers,
            low_memory=False
        )
    elif file_path.suffix.lower() in ('.xlsx', '.xls'):
        # Tentativa de leitura de Excel
        df = pd.read_excel(
            file_path,
            header=headers
        )
    else:
        raise ValueError(f"Formato de arquivo não suportado: {file_path.suffix}")
    
    
    # 2. Achatamento dos rótulos das colunas (Normalmente o fabricante reserva mais de uma linha para rótulo de cabeçalho)
    cab = list(df) # 'cab' de cabeçalho ;)

    for i in range(len(cab)):
        if type(cab[i]) == tuple:
            texto = '_'.join(cab[i])
            cab[i] = texto.lower() # Normalizar tudo para letra minúscula

    df.columns = cab
    
    # 3. Padronização de Colunas
    column_map = config['column_map']
    
    # Remove colunas que existem no DataFrame mas não estão no mapeamento
    keys_lower = [key.lower() for key in column_map.keys()] # Normaliza tudo para letra minúscula, pois pode haver variação em equipamentos do mesmo fabricante
    cols_to_keep = [col for col in df.columns if col in keys_lower]
    df = df[cols_to_keep]

    # Renomeia as colunas para o padrão interno (ex: 'Time' -> 't_s')
    for key in column_map.keys():
        df.rename(columns={key.lower():column_map[key]}, inplace=True)
    
    # 4. Conversão das unidades
    operation_fator = config["unit_conversion"]

    for k, v in operation_fator.items():
        operation = v[0]
        factor = v[1]

        if operation == "dividir":
            df[k] = df[k] / factor
        elif operation == "multiplicar":
            df[k] = df[k] * factor
        elif operation == 'data':
            df[k] = pd.to_datetime(df[k], format=factor)
        else:
            raise ValueError(f'Operação de conversão indisponível: {operation}')
        
    # 5. Verifica se todas as colunas são numéricas ou data, se não, retorna erro.
    colunas_validas = df.select_dtypes(include=['number', 'datetime']).columns
    if len(df.columns) != len(colunas_validas):
        colunas_obj = [col for col in df.columns if col not in colunas_validas]
        raise ValueError(f'Não foi possível converter em valores numéricos: {', '.join(colunas_obj)}')
    
    # 6. Verifica as condições ambientais e cria a coluna com o devido fator de correção

    #Função interna para definir fator de correção, conforme item 6.5 da NBR17011
    def fator(temperatura, altitude):
        if (temperatura > rules.TEMPERATURA['MAX'] or
            temperatura < rules.TEMPERATURA['MIN'] or
            altitude > rules.ALTITUDE['MAX']):
            return 1.6
        else:
            return 1
        
    df['Fator correção'] = df.apply(lambda x: fator(x['temp_ambiente_degC'], x['GPS_Altitude_m']), axis=1)

    # 7. Corigir a vazão para zero, caso o motor esteja desligado, conforme item D.5
    #Antes verificar, caso seja um ICE, se os dados de rpm foram coletados, pois não são obrigatórios,
    #conforme nota 'g' da tabela A.1 - Se não houver, cria uma coluna falsa indicando motor 'ligado'
    try:
        df['EngineSpeed_rpm']
    except(KeyError):
        logger.warning(f'Não foi encontrada a rotação do motor em {file_path.name}')
        df['EngineSpeed_rpm'] = rules.RPM_MOTOR + 1.0

    # Função interna para verificar se o motor está desligado
    def eh_ligado(rpm, flow):
        if rpm < rules.RPM_MOTOR and flow < rules.FLOW_MIN:
            return False
        else:
            return True
        
    df['ExhaustFlow_kgs'] = (df['ExhaustFlow_kgs'] *
                             df.apply(lambda x: eh_ligado(x['EngineSpeed_rpm'], x['ExhaustFlow_kgs']), axis=1))
    
    # 8. Criar coluna com status do motor a combustão (ligado: True / desligado: False)
    df['ICE running'] = df.apply(lambda x: eh_ligado(x['EngineSpeed_rpm'], x['ExhaustFlow_kgs']), axis=1)

    # 9. Eliminar as linhas iniciais, caso não tenha sido iniciado o teste

    def inicio_ensaio(df: pd.DataFrame, col_velocidade: str, status_ice: str):
        """
        Função de apoio para detectar a linha onde o ensaio realmente se iniciou.
        
        :param df: Data Frame Pandas
        :param col_velocidade: Nome da coluna de velocidades
        :param status_ice: Nome da coluna que indica se o ICE está ligado ou não
        """
        for i in df.index:
            if df[status_ice][i] or df[col_velocidade][i] > rules.IDLE_SPEED_THRESHOLD:
                return i
            
    #Eliminar as primeiras linhas, baseado no inicio do ensaio - item A.4.1
    inicio = inicio_ensaio(df, 'GPS_VehicleSpeed_kmh', 'ICE running')
    if inicio > 0:
        df.drop(index=range(inicio), inplace=True)
        df.reset_index(drop=True, inplace=True)

    
    logger.info(f"Dados do instrumento {instrument_name} carregados e padronizados com sucesso.")
    return df