#!/bin/bash

# Script para iniciar toda la aplicación (backend + frontend)

echo "=========================================="
echo "  Iniciando PrestamosApp"
echo "=========================================="
echo ""

# Directorio base
DIR="$(cd "$(dirname "$0")" && pwd)"

# Iniciar backend en segundo plano
echo "Iniciando Backend..."
osascript -e "tell app \"Terminal\" to do script \"cd '$DIR' && ./run_backend.sh\""

# Esperar un momento para que el backend inicie
sleep 3

# Iniciar frontend en segundo plano
echo "Iniciando Frontend..."
osascript -e "tell app \"Terminal\" to do script \"cd '$DIR' && ./run_frontend.sh\""

echo ""
echo "=========================================="
echo "  Aplicación iniciada!"
echo ""
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo "  Frontend: http://localhost:5173"
echo "=========================================="
