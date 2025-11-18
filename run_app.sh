#!/bin/bash
echo "Iniciando interfaz grafica..."
(sleep 1 && python -m webbrowser -t "http://localhost:8501" &) && streamlit run app.py --server.headless=true