# Usa una imagen base oficial de Python
FROM python:3.11-slim

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /app

# Copia los requisitos e instala las dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia el código de la aplicación
COPY app.py .

# Expone el puerto que usa Flask (5000 por defecto en app.py)
EXPOSE 5000

# Comando para correr la aplicación
# Usamos 'python app.py' que ya contiene app.run(host="0.0.0.0", port=5000)
CMD ["python", "app.py"]