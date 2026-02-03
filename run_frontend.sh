#!/bin/bash

# Script para iniciar el frontend

cd "$(dirname "$0")/frontend"

# Verificar si existe node_modules
if [ ! -d "node_modules" ]; then
    echo "Instalando dependencias..."
    npm install
fi

# Iniciar servidor de desarrollo
echo ""
echo "=========================================="
echo "  PrestamosApp Frontend"
echo "  http://localhost:5173"
echo "=========================================="
echo ""

npm run dev
