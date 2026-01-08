import pandas as pd
import numpy as np
from src.core import moving_avg as maw
from pathlib import Path

# Define onde está o arquivo de teste
data_path = Path(__file__).resolve().parent / 'dados_teste.parquet'

def test_contagem_maw():
    
    df = pd.read_parquet(data_path)

    janelas = maw.gerar_janelas(df, 'GPS_VehicleSpeed_kmh', 'Conc_CO2_ppm',
                                'ExhaustFlow_kgs', 1704.505, 'E22') # Massa referência conforme arquivo 'car_fake'
    
    assert len(janelas) == 2985