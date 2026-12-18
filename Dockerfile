FROM python:3.13-slim
WORKDIR /app
COPY server.py index.html geral.html jogos.html sobrevivencia.html fazenda.html ./
ENV PYTHONUNBUFFERED=1 PORT=8080
EXPOSE 8080
CMD ["python", "server.py"]
