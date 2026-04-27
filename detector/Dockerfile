FROM python:3.11-slim

WORKDIR /app

# Dipendenze di sistema per OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# PyTorch CPU prima degli altri pacchetti (evita il download della versione CUDA)
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-scarica il modello YOLO nell'immagine Docker per evitare download al primo avvio
RUN python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

CMD ["python", "main.py"]
