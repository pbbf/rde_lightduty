import sys
import argparse
import logging
from pathlib import Path
from src.pipeline import run_rde_analysis

# Configuração básica de diretórios
BASE_DIR = Path(__file__).parent
DATA_PROCESSED = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"

def setup_logging():
    """Configura o sistema de logs para salvar em arquivo e mostrar na tela."""
    log_filename = BASE_DIR / "project_rde.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename), # Salva no arquivo
            logging.StreamHandler(sys.stdout)  # Mostra no terminal
        ]
    )

def main():
    # 1. Configura os Logs
    setup_logging()
    
    # 2. Configura a leitura de argumentos da linha de comando
    parser = argparse.ArgumentParser(description="Ferramenta de Análise RDE Automatizada (NBR 17011)")
    
    # Argumento: Arquivo de entrada (Obrigatório)
    parser.add_argument(
        '-d', '--data', 
        type=str, 
        required=True, 
        help="Caminho para o arquivo de dados brutos (CSV/Excel/parquet)"
    )

    # Argumento: Arquivo de entrada de dados adicionais (Obrigatório)
    parser.add_argument(
        '-e', '--extra', 
        type=str, 
        required=True, 
        help="Caminho para o arquivo de dados adicionais 'yaml'"
    )
    
    # Argumento: Tipo de Instrumento (Opcional, padrão AVL se não informar)
    parser.add_argument(
        '-t', '--type', 
        type=str, 
        default='AVL',
        help="Fabricante do PEMS (ex: AVL, HORIBA)"
    )

    # Argumento: Local opcional para salvar os relatórios e dados tratados
    parser.add_argument(
        '-o', '--out', 
        type=str,
        required=False,
        help="Caminho opcional para salvar relatório e dados tratados"
    )
    
    args = parser.parse_args()
    
    # Converte string para Path
    input_path = Path(args.data)
    input_path_extra = Path(args.extra)
    
    # Verifica se o usuário passou um caminho relativo ou absoluto para os dados principais
    if not input_path.exists():
        # Tenta procurar dentro de data/raw se não achar direto
        input_path = BASE_DIR / "data" / "raw" / args.data
        
    if not input_path.exists():
        logging.error(f"Arquivo não encontrado: {args.data}")
        sys.exit(1)

    # Verifica se o usuário passou um caminho relativo ou absoluto para os dados adicionais
    if not input_path_extra.exists():
        # Tenta procurar dentro de data/raw se não achar direto
        input_path_extra = BASE_DIR / "data" / "raw" / args.extra
        
    if not input_path_extra.exists():
        logging.error(f"Arquivo não encontrado: {args.extra}")
        sys.exit(1)

    logging.info(f"Iniciando análise para: {input_path.name} e {input_path_extra}")
    logging.info(f"Instrumento selecionado: {args.type}")

    # 5. Verifica se o argumento opcional foi usado e se ele é válido
    # caso seja válido, toda a saída é redirecionada para args.out
    output_opcional = None
    if args.out != None:        
        if not Path(args.out).exists():
            logging.warning(f'O caminho opcional de envio dos relatórios e dados {output_opcional} não existe. \
                            Dados salvos no local padrão.')
        else:
            output_opcional = Path(args.out)

    # 4. Chama o Pipeline
    if output_opcional == None:
        sucesso = run_rde_analysis(
            input_file=input_path,
            output_dir=DATA_PROCESSED,
            instrument_type=args.type,
            car_data_file=input_path_extra
            )
    else:
        sucesso = run_rde_analysis(
            input_file=input_path,
            output_dir=output_opcional,
            instrument_type=args.type,
            car_data_file=input_path_extra,
            optional_report_dir=output_opcional
            )
    
    if sucesso:
        logging.info("Processo finalizado com SUCESSO! 🚀")
        if output_opcional == None:
            logging.info(f"Relatório disponível em: {REPORTS_DIR}")
        else:
            logging.info(f"Relatório disponível em: {output_opcional}")
        sys.exit(0)
    else:
        logging.error("Ocorreu um erro crítico durante a análise.")
        sys.exit(1)

if __name__ == "__main__":
    main()