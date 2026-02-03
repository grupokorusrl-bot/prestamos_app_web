#!/bin/bash

# Script para iniciar el backend

cd "$(dirname "$0")/backend"

# Verificar si existe el entorno virtual
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
fi

# Activar entorno virtual
source venv/bin/activate

# Instalar dependencias
echo "Instalando dependencias..."
pip install -r requirements.txt -q

# Copiar .env si no existe
if [ ! -f ".env" ]; then
    cp .env.example .env 2>/dev/null || echo "Usando configuración por defecto"
fi

# Inicializar base de datos con usuarios por defecto
echo "Inicializando base de datos..."
python seed_db.py

# Iniciar servidor
echo ""
echo "=========================================="
echo "  PrestamosApp Backend"
echo "  http://localhost:8000"
echo "  Docs: http://localhost:8000/docs"
echo "=========================================="
echo ""

python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
