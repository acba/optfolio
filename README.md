# 📈 OptiFolio: Otimizador de Carteira com Markowitz

Uma aplicação web interativa desenvolvida em Python e Streamlit que utiliza a Teoria Moderna de Portfólio (Markowitz) para otimizar carteiras de investimentos reais.

O sistema baixa dados de mercado em tempo real, calcula riscos, correlações e sugere a alocação ideal de ativos (Ações, FIIs, Criptomoedas, Stocks, etc.) baseada no perfil de risco do usuário.

## 🚀 Funcionalidades

*   **Dados Reais:** Integração com Yahoo Finance via `yfinance`.
*   **Detecção Inteligente:** Adiciona sufixo `.SA` automaticamente para ativos brasileiros.
*   **Otimização Matemática:** Utiliza `PyPortfolioOpt` para calcular a Fronteira Eficiente.
*   **Gestão de Risco:**
    *   Matriz de Correlação interativa.
    *   Classificação de risco em 5 níveis (Muito Baixo a Muito Alto).
    *   Cálculo de *Max Drawdown* histórico.
*   **Flexibilidade:**
    *   Upload de carteira via Excel/CSV.
    *   Definição de limites mínimo e máximo (% de alocação) por ativo.
    *   Escolha entre "Maximizar Sharpe Ratio" ou "Alvo de Volatilidade".

## 🛠️ Tecnologias Utilizadas

*   **Interface:** [Streamlit](https://streamlit.io/)
*   **Dados:** [Yfinance](https://pypi.org/project/yfinance/)
*   **Otimização:** [PyPortfolioOpt](https://pyportfolioopt.readthedocs.io/)
*   **Visualização:** Plotly Express & Graph Objects
*   **Manipulação:** Pandas & Numpy

## 📦 Instalação

1.  Clone o repositório:
    ```bash
    git clone https://github.com/seu-usuario/optifolio.git
    cd optifolio
    ```

2.  Crie um ambiente virtual (recomendado):
    ```bash
    python -m venv venv
    # No Windows:
    venv\Scripts\activate
    # No Linux/Mac:
    source venv/bin/activate
    ```

3.  Instale as dependências:
    ```bash
    pip install -r requirements.txt
    ```

## ▶️ Como Executar

Execute o comando abaixo no terminal:

```bash
streamlit run app.py
```

O navegador abrirá automaticamente no endereço http://localhost:8501.

## 📊 Estrutura do Projeto

optifolio/
├── app.py                  # Aplicação principal (Frontend)
├── requirements.txt        # Lista de bibliotecas
├── README.md               # Documentação
└── modules/                # Lógica de Backend
    ├── data_loader.py      # Coleta e tratamento de dados
    ├── optimizer.py        # Algoritmos de Markowitz
    └── visualizer.py       # Gráficos e métricas

## 📝 Exemplo de Uso
1. Adicione Ativos: Digite PETR4, VALE3, IVVB11 e BTC-USD na tabela.
2. Defina Limites: Diga que quer no máximo 10% (0.10) em Bitcoin e no mínimo 20% (0.20) em IVVB11.
3. Calcule: Clique no botão de processar.
4. Analise: Veja a fronteira eficiente e escolha seu nível de risco na barra deslizante.
5. Resultado: Veja quanto aportar (R$) em cada ativo na tabela final.
