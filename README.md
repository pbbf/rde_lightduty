# Ferramenta de Análise RDE (NBR 17011:2025)

Sistema modular em Python para processamento, validação e geração de relatórios de ensaios de Real Driving Emissions (RDE).
Este repositório implementa cálculos e procedimentos baseados na norma ABNT NBR 17011:2025, mas o texto da norma não está incluído neste projeto.
O software contém apenas a lógica de cálculo; não há reprodução de trechos integrais, tabelas ou figuras protegidas por direitos autorais da ABNT.

Responsabilidade: O autor não fornece a norma nem garante que a implementação seja uma reprodução oficial ou completa da norma. Use por sua conta e risco.
Referência: Para a redação oficial, tabelas e orientações completas consulte a ABNT e adquira a norma original: ABNT NBR 17011:2025.
Licença: O código fonte aqui está licenciado sob MIT License (veja LICENSE). Isso não concede permissão para reproduzir ou distribuir material protegido da ABNT.
Uso comercial e redistribuição de documentos: Não inclua cópias da norma (PDFs, imagens, tabelas idênticas) no repositório. Se precisar redistribuir trechos protegidos, obtenha autorização da ABNT.

## Funcionalidades

* **Ingestão Agnóstica:** Lê dados de PEMS da HORIBA, AVL ou CSV genérico via configuração YAML.
* **Cálculos Dinâmicos:** Valida os passos "A", "B" e "C" da figura 2 da NBR 17011:2025.
* **Cálculos das emissões:** Calcula as emissões de CO2, CO, THC, CH4, NOX conforme item D.11 da NBR 17011.
* **Compliance:** Validação automática segundo a NBR 17011:2025.
* **Relatórios:** Geração automática de PDF com tabelas e gráficos via LaTeX.

## 🛠️ Instalação - Linux

1.  Clone o repositório.
2.  Crie um ambiente virtual:
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # Linux/Mac
    ```
3.  Instale as dependências:
    ```bash
    pip install -r requirements.txt
    ```
4.  Instale as dependências do LaTeX para relatórios:

    Para Linux (baseado em Ubuntu/Debian):
    ```bash
    sudo apt install texlive-latex-base texlive-latex-extra texlive-lang-portuguese texlive-fonts-recommended
    ```

    Para Linux (Fedora):
    ```bash
    sudo dnf install texlive-scheme-basic texlive-babel-portuguese texlive-collection-latexextra texlive-collection-fontsrecommended
    ```    

## ⚙️ Como Usar

Para processar um arquivo de ensaio:

```bash
python main.py --data "meu_ensaio" --extra "dados_carro.yaml" --type HORIBA --out "local/opcional"
```
Caso a opção "--out" não tenha sido fornecida, o relatório será salvo na pasta "reports" e os dados processados
na pasta "data/processed".
Sendo:
* "meu_ensaio" - Arquivo "csv", "txt", "xlsx" ou "parquet", contendo os dados recolhidos pelo PEMS durante o ensaio RDE.
* "dados_carro.yam" - Arquivo em formato "yaml" com os dados adicionais do carro e do ensaio - Copiar modelo da pasta "templates"

Caso seja necessário adicionar uma configuração de nomes de colunas de um arquivo de entrada do PEMS, adicionar no arquivo "instruments.yaml" na pasa "config", seguindo o modelo dos anteriores (Já consta configurações para Horiba, AVL e Sensor - Mas pode haver necessidade de acrescentar outros desses mesmos fabricantes, dadas as possívei variações de unidades / nomes de colunas).