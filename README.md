# Dataviz - Visualizador de Detecções e Máscaras (v1.0)

Este projeto é uma ferramenta para visualização de frames de vídeo com sobreposição de bounding boxes e máscaras de segmentação, facilitando a inspeção de resultados de modelos de IA.

## Estrutura do Projeto

- `data/`: Contém os dados de exemplo (frames e predições).
  - `frames/`: Imagens originais.
  - `preds/`: Arquivos CSV e máscaras PNG.
- `viewer/`: Pacote Python da aplicação Flask.
  - `static/`: Arquivos estáticos (CSS/JS).
  - `templates/`: Templates HTML (Jinja2).
  - `app.py`, `routes.py`, `config.py`, etc.: Lógica modularizada.
  - `__main__.py`: Permite execução via `python -m viewer`.
  - `wsgi.py`: Ponto de entrada para servidores WSGI (Gunicorn).
- `requirements.txt`: Dependências do projeto.
- `Dockerfile`: Configuração para containerização.

## Como Rodar Localmente

1. Crie um ambiente virtual e instale as dependências:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

2. Execute o visualizador (a partir da raiz do projeto):
   ```bash
   python -m viewer
   ```
   Acesse `http://localhost:5000` no seu navegador.

## Como Rodar com Docker

1. Construa a imagem:
   ```bash
   docker build -t dataviz .
   ```

2. Execute o container:
   ```bash
   docker run -p 5000:5000 dataviz
   ```

## Configuração

A aplicação pode ser configurada via variáveis de ambiente ou argumentos de linha de comando. O repositório está organizado para facilitar o deploy e a extensão para novos modelos de segmentação.

| Variável | Descrição | Padrão |
|----------|-----------|---------|
| `IMG_DIR` | Diretório raiz das imagens | `data/frames` |
| `CSV_BBOX` | Caminho para o CSV de bounding boxes | (vazio) |
| `CSV_MASK` | Caminho(s) para o(s) CSV(s) de máscaras | `data/preds/sam3-sidewalk/detections.csv` |
| `MASK_DIR` | Diretório(s) base das máscaras | `data/preds/sam3-sidewalk` |
| `PORT` | Porta de execução | `5000` |

## Telas

<img width="2546" height="1404" alt="image" src="https://github.com/user-attachments/assets/9f8fd9a8-7683-4b0b-aa3b-d5a5dee75153" />

