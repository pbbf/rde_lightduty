import os
import subprocess
from datetime import datetime
from pathlib import Path
import jinja2
import logging

# Define onde estão os templates
BASE_DIR = Path(__file__).resolve().parents[2]
TEMPLATE_DIR = BASE_DIR / "templates"

# Carrega o logger padrão
logger = logging.getLogger(__name__)

def render_template(data_context: dict, template_name="report.tex") -> str:
    """
    Preenche o template LaTeX com os dados do dicionário (data_context).
    Retorna o conteúdo do arquivo .tex preenchido como string.
    """
    # Configura o ambiente do Jinja2 para ler arquivos da pasta templates
    template_loader = jinja2.FileSystemLoader(searchpath=TEMPLATE_DIR)
    
    # Configuração especial para LaTeX (opcional, mas ajuda a evitar conflitos)
    # Aqui estamos usando o padrão {{ }} mesmo, pois funciona bem para textos simples.
    env = jinja2.Environment(loader=template_loader)
    
    template = env.get_template(template_name)
    
    # Renderiza (mistura dados + template)
    return template.render(data_context)

def compile_pdf(tex_content: str, output_dir: Path, filename_base: str):
    """
    Salva o conteúdo .tex e executa o pdflatex para gerar o PDF.
    """
    # Garante que a pasta de saída existe (reports/)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    tex_filename = output_dir / f"{filename_base}.tex"
    pdf_filename = output_dir / f"{filename_base}.pdf"
    
    # 1. Salva o arquivo .tex preenchido
    with open(tex_filename, "w", encoding="utf-8") as f:
        f.write(tex_content)
        
    logger.info(f"Arquivo TEX gerado em: {tex_filename}")
    
    # 2. Roda o comando do Linux (pdflatex)
    # A opção -output-directory manda o PDF para a pasta certa
    # A opção -interaction=nonstopmode faz ele não travar se tiver erro no LaTeX
    try:
        cmd = [
            "pdflatex",
            "-interaction=nonstopmode",
            f"-output-directory={output_dir.absolute()}",
            tex_filename.absolute()
        ]
        
        print("Compilando PDF... (isso pode levar alguns segundos)")
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL) # stdout=DEVNULL esconde o log chato do latex
        
        logger.info(f"✅ PDF gerado com sucesso: {pdf_filename}")
        
    except subprocess.CalledProcessError as e:
        logger.error(f'Erro: {e}')
        logger.error("❌ Erro ao compilar o PDF. Verifique se o 'texlive' está instalado e se o .tex é válido.")
        logger.info(f"Tente rodar manualmente: pdflatex {tex_filename}")
        raise e
    except FileNotFoundError as e:
        logger.error(f'Erro: {e}')
        logger.error("❌ Comando 'pdflatex' não encontrado. Você instalou o LaTeX no Linux?")
        logger.info("Sugestão: sudo apt-get install texlive-latex-base texlive-fonts-recommended")
        raise e