from ..core import dynamics, moving_avg
from ..compliance import validators
from ..ingestion import loader_car_test_data as extras


class ReportBuilder:

    """
    Classe de apoio para caregar os dados no template 'report.tex'
    """
    
    def __init__(self):
        self.context = dict()
        # Caso o ensaio não seja de partida a frio, essas informações aparecerão no relatório
        self.context['time_cold_start'] = 'Não aplicável'
        self.context['temp_arrefecimento'] = 'Não aplicável'
        self.context['vm_cold'] = 'Não aplicável'
        self.context['vmax_cold'] = 'Não aplicável'
        self.context['status_cold_start'] = 'Não aplicável'

    def add_extradata(self, car_data: extras.car_test_data) -> None:

        self.context['mmv'] = car_data['mmv']
        self.context['mom'] = car_data['mom']
        self.context['tipo_carro'] = car_data['tipo_carro']
        self.context['massa_ensaio'] = car_data['massa de ensaio']
        self.context['power_nominal'] = car_data['power_nominal']
        self.context['data_ensaio'] = car_data['dia_teste']
        self.context['realizado_por'] = car_data['realizado_por']
        self.context['fuel'] = car_data['fuel']
        self.context['tipo_ensaio'] = car_data['tipo_ensaio']
        self.context['num_rel_ref'] = car_data['num_report_ref']
        if (car_data['massa_CO2_f2'] == None or car_data['massa_CO2_f3'] == None):
            self.context['massa_CO2_ref'] = car_data['massa_CO2_f2f3']
        else:
            self.context['massa_CO2_ref'] = car_data['massa_CO2_f2'] + car_data['massa_CO2_f3']

    def add_altitudes(self, altitudes: dynamics.altitudes, ver_altitudes: validators.check_altitude) -> None:
        
        self.context['alt_min'] = altitudes['altitude mínima']
        self.context['alt_max'] = altitudes['altitude máxima']
        self.context['status_alt'] = ver_altitudes

    def add_temperaturas(self, dados_temp: dynamics.altitudes, ver_temperaturas: validators.check_temperaturas) -> None:

        self.context['temp_min'] = dados_temp['temperatura mínima']
        self.context['temp_max'] = dados_temp['temperatura máxima']
        self.context['status_temp'] = ver_temperaturas

    def add_dif_altitudes(self, altitudes: dynamics.altitudes, ver_altitudes: validators.check_dif_altitude) -> None:

        self.context['dif_alt'] = altitudes['dif altitude inicial e final']
        self.context['status_dif_alt'] = ver_altitudes

    def add_cold_start(self, cold_data: dynamics.partida_frio, ver_cold: validators.check_cold_start) -> None:

        self.context['time_cold_start'] = cold_data['Tempo da partida a frio']
        self.context['temp_arrefecimento'] = cold_data['Temperatura máxima de arrefecimento']
        self.context['vm_cold'] = cold_data['Velocidade média partida a frio']
        self.context['vmax_cold'] = cold_data['Velocidade máxima de partida a frio']
        self.context['status_cold_start'] = ', '.join(ver_cold) #Retorno de "check_cold_start" é uma lista de um ou dois itens.

    def add_trip_share(self, trip_share: dynamics.comp_percurso, ver_trip_share: validators.check_trip_composition,
                       nome_arquivo_grafico, electric: dynamics.shareEV = None) -> None:

        self.context['dist_total'] = trip_share['distância total']
        self.context['dist_urban'] = trip_share['distância urbano']
        self.context['prop_urban'] = 100 * trip_share['distância urbano'] / trip_share['distância total']
        self.context['vm_urban'] = trip_share['distância urbano'] / (trip_share['tempo urbano'] / 3600)
        self.context['num_par_10'] = trip_share['quantidade de paradas acima de 10s']
        self.context['maior_parada'] = trip_share['tempo de maior parada']
        self.context['total_paradas'] = trip_share['tempo total de paradas']
        self.context['dist_rural'] = trip_share['distância rural']
        self.context['prop_rural'] = 100.0 - self.context['prop_urban']
        self.context['vm_rural'] = trip_share['distância rural'] / (trip_share['tempo rural'] / 3600)
        self.context['vmax_rural'] = trip_share['velocidade máxima']
        self.context['tempo_total'] = trip_share['tempo total']
        if electric != None:
            self.context['prop_urb_electric'] = 100.0 * electric['Distância urbana em modo elétrico'] / trip_share['distância urbano']
            self.context['prop_rur_electric'] = 100.0 - self.context['prop_urb_electric']
        else:
            self.context['prop_urb_electric'] = 'Não aplicável'
            self.context['prop_rur_electric'] = 'Não aplicável'
        self.context['status_trip_share'] = ', '.join(ver_trip_share) #Retorno de "check_cold_start" é uma lista de um ou mais itens.
        self.context['graf_vel'] = nome_arquivo_grafico

    def add_dynamics(self, trip_dynamics: dynamics.dinamica_rde, ver_dynamics: validators.check_dynamic) -> None:

        self.context['acel_urban'] = trip_dynamics['aceleração positiva urbana']
        self.context['acel_rural'] = trip_dynamics['aceleração positiva rural']
        self.context['vapos_urban'] = trip_dynamics['v.apos[95] urbano']
        self.context['vapos_rural'] = trip_dynamics['v.apos[95] rural']
        self.context['vk_urban'] = trip_dynamics['vk urbano']
        self.context['vk_rural'] = trip_dynamics['vk rural']
        self.context['rpa_urban'] = trip_dynamics['RPA urbano']
        self.context['rpa_rural'] = trip_dynamics['RPA rural']
        self.context['status_dinamica'] = '. '.join(ver_dynamics)

    def add_ganho_cota(self, ganho_cota: dynamics.ganho_cota, ver_ganho_cota: validators.check_ganho_altitude) -> None:

        self.context['ganho_cota'] = ganho_cota
        self.context['status_ganho_cota'] = ver_ganho_cota

    def add_maws(self, maws_classificadas: moving_avg.janela_classificada, ver_maws: validators.check_maws,
                 nome_arquivo_grafico: str) -> None:
        
        self.context['num_total_maws'] = maws_classificadas['urbanas'] + maws_classificadas['rurais']
        self.context['num_urban_maws'] = maws_classificadas['urbanas']
        self.context['num_rural_maws'] = maws_classificadas['rurais']
        self.context['porc_urban_maws_ok'] = 100 * maws_classificadas['urbanas aprovadas'] / maws_classificadas['urbanas']
        self.context['porc_rural_maws_ok'] = 100 * maws_classificadas['rurais aprovadas'] / maws_classificadas['rurais']
        self.context['status_maws'] = ', '.join(ver_maws)
        self.context['nome_graf'] = nome_arquivo_grafico

    def add_mass_emissions(self, m_CO2: float, m_CO: float, m_THC: float, m_CH4: float, m_NOX: float) -> None:

        self.context['m_CO2'] = m_CO2
        self.context['m_CO'] = m_CO * 1000
        self.context['m_THC'] = m_THC * 1000
        self.context['m_CH4'] = m_CH4 * 1000
        self.context['m_NOX'] = m_NOX * 1000

    def add_esp_emissions(self, e_CO2: float, e_CO: float, e_THC: float, e_CH4: float, e_NOX: float,
                          e_NMOG: float, rfk: float) -> None:

        self.context['rfk'] = rfk
        self.context['e_CO2'] = e_CO2
        self.context['e_CO'] = e_CO * 1000
        self.context['e_THC'] = e_THC * 1000
        self.context['e_CH4'] = e_CH4 * 1000
        self.context['e_NOX'] = e_NOX * 1000
        self.context['e_NMOG'] = e_NMOG * 1000
        self.context['nomg_nox'] = 1000 * (e_NOX + e_NMOG)

    def add_consumo(self, consumo: float) -> float:

        self.context['consumo'] = consumo
        self.context['autonomia'] = 100.0 / consumo

    def get_context(self) -> dict:

        return self.context