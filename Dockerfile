FROM python:3.11-slim

WORKDIR /app

# Instala dependências do sistema necessárias para Pillow/Scipy se necessário
RUN apt-get update && apt-get install -y \
    libopenjp2-7 \
    libtiff6 \
    && rm -rf /var/lib/apt/lists/*

# Copia requirements e instala
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código do viewer
COPY viewer/ /app/viewer/

# Copia os dados de exemplo (opcional, mas bom para o repo inicial)
COPY data/ /app/data/

# Define variáveis de ambiente padrão
ENV IMG_DIR=/app/data/frames
ENV CSV_BBOX=/app/data/preds/project-sidewalk/predictions.general.csv
ENV CSV_MASK=/app/data/preds/sam3-sidewalk/detections.csv
ENV MASK_DIR=/app/data/preds/sam3-sidewalk
ENV PORT=5000

EXPOSE 5000

WORKDIR /app
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "viewer.wsgi:application"]
