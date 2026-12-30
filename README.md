# Data Pilot

Dashboard interativo de vendas em Streamlit combinado com um agente de conversação com *tool calling* via OpenRouter. As métricas são calculadas em Python e o modelo apenas escolhe as ferramentas e explica os resultados.

## Estrutura
- `app.py`: interface da aplicação (painel de métricas/gráficos e chat)
- `src/data_prep.py`: limpeza e preparação de dados
- `src/metrics.py`: cálculo de indicadores
- `src/llm_tools.py`: integração com OpenRouter e ferramentas
- `data/sales.csv`: base de vendas de entrada
- `.env.example`: modelo de variáveis de ambiente

## Como executar
1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
