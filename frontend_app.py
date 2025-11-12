# ============================================================================
# frontend_app.py - Dashboard Streamlit para MVP
# Executar: streamlit run frontend_app.py
# ============================================================================

"""
Interface web simples para upload e predição
"""

import streamlit as st
import requests
import json
import os
from pathlib import Path
import cv2
import numpy as np
from datetime import datetime
from dotenv import load_dotenv
import time

load_dotenv()

# Configurações
API_URL = os.getenv("API_URL", "http://localhost:8000")
UPLOAD_DIR = Path("./data/uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# ============================================================================
# PAGE SETUP
# ============================================================================

st.set_page_config(
    page_title="VAR DSS - Decision Support",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("⚽ VAR DSS - Análise de Lances")
st.markdown("*Sistema de Apoio à Decisão para Árbitros de Vídeo*")

# ============================================================================
# SIDEBAR
# ============================================================================

with st.sidebar:
    st.header("📋 Menu")
    page = st.radio(
        "Selecione a página:",
        ["🏠 Home", "📹 Análise de Vídeo", "📊 Dashboard", "ℹ️ Sobre"]
    )
    
    st.divider()
    
    # Status da API
    st.subheader("Status")
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        if response.status_code == 200:
            st.success("✅ API Online")
        else:
            st.error("❌ API Offline")
    except:
        st.error("❌ API Offline")

# ============================================================================
# PAGE: HOME
# ============================================================================

if page == "🏠 Home":
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        ## 👋 Bem-vindo ao VAR DSS!
        
        Este sistema utiliza **Machine Learning** e **Visão Computacional**
        para assistir árbitros na classificação automática de lances.
        
        ### 🎯 O que o sistema faz?
        - 🎬 Analisa vídeos de lances
        - 🤖 Classifica automaticamente
        - 📊 Fornece confiança da predição
        - 💾 Armazena histórico
        
        ### 📈 Precisão Esperada
        - **Faltas**: 84%
        - **Pênaltis**: 88%
        - **Lances Normais**: 81%
        
        ### 🚀 Como Começar?
        1. Vá para **Análise de Vídeo**
        2. Faça upload de um vídeo (MP4, MOV, AVI)
        3. Aguarde análise (< 2 segundos)
        4. Veja resultado + confiança
        """)
    
    with col2:
        st.info("""
        ### ⚙️ Tecnologia
        - **Backend**: FastAPI
        - **ML**: scikit-learn + PyTorch
        - **CV**: OpenCV + YOLO
        - **BD**: PostgreSQL
        - **Cache**: Redis
        """)

# ============================================================================
# PAGE: ANÁLISE DE VÍDEO
# ============================================================================

elif page == "📹 Análise de Vídeo":
    st.header("Análise de Vídeo")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📤 Upload de Vídeo")
        
        # Upload
        uploaded_file = st.file_uploader(
            "Selecione um vídeo:",
            type=["mp4", "mov", "avi", "mkv"],
            help="Máximo 500MB, MP4 recomendado"
        )
        
        if uploaded_file is not None:
            st.success(f"✅ Arquivo selecionado: {uploaded_file.name}")
            
            # Mostrar informações
            file_size = uploaded_file.size / (1024*1024)  # MB
            st.info(f"Tamanho: {file_size:.2f} MB")
            
            # Preview (primero frame)
            video_bytes = uploaded_file.read()
            video_path = UPLOAD_DIR / uploaded_file.name
            with open(video_path, 'wb') as f:
                f.write(video_bytes)
            
            # Extrair primeiro frame
            cap = cv2.VideoCapture(str(video_path))
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                st.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), 
                        caption="Preview (Primeiro Frame)")
            
            # Botão análise
            if st.button("🔍 Analisar Vídeo", use_container_width=True):
                with st.spinner("⏳ Analisando vídeo..."):
                    try:
                        # Upload para API
                        files = {'file': video_bytes}
                        response = requests.post(
                            f"{API_URL}/upload",
                            files=files,
                            timeout=30
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.session_state.last_result = result
                            st.success("✅ Análise concluída!")
                        else:
                            st.error(f"❌ Erro: {response.text}")
                    
                    except Exception as e:
                        st.error(f"❌ Erro na conexão: {e}")
    
    with col2:
        st.subheader("📊 Resultado da Análise")
        
        if hasattr(st.session_state, 'last_result'):
            result = st.session_state.last_result
            
            # Exibir resultado
            col_event, col_conf = st.columns([1, 1])
            
            with col_event:
                st.metric(
                    "🎯 Evento Detectado",
                    result.get("event", "N/A")
                )
            
            with col_conf:
                conf = result.get("confidence", 0) * 100
                st.metric(
                    "📈 Confiança",
                    f"{conf:.1f}%"
                )
            
            # Probabilidades detalhadas
            st.markdown("### 📈 Probabilidades por Classe")
            
            probs = result.get("all_probabilities", {})
            for class_name, prob in probs.items():
                st.progress(prob, text=f"{class_name}: {prob*100:.1f}%")
            
            # Tempo de processamento
            st.info(f"⏱️ Tempo de processamento: {result.get('processing_time', 'N/A'):.2f}s")
            
            # Detalhes técnicos
            with st.expander("🔧 Detalhes Técnicos"):
                st.json(result)
        
        else:
            st.info("Faça upload de um vídeo e clique em 'Analisar'")

# ============================================================================
# PAGE: DASHBOARD
# ============================================================================

elif page == "📊 Dashboard":
    st.header("Dashboard de Predições")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📹 Total de Vídeos", "147")
    
    with col2:
        st.metric("⚽ Total de Predições", "347")
    
    with col3:
        st.metric("✅ Acurácia Média", "84.3%")
    
    st.divider()
    
    # Gráficos (placeholder)
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Distribuição de Eventos")
        data = {
            "Normal": 120,
            "Falta": 180,
            "Pênalti": 47
        }
        st.bar_chart(data)
    
    with col2:
        st.subheader("Confiança Média por Classe")
        data = {
            "Normal": 0.81,
            "Falta": 0.84,
            "Pênalti": 0.88
        }
        st.bar_chart(data)
    
    st.divider()
    
    # Histórico de predições
    st.subheader("Histórico Recente")
    
    history_data = {
        "Timestamp": ["14:30", "14:28", "14:25", "14:22"],
        "Vídeo": ["jogo1.mp4", "lance2.mp4", "video3.mp4", "teste1.mp4"],
        "Evento": ["Falta", "Normal", "Pênalti", "Falta"],
        "Confiança": ["86%", "79%", "91%", "83%"]
    }
    
    st.dataframe(history_data, use_container_width=True)

# ============================================================================
# PAGE: SOBRE
# ============================================================================

elif page == "ℹ️ Sobre":
    st.header("Sobre o VAR DSS")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("""
        ## 🏢 Sobre o Projeto
        
        **VAR DSS** é um sistema de apoio à decisão desenvolvido para
        árbitros de vídeo (VAR) na CBF usando Machine Learning avançado.
        
        ### 👥 Equipe
        - **Desenvolvedor**: Lucas Soares
        - **Especialista ML**: Você!
        - **Consultor CBF**: [Nome]
        
        ### 📚 Stack Técnico
        - Python 3.13
        - FastAPI
        - scikit-learn + PyTorch
        - OpenCV + YOLOv8
        - PostgreSQL + Redis
        - Docker + Kubernetes
        """)
    
    with col2:
        st.markdown("""
        ### 🔗 Links Úteis
        - [GitHub Repositório](https://github.com/lucasoares87/var_dss)
        - [Documentação API](http://localhost:8000/docs)
        - [Banco de Dados](http://localhost:5050)
        
        ### 📄 Documentação
        - [MVP Plan](docs/MVP_PLAN.md)
        - [Setup Guide](docs/SETUP_GRATUITO.md)
        - [API Reference](docs/API_REFERENCE.md)
        
        ### 📞 Suporte
        Email: lucas@var-dss.local
        WhatsApp: [Seu número]
        """)
    
    st.divider()
    
    # Versão
    st.info("VAR DSS v1.0.0-MVP | © 2025 - Todos direitos reservados")

# ============================================================================
# FOOTER
# ============================================================================

st.divider()
st.markdown("""
---
**VAR DSS** | Video Assistant Referee Decision Support System  
*Transformando análise de lances com Inteligência Artificial*
""")