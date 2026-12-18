FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libstdc++6 && rm -rf /var/lib/apt/lists/*
WORKDIR /studio
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY static static
COPY app.py story.py cartoon.py .
RUN useradd -m maya && mkdir data && chown maya data
USER maya
EXPOSE 5050
CMD ["python","-c","import app;app.app.run(host='0.0.0.0',port=5050)"]
