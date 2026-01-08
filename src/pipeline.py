from pathlib import Path
from src.ingestion.loader import load_and_standardize_data
from src.ingestion import loader_car_test_data as suplementar
from src.core import dynamics
from src.core import moving_avg as maw
from src.core import emissions as em
from src.compliance import validators as vl
from datetime import datetime
from src.reporting import latex_gen, plotter
from src.reporting.report_builder import ReportBuilder as RB
import logging

local_reports = Path(__file__).resolve().parents[1] / "reports"

# Carrega o logger padrão
logger = logging.getLogger(__name__)

def run_rde_analysis(input_file: Path, output_dir: Path, instrument_type: str,
                     car_data_file: Path, optional_report_dir: Path=None):
    """
    Orquestra todo o processo de análise RDE.
    Retorna True se sucesso, False se falha crítica.
    """
    filename = input_file.name
    builder = RB() # Inicia a classe responsável pelo dicionário de contexto do gerador de relatórios

    # Define onde salvar o PDF e gráficos (pasta reports na raiz ou local indicado pelo usuário)
    if optional_report_dir == None:
        report_dir = local_reports
    else:
        report_dir = optional_report_dir

    logger.info(f'Local escolhido pelo usuário para salvar dados: {report_dir}')
    
    # 1. INGESTÃO
    # 1.1 Dados principais
    try:
        logger.info(f"--- [1/6] Lendo arquivo: {filename} ---")
        df = load_and_standardize_data(input_file, instrument_type)
    except Exception as e:
        logger.error(f"ERRO FATAL na leitura: {e}")
        return False
    
    # 1.2 Carrega arquivo com os dados do veículo e dados adicionais de ensaio
    try:
        logger.info(f'--- [1.2/6] Lendo arquivo (dados suplementares): {car_data_file} ---')
        dados_adicionais: suplementar.car_test_data = suplementar.load_car_test(car_data_file)
    except Exception as e:
        logger.error(f"ERRO FATAL na leitura do aquivo de dados suplementares: {e}")
        return False
    
    builder.add_extradata(dados_adicionais) # Carrega dados adicionais para o relatório final

    # 2. CÁLCULOS (CORE)
    # 2.1 Cálculos referentes ao passo "A" da figura 2
    try:
        logger.info(f"--- [2/6] Executando os cálculos ---")
        trip_share = dynamics.comp_percurso(df, 'GPS_VehicleSpeed_kmh')
        trip_altitudes = dynamics.altitudes(df, 'GPS_Altitude_m')
        trip_ganho_cota = dynamics.ganho_cota(df, 'GPS_VehicleSpeed_kmh', 'GPS_Altitude_m')
        if dados_adicionais['tipo_ensaio'].upper() == 'FRIO':
            trip_cold_start = dynamics.partida_frio(df, 'GPS_VehicleSpeed_kmh', 'EngineCoolantTemp_degC')
        else:
            trip_cold_start = None
        if dados_adicionais['tipo_carro'].upper() != 'ICE':
            trip_ev_combustion = dynamics.shareEV(df, 'GPS_VehicleSpeed_kmh', 'ICE running')
        else:
            trip_ev_combustion = None

        resumo_temperaturas = dynamics.temperaturas(df, 'temp_ambiente_degC')
    except Exception as e:
        logger.error(f"Erro no passo A: {e}")
        return False

    # 2.2 Cálculos referentes ao passo "B" da figura 2
    try:
        trip_dinamica = dynamics.dinamica_rde(df, 'GPS_VehicleSpeed_kmh')
    except Exception as e:
        logger.error(f"Erro no passo B: {e}")

    # 2.3 Cálculos referentes ao passo "C" da figura 2
    try:
        if (dados_adicionais['massa_CO2_f2'] == None or dados_adicionais['massa_CO2_f3'] == None):
            massa_especifica_CO2_f2 = dados_adicionais['em_CO2_f2']
            massa_especifica_CO2_f3 = dados_adicionais['em_CO2_f3']
            massa_ref_CO2 = dados_adicionais['massa_CO2_f2f3']
        else:
            massa_especifica_CO2_f2 = dados_adicionais['massa_CO2_f2'] / dados_adicionais['dist_f2']
            massa_especifica_CO2_f3 = dados_adicionais['massa_CO2_f3'] / dados_adicionais['dist_f3']
            massa_ref_CO2 = dados_adicionais['massa_CO2_f2'] + dados_adicionais['massa_CO2_f3']

        curva_especifica_CO2 = maw.curva_co2(massa_especifica_CO2_f2, massa_especifica_CO2_f3)
        trip_maws = maw.gerar_janelas(df, 'GPS_VehicleSpeed_kmh', 'Conc_CO2_ppm', 'ExhaustFlow_kgs',
                                      massa_ref_CO2, dados_adicionais['fuel'])
        maws_classificadas = maw.classificar_janelas(trip_maws, curva_especifica_CO2, dados_adicionais['tipo_carro'].upper())
    except Exception as e:
        logger.error(f"Erro no passo C: {e}")
        return False

    # 2.4 Cálculos das emissões em massa e específicas
    try:
        bruto_CO2 = em.calc_massa(df, 'Conc_CO2_ppm', 'ExhaustFlow_kgs', 'CO2',
                                  dados_adicionais['fuel'].upper(), 'ppm', 'Fator correção')
        bruto_CO = em.calc_massa(df, 'Conc_CO_ppm', 'ExhaustFlow_kgs', 'CO',
                                  dados_adicionais['fuel'].upper(), 'ppm', 'Fator correção')
        bruto_THC = em.calc_massa(df, 'Conc_THC_ppmC', 'ExhaustFlow_kgs', 'THC',
                                  dados_adicionais['fuel'].upper(), 'ppm', 'Fator correção')
        bruto_CH4 = em.calc_massa(df, 'Conc_CH4_ppmC', 'ExhaustFlow_kgs', 'CH4',
                                  dados_adicionais['fuel'].upper(), 'ppm', 'Fator correção')
        bruto_NOX = em.calc_massa(df, 'Conc_NOx_ppm', 'ExhaustFlow_kgs', 'NOX',
                                  dados_adicionais['fuel'].upper(), 'ppm', 'Fator correção')
        
        CO2_final = bruto_CO2 / trip_share['distância total']

        if (dados_adicionais['massa_CO2_f2'] == None or dados_adicionais['massa_CO2_f3'] == None):
            massa_especifica_CO2_f2f3 = (dados_adicionais['massa_CO2_f2f3'] / (dados_adicionais['dist_f2'] +
                                                                               dados_adicionais['dist_f3']))
        else:
            massa_especifica_CO2_f2f3 = ((dados_adicionais['massa_CO2_f2'] + dados_adicionais['massa_CO2_f3']) /
                                     dados_adicionais['dist_f2'] + dados_adicionais['dist_f3'])
        
        if dados_adicionais['tipo_carro'].upper() == 'PHEV':
            trip_RFK = em.rfk(df, CO2_final, massa_especifica_CO2_f2f3, 's', 'ICE running', 'GPS_VehicleSpeed_kmh')
        else:
            trip_RFK = em.rfk(df, CO2_final, massa_especifica_CO2_f2f3, 'n', 'ICE running', 'GPS_VehicleSpeed_kmh')
        
        CO_final = (bruto_CO / trip_share['distância total']) * trip_RFK
        THC_final = (bruto_THC / trip_share['distância total']) * trip_RFK
        CH4_final = (bruto_CH4 / trip_share['distância total']) * trip_RFK
        NOX_final = (bruto_NOX / trip_share['distância total']) * trip_RFK
        NMOG_final = (dados_adicionais['nmog_ref'] * THC_final) / dados_adicionais['thc_ref']
    except:
        logger.error(f"Erro nos cálculos de emissões: {e}")
        return False

    # 2.5 Cálculo do consumo
    try:
        if dados_adicionais['fuel'].upper() in ['E22', 'B7', 'GNV']:
            trip_consuption = em.consumo7024(THC_final, CO_final, CO2_final, dados_adicionais['fuel'].upper())
        else:
            trip_consuption = em.consumo7024(THC_final, CO_final, CO2_final, dados_adicionais['fuel'].upper(),
                                             dados_adicionais['porc_etanol'], dados_adicionais['porc_gasolina'])
    except Exception as e:
        logger.error(f"Erro nos cálculos do consumo: {e}")
        return False

    # 3. COMPLIANCE
    try:
        logger.info("--- [3/6] Verificando Norma NBR 17011 ---")
        # Verificar composição do percurso
        trip_share_compliance = vl.check_trip_composition(trip_share)
        altitudes_compliance = vl.check_altitude(trip_altitudes)
        temperatures_compliance = vl.check_temperaturas(df, 'temp_ambiente_degC')
        dif_altitude_compliance = vl.check_dif_altitude(trip_altitudes)
        if dados_adicionais['tipo_ensaio'].upper() == 'FRIO':
            cold_start_compliance = vl.check_cold_start(trip_cold_start)
        else:
            cold_start_compliance = None
        ganho_cota_compliance = vl.check_ganho_altitude(trip_ganho_cota)

        # Verificar dinâmica do percurso
        dynamics_compliance = vl.check_dynamic(trip_dinamica)

        # Verificar MAW's
        maws_compliance = vl.check_maws(maws_classificadas)

    except Exception as e:
        logger.error(f"ERRO na validação: {e}")
        return False
    
    # ---------------------------------------------------------
    # 4. GERAÇÃO DE GRÁFICOS
    # ---------------------------------------------------------
    logger.info("--- [4/6] Gerando Gráficos... ---")

    # Gera os gráficos
     # Gráfico das MAWS
    time_stamp_name = datetime.now().strftime('%d%m%Y%H%M') # Time stamp personalizado para 'batizar' o gráfico
    time_stamp_name = time_stamp_name + '_maw.png' # Acrescenta o tipo do gráfico e a extensão do arquivo
    output_graf = report_dir / time_stamp_name
    plotter.graf_janelas(trip_maws, curva_especifica_CO2, dados_adicionais['tipo_carro'],
                         output_graf, maws_classificadas['reclassificação_urbana'],
                         maws_classificadas['reclassificação_rural'])
    logger.info(f'Gráfico de MAW\'s salvo em: {output_graf}')
    
    # Gráfico do perfil de velocidade
    time_stamp_name2 = datetime.now().strftime('%d%m%Y%H%M') # Time stamp personalizado para 'batizar' o gráfico
    time_stamp_name2 = time_stamp_name2 + '_vel.png' # Acrescenta o tipo do gráfico e a extensão do arquivo
    output_graf2 = report_dir / time_stamp_name2
    plotter.plot_speed_profile(df, output_graf2)
    logger.info(f'Gráfico de perfil de velocidade salvo em: {output_graf2}')
    
    # ---------------------------------------------------------
    # 6. RELATÓRIO PDF
    # ---------------------------------------------------------
    logger.info("--- [5/6] Gerando Relatório PDF... ---")
    
    # Terminamos de atualizar o objeto 'builder' com todas as informações
    builder.add_altitudes(trip_altitudes, altitudes_compliance)
    builder.add_temperaturas(resumo_temperaturas, temperatures_compliance)
    builder.add_dif_altitudes(trip_altitudes, dif_altitude_compliance)
    if dados_adicionais['tipo_ensaio'].upper() == 'FRIO':
            builder.add_cold_start(trip_cold_start, cold_start_compliance)
    builder.add_trip_share(trip_share, trip_share_compliance, time_stamp_name2, trip_ev_combustion)
    builder.add_dynamics(trip_dinamica, dynamics_compliance)
    builder.add_ganho_cota(trip_ganho_cota, ganho_cota_compliance)
    builder.add_maws(maws_classificadas, maws_compliance, time_stamp_name)
    builder.add_mass_emissions(bruto_CO2, bruto_CO, bruto_THC, bruto_CH4, bruto_NOX)
    builder.add_esp_emissions(CO2_final, CO_final, THC_final, CH4_final, NOX_final, NMOG_final, trip_RFK)
    builder.add_consumo(trip_consuption)
    
    # Gera o conteúdo
    tex_content = latex_gen.render_template(builder.get_context())
    
    try:
        # Compila
        latex_gen.compile_pdf(tex_content, report_dir, filename_base=input_file.stem)
    except:
        return False

    # 6. EXPORTAÇÃO (DADOS)
    if instrument_type.upper() == 'STANDARD':
        logger.info(f'Arquivo de dados não foi salvo - Dados de entrada já em formato Standard')
    else:
        try:
            output_path = output_dir / f"{input_file.stem}_processed.parquet"
            df.to_parquet(output_path)
            logger.info(f"--- [6/6] Dados salvos em: {output_path} ---")
        except Exception as e:
            logger.error(f"ERRO ao salvar: {e}")
            return False
    
    # Encerra
    return True