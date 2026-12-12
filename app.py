import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from datetime import datetime, timezone, timedelta
from pathlib import Path
try:
    from zoneinfo import ZoneInfo
    FUSO_BRASIL = ZoneInfo("America/Sao_Paulo")
except Exception:
    FUSO_BRASIL = timezone(timedelta(hours=-3))

import os
import re
import unicodedata
import time
import psycopg
from psycopg.rows import dict_row
from PIL import Image


def obter_agora_brasil():
    """Retorna datetime oficial de Brasília."""
    return datetime.now(FUSO_BRASIL)


# -------------------------------------------------------------
# 1. CONFIGURAÇÃO DA PÁGINA E CSS (GRADIENTE ROXO + 100% LIGHT MODE)
# -------------------------------------------------------------
st.set_page_config(
    page_title="Gestão de Frota",
    page_icon="🚗",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
        /* Oculta containers vazios e barras nativas do Streamlit */
        div[data-testid="stMarkdownContainer"]:empty,
        div[data-testid="stMarkdownContainer"]:has(> style:only-child),
        div[data-testid="element-container"]:has(> div[data-testid="stMarkdownContainer"]:empty),
        div[data-testid="element-container"]:has(> div[data-testid="stMarkdownContainer"] > style:only-child),
        div[data-testid="element-container"]:has(iframe[height="0"]),
        iframe[height="0"],
        section[data-testid="stSidebar"],
        [data-testid="stSidebar"],
        header[data-testid="stHeader"],
        [data-testid="stHeader"],
        div[data-testid="stSidebarCollapsedControl"],
        [data-testid="stSidebarCollapsedControl"],
        button[data-testid="baseButton-headerNoPadding"],
        #MainMenu, footer, .stDeployButton, [data-testid="stToolbarActions"],
        [data-testid="manage-app-button"], div[data-testid="stDecoration"] {
            display: none !important;
            visibility: hidden !important;
            height: 0px !important;
            width: 0px !important;
            margin: 0px !important;
            padding: 0px !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        /* =====================================================================
           FUNDO GRADIENTE ROXO ORIGINAL DA PÁGINA
           ===================================================================== */
        :root,
        html,
        body,
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stAppViewContainer"] > .main,
        [data-theme="dark"],
        [data-theme="light"] {
            color-scheme: light !important;
            --primary-color: #2563EB !important;
            --background-color: #FFFFFF !important;
            --secondary-background-color: #FFFFFF !important;
            --text-color: #0F172A !important;
            background-color: #110426 !important;
            background-image: 
                radial-gradient(at 93.6% 5.6%, hsla(267.8, 100%, 14%, 1) 0%, hsla(267.8, 100%, 14%, 0) 100%), 
                radial-gradient(at 49.6% 50.1%, hsla(264.1, 100%, 20%, 1) 0%, hsla(264.1, 100%, 20%, 0) 100%), 
                radial-gradient(at 37.0% 89.3%, hsla(240.8, 100%, 29%, 1) 0%, hsla(240.8, 100%, 29%, 0) 100%) !important;
            background-attachment: fixed !important;
            background-size: cover !important;
        }

        /* Card Central Branco */
        .block-container,
        div[data-testid="stAppViewContainer"] > .main > .block-container,
        div[data-testid="stAppViewBlockContainer"] {
            background-color: #FFFFFF !important;
            border-radius: 20px !important;
            padding-top: 14px !important;
            padding-left: 28px !important;
            padding-right: 28px !important;
            padding-bottom: 34px !important;
            margin-top: 1.2rem !important;
            margin-bottom: 2.5rem !important;
            max-width: 680px !important;
            box-shadow: 0 20px 45px rgba(0, 0, 0, 0.32) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
        }

        /* Menu do Condutor (Expander com Gradiente Roxo Original) */
        div[data-testid="stExpander"] {
            border: 1px solid rgba(147, 51, 234, 0.4) !important;
            border-radius: 12px !important;
            background-color: #110426 !important;
            background-image: 
                radial-gradient(at 93% 5%, hsla(267.8, 100%, 18%, 1) 0%, transparent 100%),
                radial-gradient(at 49% 50%, hsla(264.1, 100%, 25%, 1) 0%, transparent 100%),
                radial-gradient(at 37% 89%, hsla(240.8, 100%, 32%, 1) 0%, transparent 100%) !important;
            margin-top: 0px !important;
            margin-bottom: 12px !important;
            box-shadow: 0 4px 14px rgba(17, 4, 38, 0.25) !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }

        div[data-testid="stExpander"] summary::-webkit-details-marker,
        div[data-testid="stExpander"] summary::marker {
            display: none !important;
        }

        div[data-testid="stExpander"] summary svg,
        div[data-testid="stExpander"] [data-testid="stExpanderToggleIcon"],
        div[data-testid="stExpander"] summary > span:first-child:has(svg),
        div[data-testid="stExpander"] summary > div:first-child:has(svg) {
            display: none !important;
            visibility: hidden !important;
            width: 0px !important;
            height: 0px !important;
        }

        div[data-testid="stExpander"] summary {
            padding: 10px 18px !important;
            font-size: 0.95rem !important;
            font-weight: 700 !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            background-color: transparent !important;
            letter-spacing: 0.02em !important;
            list-style: none !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
            width: 100% !important;
            box-sizing: border-box !important;
            user-select: none !important;
            cursor: pointer !important;
            border-radius: 11px !important;
            transition: all 0.2s ease-in-out !important;
        }

        div[data-testid="stExpander"] summary:hover {
            filter: brightness(1.15) !important;
            box-shadow: 0 0 16px rgba(168, 85, 247, 0.45) !important;
        }

        div[data-testid="stExpander"] div[data-testid="stExpanderDetails"] {
            width: 100% !important;
            box-sizing: border-box !important;
            padding: 16px 18px !important;
            background-color: #FFFFFF !important;
            border-radius: 0 0 12px 12px !important;
            border-top: 1px solid #E2E8F0 !important;
        }

        .logo-wrapper {
            margin-top: 0px !important;
            padding-top: 0px !important;
            margin-bottom: 4px !important;
        }

        h1, h2, h3, h4, h5, h6, p, span, label {
            color: #0F172A !important;
        }

        .stWidgetLabel p, label p {
            color: #334155 !important;
            font-weight: 600 !important;
            font-size: 0.90rem !important;
            margin-bottom: 4px !important;
        }

        .corporate-header {
            background: transparent !important;
            padding: 0 0 12px 0 !important;
            text-align: center !important;
            border-bottom: 1px solid #E2E8F0 !important;
            margin-bottom: 1.3rem !important;
        }
        .corporate-title {
            font-size: 1.45rem !important;
            font-weight: 700 !important;
            color: #0F172A !important;
            margin: 4px 0 2px 0 !important;
            letter-spacing: -0.025em !important;
        }
        .corporate-subtitle {
            font-size: 1.15rem !important;
            color: #475569 !important;
            margin: 0 !important;
            font-weight: 600 !important;
            letter-spacing: -0.015em !important;
        }

        .section-subheading {
            font-size: 1.05rem !important;
            font-weight: 600 !important;
            color: #1E293B !important;
            margin-bottom: 1rem !important;
            margin-top: 0.4rem !important;
            letter-spacing: -0.01em !important;
        }

        [data-testid="stForm"] {
            background-color: #FFFFFF !important;
            border: none !important;
            box-shadow: none !important;
            padding: 0px !important;
        }

        .card-vehicle-info {
            background-color: #F8FAFC !important;
            border: 1px solid #E2E8F0 !important;
            border-left: 4px solid #2563EB !important;
            padding: 14px 16px !important;
            border-radius: 10px !important;
            margin: 14px 0 !important;
            color: #334155 !important;
            line-height: 1.6 !important;
            font-size: 0.92rem !important;
        }

        .card-active-trip {
            background-color: #EFF6FF !important;
            border: 1px solid #BFDBFE !important;
            padding: 16px !important;
            border-radius: 12px !important;
            margin-bottom: 1.3rem !important;
            color: #1E3A8A !important;
            line-height: 1.65 !important;
            font-size: 0.93rem !important;
        }
        .card-active-trip b {
            color: #1E3A8A !important;
        }

        /* =====================================================================
           MENSAGENS DE ALERTA (WARNING, ERROR, SUCCESS, INFO) EM TEMA CLARO
           ===================================================================== */
        div[data-testid="stAlert"] {
            background-color: #FEF3C7 !important;
            border: 1px solid #F59E0B !important;
            border-radius: 12px !important;
            color: #78350F !important;
            padding: 14px 16px !important;
        }
        div[data-testid="stAlert"] p,
        div[data-testid="stAlert"] span,
        div[data-testid="stAlert"] div,
        div[data-testid="stAlert"] strong,
        div[data-testid="stAlert"] b {
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
        }
        div[data-testid="stAlert"] svg {
            fill: #B45309 !important;
            color: #B45309 !important;
        }

        /* =====================================================================
           CAMPOS DE FORMULÁRIO 100% BRANCOS (DATA INICIAL/FINAL, HORA INICIAL/FINAL, KM, PLACA, DESTINO)
           ===================================================================== */
        [data-testid="stTextInput"] div[data-baseweb="input"],
        [data-testid="stTextInput"] div[data-baseweb="base-input"],
        [data-testid="stTextInput"] div[data-baseweb="input"] > div,
        [data-testid="stNumberInput"] div[data-baseweb="input"],
        [data-testid="stNumberInput"] div[data-baseweb="base-input"],
        [data-testid="stNumberInput"] div[data-baseweb="input"] > div,
        [data-testid="stNumberInputContainer"],
        [data-testid="stDateInput"] div[data-baseweb="input"],
        [data-testid="stDateInput"] div[data-baseweb="base-input"],
        [data-testid="stDateInput"] div[data-baseweb="input"] > div,
        [data-testid="stDateInput"] > div,
        [data-testid="stTimeInput"] div[data-baseweb="select"],
        [data-testid="stTimeInput"] div[data-baseweb="select"] > div,
        [data-testid="stTimeInput"] div[data-baseweb="select"] > div > div,
        [data-testid="stTimeInput"] div[data-baseweb="input"],
        [data-testid="stTimeInput"] > div,
        [data-testid="stSelectbox"] div[data-baseweb="select"],
        [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
        [data-testid="stSelectbox"] div[data-baseweb="select"] > div > div,
        div[data-baseweb="input"],
        div[data-baseweb="base-input"],
        div[data-baseweb="select"],
        div[data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            background: #FFFFFF !important;
            color: #0F172A !important;
            border-radius: 8px !important;
        }

        div[data-baseweb="input"],
        div[data-baseweb="select"] > div,
        div[data-testid="stNumberInputContainer"] {
            border: 1px solid #CBD5E1 !important;
        }

        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="select"]:focus-within,
        div[data-testid="stNumberInputContainer"]:focus-within {
            background-color: #FFFFFF !important;
            border-color: #2563EB !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15) !important;
        }

        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-testid="stTimeInput"] input,
        [data-testid="stTimeInput"] div[data-baseweb="select"] span,
        [data-testid="stTimeInput"] div[data-baseweb="select"] div,
        [data-testid="stSelectbox"] div[data-baseweb="select"] span,
        [data-testid="stSelectbox"] div[data-baseweb="select"] div,
        input[type="text"],
        input[type="number"],
        input[type="password"],
        input[type="date"],
        input[type="time"] {
            background-color: #FFFFFF !important;
            background: #FFFFFF !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            caret-color: #0F172A !important;
            border: none !important;
            font-size: 0.94rem !important;
            font-weight: 500 !important;
        }

        input::placeholder {
            color: #94A3B8 !important;
            -webkit-text-fill-color: #94A3B8 !important;
            opacity: 1 !important;
        }

        [data-testid="stNumberInput"] button,
        [data-testid="stTextInput"] button,
        div[data-baseweb="input"] button {
            background-color: #FFFFFF !important;
            background: #FFFFFF !important;
            color: #334155 !important;
            border: none !important;
        }

        [data-testid="stNumberInput"] button:hover,
        [data-testid="stTextInput"] button:hover,
        div[data-baseweb="input"] button:hover {
            background-color: #F1F5F9 !important;
        }

        [data-testid="stSelectbox"] svg,
        [data-testid="stTimeInput"] svg,
        [data-testid="stDateInput"] svg,
        [data-testid="stTextInput"] svg,
        [data-testid="stNumberInput"] svg {
            fill: #475569 !important;
            color: #475569 !important;
        }

        /* Popovers (Menus suspensos de Veículo, Hora e Calendário de Data) em Branco */
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        div[data-baseweb="popover"] ul,
        div[data-baseweb="popover"] li,
        ul[data-baseweb="menu"],
        ul[data-baseweb="menu"] li,
        ul[data-baseweb="menu"] div,
        ul[data-baseweb="menu"] span,
        div[data-baseweb="calendar"],
        div[data-baseweb="calendar"] div,
        div[data-baseweb="calendar"] button,
        div[data-baseweb="calendar"] span,
        div[data-baseweb="calendar"] select {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
        }

        ul[data-baseweb="menu"] li:hover,
        ul[data-baseweb="menu"] li[aria-selected="true"],
        div[data-baseweb="calendar"] button:hover {
            background-color: #EFF6FF !important;
            color: #1D4ED8 !important;
            -webkit-text-fill-color: #1D4ED8 !important;
        }

        input:-webkit-autofill,
        input:-webkit-autofill:hover,
        input:-webkit-autofill:focus,
        input:-webkit-autofill:active {
            -webkit-box-shadow: 0 0 0 30px #FFFFFF inset !important;
            -webkit-text-fill-color: #0F172A !important;
            transition: background-color 5000s ease-in-out 0s;
        }

        /* =====================================================================
           BOTÕES PRINCIPAIS COM GRADIENTE ROXO ORIGINAL
           ===================================================================== */
        div[data-testid="stFormSubmitButton"] > button,
        div.stButton > button[kind="primary"] {
            background-color: #110426 !important;
            background-image: 
                radial-gradient(at 93% 5%, hsla(267.8, 100%, 18%, 1) 0%, transparent 100%),
                radial-gradient(at 49% 50%, hsla(264.1, 100%, 25%, 1) 0%, transparent 100%),
                radial-gradient(at 37% 89%, hsla(240.8, 100%, 32%, 1) 0%, transparent 100%) !important;
            background-size: cover !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            border: 1px solid rgba(147, 51, 234, 0.45) !important;
            border-radius: 12px !important;
            height: 50px !important;
            min-height: 50px !important;
            font-size: 1rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.02em !important;
            box-shadow: 0 4px 16px rgba(17, 4, 38, 0.35) !important;
            cursor: pointer !important;
            transition: all 0.2s ease-in-out !important;
            width: 100% !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
            box-sizing: border-box !important;
            margin-top: 14px !important;
        }

        div[data-testid="stFormSubmitButton"] > button p,
        div[data-testid="stFormSubmitButton"] > button span,
        div.stButton > button[kind="primary"] p,
        div.stButton > button[kind="primary"] span {
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }

        div[data-testid="stFormSubmitButton"] > button:hover,
        div.stButton > button[kind="primary"]:hover {
            filter: brightness(1.18) !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(168, 85, 247, 0.5) !important;
            border-color: rgba(168, 85, 247, 0.75) !important;
        }

        /* Botões secundários do Menu do Condutor em Branco */
        div[data-testid="stExpanderDetails"] div.stButton > button,
        div.stButton > button[kind="secondary"] {
            background-color: #FFFFFF !important;
            background-image: none !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            font-weight: 600 !important;
        }

        div[data-testid="stExpanderDetails"] div.stButton > button p,
        div[data-testid="stExpanderDetails"] div.stButton > button span,
        div.stButton > button[kind="secondary"] p,
        div.stButton > button[kind="secondary"] span {
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
        }

        div[data-testid="stExpanderDetails"] div.stButton > button:hover,
        div.stButton > button[kind="secondary"]:hover {
            background-color: #F8FAFC !important;
            border-color: #94A3B8 !important;
        }
    </style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# 1.1 BLINDAGEM JAVASCRIPT EM TEMPO REAL PARA FORÇAR INPUTS E ALERTAS CLAROS
# -------------------------------------------------------------
components.html(
    """
    <script>
      (function() {
        const doc = window.parent.document;

        function forcarTemaClaro() {
          // 1. Força atributos de tema claro na raiz
          doc.documentElement.setAttribute('data-theme', 'light');
          doc.body.setAttribute('data-theme', 'light');
          const appRoot = doc.querySelector('.stApp');
          if (appRoot) appRoot.setAttribute('data-theme', 'light');

          // 2. Força fundo branco em todos os containers de input, select, data e hora
          const seletoresBrancos = [
            '[data-testid="stTextInput"] div',
            '[data-testid="stNumberInput"] div',
            '[data-testid="stDateInput"] div',
            '[data-testid="stTimeInput"] div',
            '[data-testid="stSelectbox"] div',
            '[data-testid="stNumberInputContainer"]',
            'div[data-baseweb="input"]',
            'div[data-baseweb="base-input"]',
            'div[data-baseweb="select"]',
            'div[data-baseweb="select"] > div',
            'div[data-baseweb="popover"]',
            'div[data-baseweb="popover"] > div',
            'ul[data-baseweb="menu"]',
            'div[data-baseweb="calendar"]'
          ];
          doc.querySelectorAll(seletoresBrancos.join(',')).forEach(el => {
            el.style.setProperty('background-color', '#FFFFFF', 'important');
            el.style.setProperty('background', '#FFFFFF', 'important');
            el.style.setProperty('color', '#0F172A', 'important');
          });

          // 3. Força texto escuro em todos os inputs e textos internos dos widgets
          doc.querySelectorAll('input, [data-testid="stDateInput"] *, [data-testid="stTimeInput"] *, [data-testid="stSelectbox"] *, [data-testid="stTextInput"] *, [data-testid="stNumberInput"] *, ul[data-baseweb="menu"] *, div[data-baseweb="calendar"] *').forEach(el => {
            const tag = el.tagName ? el.tagName.toLowerCase() : '';
            if (tag === 'svg' || tag === 'path') return;
            el.style.setProperty('background-color', '#FFFFFF', 'important');
            el.style.setProperty('color', '#0F172A', 'important');
            el.style.setProperty('-webkit-text-fill-color', '#0F172A', 'important');
          });

          // 4. Força alertas (st.warning, st.error, st.success, st.info) com fundo claro e fonte escura legível
          doc.querySelectorAll('div[data-testid="stAlert"]').forEach(alerta => {
            const txt = (alerta.innerText || '').toLowerCase();
            let bg = '#EFF6FF';
            let border = '#93C5FD';
            if (txt.includes('indisponível') || txt.includes('incorretos') || txt.includes('erro') || txt.includes('por favor') || txt.includes('duplicado') || txt.includes('não pode')) {
              bg = '#FEF2F2';
              border = '#FCA5A5';
            } else if (txt.includes('andamento') || txt.includes('aberto') || txt.includes('aguarde') || txt.includes('nenhum veículo')) {
              bg = '#FFFBEB';
              border = '#FCD34D';
            } else if (txt.includes('sucesso') || txt.includes('iniciada') || txt.includes('finalizada')) {
              bg = '#ECFDF5';
              border = '#6EE7B7';
            }
            alerta.style.setProperty('background-color', bg, 'important');
            alerta.style.setProperty('border-color', border, 'important');
            alerta.querySelectorAll('*').forEach(child => {
              const t = child.tagName ? child.tagName.toLowerCase() : '';
              if (t === 'svg' || t === 'path') return;
              child.style.setProperty('background-color', 'transparent', 'important');
              child.style.setProperty('color', '#0F172A', 'important');
              child.style.setProperty('-webkit-text-fill-color', '#0F172A', 'important');
            });
          });

          // 5. Mantém o summary do Menu do Condutor com texto branco sobre o gradiente roxo
          doc.querySelectorAll('div[data-testid="stExpander"] summary, div[data-testid="stExpander"] summary *').forEach(el => {
            el.style.setProperty('color', '#FFFFFF', 'important');
            el.style.setProperty('-webkit-text-fill-color', '#FFFFFF', 'important');
          });
        }

        forcarTemaClaro();
        const observer = new MutationObserver(() => forcarTemaClaro());
        observer.observe(doc.body, { childList: true, subtree: true, attributes: true });
        setInterval(forcarTemaClaro, 350);
      })();
    </script>
    """,
    height=0,
    width=0
)

# -------------------------------------------------------------
# 2. CONFIGURAÇÃO DO BANCO DE DADOS SUPABASE (MESMO DO dashbord_frota)
# -------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

DATABASE_URL = "postgresql://postgres.asptoykwjnpxwvnixslw:napoleao140205@aws-1-us-east-1.pooler.supabase.com:6543/postgres"


def get_db_connection(autocommit: bool = False):
    conn = psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
        connect_timeout=15,
        autocommit=autocommit,
        prepare_threshold=None
    )
    conn.execute("SET client_encoding TO 'UTF8'")
    return conn


# -------------------------------------------------------------
# 3. SUPORTE A LOGOTIPO CORPORATIVO E IMAGEM DA FROTA
# -------------------------------------------------------------
def obter_caminho_logotipo():
    caminhos_possiveis = [
        BASE_DIR / "static" / "img" / "Logotipo.png",
        Path.cwd() / "static" / "img" / "Logotipo.png",
        BASE_DIR / "static" / "img" / "logotipo.png",
        BASE_DIR / "Logotipo.png",
        Path.cwd() / "Logotipo.png",
    ]
    for caminho in caminhos_possiveis:
        if caminho.is_file():
            return str(caminho)
    return None


def obter_caminho_imagem_frota():
    caminhos_possiveis = [
        BASE_DIR / "static" / "img" / "Frota.png",
        Path.cwd() / "static" / "img" / "Frota.png",
        BASE_DIR / "static" / "img" / "frota.png",
        BASE_DIR / "Frota.png",
        BASE_DIR / "frota.png",
        Path.cwd() / "Frota.png",
    ]
    for caminho in caminhos_possiveis:
        if caminho.is_file():
            return str(caminho)
    return None


def renderizar_cabecalho(subtitulo="Portal de Acesso do Condutor"):
    caminho_logo = obter_caminho_logotipo()
    st.markdown('<div class="logo-wrapper">', unsafe_allow_html=True)
    if caminho_logo:
        try:
            col_l1, col_logo, col_l2 = st.columns([1, 1.4, 1])
            with col_logo:
                st.image(Image.open(caminho_logo), use_container_width=True)
        except Exception:
            st.markdown('<div class="corporate-title" style="text-align: center;">🚗 Controle de Frotas</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="corporate-title" style="text-align: center;">🚗 Controle de Frotas</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown(f'<div class="corporate-header"><p class="corporate-subtitle">{subtitulo}</p></div>', unsafe_allow_html=True)


# -------------------------------------------------------------
# 4. FUNÇÕES DE SUPORTE E LEITURA/GRAVAÇÃO NO SUPABASE
# -------------------------------------------------------------
def normalizar_texto(texto):
    if texto is None:
        return ""
    if not isinstance(texto, str):
        texto = str(texto)
    texto = unicodedata.normalize('NFKD', texto).encode('ASCII', 'ignore').decode('ASCII')
    return re.sub(r'\s+', ' ', texto).strip().lower()


def limpar_placa(placa_str):
    return re.sub(r'[^A-Za-z0-9]', '', str(placa_str or '')).upper()


def eh_vazio_ou_nan(val):
    if val is None:
        return True
    s = str(val).strip().lower()
    return s in ["", "nan", "none", "null", "-", "--", "nat"]


def extrair_inteiro_km(valor):
    """Higieniza qualquer formato para int puro."""
    if valor is None:
        return 0
    s = str(valor).split(",")[0].split(".")[0].strip()
    s = re.sub(r'[^0-9]', '', s)
    return int(s) if s else 0


def calcular_duracao(data_ini_str, hora_ini_str, data_fim_obj, hora_fim_obj):
    """Calcula a duração total e retorna no formato HH:MM:SS."""
    try:
        dt_ini = datetime.strptime(f"{data_ini_str.strip()} {hora_ini_str.strip()}", "%d/%m/%Y %H:%M:%S")
    except Exception:
        try:
            dt_ini = datetime.strptime(f"{data_ini_str.strip()} {hora_ini_str.strip()}", "%d/%m/%Y %H:%M")
        except Exception:
            return ""

    dt_fim = datetime.combine(data_fim_obj, hora_fim_obj)
    if dt_fim < dt_ini:
        return "00:00:00"

    total_segundos = int((dt_fim - dt_ini).total_seconds())
    horas = total_segundos // 3600
    minutos = (total_segundos % 3600) // 60
    segundos = total_segundos % 60
    return f"{horas:02d}:{minutos:02d}:{segundos:02d}"


@st.cache_data(ttl=30)
def carregar_usuarios():
    """Busca os condutores e acessos na tabela usuario_frota do Supabase."""
    try:
        with get_db_connection(autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT COALESCE(usuario, '') AS usuario,
                           COALESCE(senha, '') AS senha,
                           COALESCE(nome, usuario, 'Condutor') AS nome,
                           COALESCE(acesso, 'Geral') AS acesso_local
                    FROM usuario_frota
                    ORDER BY nome ASC
                """)
                rows = cur.fetchall() or []
                if rows:
                    df = pd.DataFrame([dict(r) for r in rows])
                    df["usuario"] = df["usuario"].astype(str).str.strip().str.lower()
                    df["senha"] = df["senha"].astype(str).str.strip()
                    df["nome"] = df["nome"].astype(str).str.strip()
                    df["acesso_local"] = df["acesso_local"].astype(str).str.strip()
                    return df
    except Exception as e:
        st.error(f"Erro ao conectar na tabela usuario_frota: {e}")
    return pd.DataFrame(columns=["usuario", "senha", "nome", "acesso_local"])


@st.cache_data(ttl=20)
def carregar_veiculos():
    """Busca veículos e locais de pernoite na tabela frota do Supabase."""
    try:
        with get_db_connection(autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT COALESCE(placa, '') AS placa,
                           COALESCE(descricao, 'Não informado') AS veiculo,
                           COALESCE(local_pernoite, 'Geral') AS local_pernoite
                    FROM frota
                    WHERE placa IS NOT NULL AND TRIM(placa) <> ''
                    ORDER BY placa ASC
                """)
                rows = cur.fetchall() or []
                if rows:
                    df_veiculos = pd.DataFrame([dict(r) for r in rows])
                    df_veiculos["placa"] = df_veiculos["placa"].astype(str).str.strip().str.upper()
                    df_veiculos["veiculo"] = df_veiculos["veiculo"].astype(str).str.strip()
                    df_veiculos["local_pernoite"] = df_veiculos["local_pernoite"].astype(str).str.strip()
                    df_veiculos = df_veiculos[df_veiculos["placa"].str.len() >= 5].drop_duplicates(subset=["placa"])
                    return df_veiculos
    except Exception as e:
        st.error(f"Erro ao carregar veículos da tabela frota: {e}")
    return pd.DataFrame(columns=["placa", "veiculo", "local_pernoite"])


def carregar_lancamentos_existentes():
    """Busca registros da tabela controle_uso do Supabase."""
    try:
        with get_db_connection(autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id,
                           data_inicial,
                           hora_inicial,
                           COALESCE(km_inicial, 0) AS km_inicial,
                           data_final,
                           hora_final,
                           km_final,
                           COALESCE(condutor, '') AS condutor,
                           COALESCE(destino, '') AS destino,
                           COALESCE(placa, '') AS placa,
                           COALESCE(veiculo, '') AS veiculo,
                           COALESCE(km_percorrido, 0) AS km_percorrido,
                           COALESCE(tempo_de_uso, '') AS tempo_de_uso,
                           COALESCE(registro_de_viagem, '') AS registro_de_viagem
                    FROM controle_uso
                    ORDER BY data_inicial DESC, id DESC
                """)
                rows = cur.fetchall() or []
                if not rows:
                    return pd.DataFrame()

                registros = []
                for r in rows:
                    item = dict(r)
                    if item.get("data_inicial") is not None:
                        try:
                            item["data_inicial_br"] = datetime.strptime(str(item["data_inicial"])[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
                        except Exception:
                            item["data_inicial_br"] = str(item["data_inicial"])
                    else:
                        item["data_inicial_br"] = ""

                    if item.get("data_final") is not None:
                        try:
                            item["data_final_br"] = datetime.strptime(str(item["data_final"])[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
                        except Exception:
                            item["data_final_br"] = str(item["data_final"])
                    else:
                        item["data_final_br"] = ""

                    item["hora_inicial_str"] = str(item["hora_inicial"])[:8] if item.get("hora_inicial") is not None else ""
                    item["hora_final_str"] = str(item["hora_final"])[:8] if item.get("hora_final") is not None else ""
                    registros.append(item)

                return pd.DataFrame(registros)
    except Exception as e:
        st.error(f"Erro ao carregar registros da tabela controle_uso: {e}")
        return pd.DataFrame()


def mapear_viagens_abertas(df_lanc):
    """Identifica todas as viagens em aberto no banco e indexa por condutor e por placa."""
    lista_abertas = []
    veiculos_em_uso = {}

    if df_lanc.empty:
        return lista_abertas, veiculos_em_uso

    for _, row in df_lanc.iterrows():
        data_fim = row.get("data_final")
        km_fim = row.get("km_final")
        cond_row = str(row.get("condutor") or "").strip()
        placa_row = str(row.get("placa") or "").strip()
        rv_row = str(row.get("registro_de_viagem") or "").strip()

        try:
            km_fim_num = float(km_fim) if (km_fim is not None and not eh_vazio_ou_nan(km_fim)) else 0.0
        except Exception:
            km_fim_num = 0.0

        viagem_aberta = eh_vazio_ou_nan(data_fim) or km_fim_num <= 0

        if viagem_aberta:
            info_aberta = {
                "id": row.get("id"),
                "rv": rv_row or f"ID-{row.get('id')}",
                "condutor": cond_row,
                "condutor_norm": normalizar_texto(cond_row),
                "placa": placa_row,
                "veiculo": str(row.get("veiculo") or "").strip(),
                "data_inicial": str(row.get("data_inicial_br") or "").strip(),
                "horario_inicial": str(row.get("hora_inicial_str") or "").strip(),
                "km_inicial": str(extrair_inteiro_km(row.get("km_inicial"))),
                "destino": str(row.get("destino") or "").strip()
            }
            lista_abertas.append(info_aberta)

            placa_k = limpar_placa(placa_row)
            if placa_k:
                veiculos_em_uso[placa_k] = info_aberta

    return lista_abertas, veiculos_em_uso


def encontrar_viagem_aberta_do_condutor(lista_abertas, nome_condutor, usuario_login):
    """Localiza qualquer viagem em aberto vinculada ao nome completo ou usuário logado."""
    nome_norm = normalizar_texto(nome_condutor)
    user_norm = normalizar_texto(usuario_login)

    for v in lista_abertas:
        c_norm = v.get("condutor_norm", "")
        if not c_norm:
            continue
        if c_norm == nome_norm or (user_norm and c_norm == user_norm):
            return v
        if nome_norm and (nome_norm in c_norm or c_norm in nome_norm):
            return v

    return None


def verificar_lancamento_duplicado(df_lancamentos, rv_codigo, placa, condutor, data_ini_br, km_ini):
    if df_lancamentos.empty:
        return False, ""

    placa_limpa_alvo = limpar_placa(placa)
    condutor_norm_alvo = normalizar_texto(condutor)
    data_ini_alvo = str(data_ini_br).strip()
    km_ini_alvo = str(extrair_inteiro_km(km_ini))
    rv_alvo = str(rv_codigo).replace("-", "").strip().upper()

    for _, row in df_lancamentos.iterrows():
        rv_row = str(row.get("registro_de_viagem") or "").replace("-", "").strip().upper()
        placa_row = limpar_placa(row.get("placa"))
        cond_row = normalizar_texto(row.get("condutor"))
        data_row = str(row.get("data_inicial_br") or "").strip()
        km_row = str(extrair_inteiro_km(row.get("km_inicial")))

        if rv_row and rv_row == rv_alvo:
            return True, f"O Registro de Viagem {rv_codigo} já existe."

        if (placa_row == placa_limpa_alvo and
            cond_row == condutor_norm_alvo and
            data_row == data_ini_alvo and
            km_row == km_ini_alvo):
            return True, "Já existe uma viagem registrada com esta data e quilometragem."

    return False, ""


def gerar_proximo_rv(df_lancamentos, placa, ano_atual):
    placa_limpa = limpar_placa(placa)
    prefixo = f"RV-{placa_limpa}-{ano_atual}-"
    maior_seq = 0

    if not df_lancamentos.empty and "registro_de_viagem" in df_lancamentos.columns:
        coluna_rv = df_lancamentos["registro_de_viagem"].dropna().astype(str)
        for val in coluna_rv:
            val = val.strip().upper()
            if val.startswith(prefixo) or val.startswith(f"RV-{placa_limpa}_{ano_atual}-"):
                partes = val.split("-")
                if len(partes) == 4 and partes[3].isdigit():
                    num = int(partes[3])
                    if num > maior_seq:
                        maior_seq = num
                elif len(partes) == 3 and partes[2].isdigit():
                    num = int(partes[2])
                    if num > maior_seq:
                        maior_seq = num

    proximo_seq = maior_seq + 1
    return f"{prefixo}{proximo_seq:04d}"


def gravar_viagem_supabase(payload):
    """Insere (iniciar) ou atualiza (finalizar) a viagem diretamente na tabela controle_uso."""
    acao = str(payload.get("acao") or "").strip().lower()
    conn = None
    try:
        conn = get_db_connection(autocommit=False)
        with conn.cursor() as cur:
            if acao == "iniciar":
                rv = str(payload.get("rv") or "").strip()
                placa = str(payload.get("placa") or "").strip().upper()
                veiculo = str(payload.get("veiculo") or "").strip()
                condutor = str(payload.get("condutor") or "").strip()
                destino = str(payload.get("destino") or "").strip()
                data_ini_sql = payload.get("data_inicial_sql")
                hora_ini_sql = payload.get("horario_inicial")
                km_ini = float(payload.get("km_inicial") or 0)

                # Trava no banco: impede abrir nova viagem se o condutor já tiver qualquer viagem em aberto
                cur.execute("""
                    SELECT id, placa, registro_de_viagem
                    FROM controle_uso
                    WHERE LOWER(TRIM(condutor)) = LOWER(TRIM(%s))
                      AND (data_final IS NULL OR km_final IS NULL OR km_final <= 0)
                    LIMIT 1
                """, (condutor,))
                aberta_cond = cur.fetchone()
                if aberta_cond:
                    conn.rollback()
                    return False, f"Você já possui a viagem {aberta_cond.get('registro_de_viagem') or aberta_cond.get('id')} em aberto no veículo {aberta_cond.get('placa')}."

                # Trava no banco: impede abrir viagem se a placa já estiver em trânsito
                cur.execute("""
                    SELECT id, condutor, registro_de_viagem
                    FROM controle_uso
                    WHERE UPPER(TRIM(placa)) = %s
                      AND (data_final IS NULL OR km_final IS NULL OR km_final <= 0)
                    LIMIT 1
                """, (placa,))
                aberta_placa = cur.fetchone()
                if aberta_placa:
                    conn.rollback()
                    return False, f"O veículo {placa} já está em viagem aberta com {aberta_placa.get('condutor')}."

                cur.execute("""
                    SELECT 1 FROM controle_uso
                    WHERE UPPER(TRIM(registro_de_viagem)) = %s
                    LIMIT 1
                """, (rv.upper(),))
                if cur.fetchone():
                    conn.rollback()
                    return False, f"O Registro de Viagem {rv} já está cadastrado no banco."

                cur.execute("""
                    INSERT INTO controle_uso (
                        data_inicial,
                        hora_inicial,
                        km_inicial,
                        condutor,
                        destino,
                        placa,
                        veiculo,
                        registro_de_viagem
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    data_ini_sql,
                    hora_ini_sql,
                    km_ini,
                    condutor,
                    destino,
                    placa,
                    veiculo,
                    rv
                ))
                conn.commit()
                return True, f"Viagem {rv} registrada com sucesso!"

            elif acao == "finalizar":
                rv = str(payload.get("rv") or "").strip()
                viagem_id = payload.get("id")
                data_fim_sql = payload.get("data_final_sql")
                hora_fim_sql = payload.get("horario_final")
                km_fim = float(payload.get("km_final") or 0)
                km_percorrido = float(payload.get("km_percorrido") or 0)
                tempo_uso = str(payload.get("tempo_uso") or "").strip()
                destino = str(payload.get("destino") or "").strip()

                if viagem_id:
                    cur.execute("""
                        UPDATE controle_uso
                        SET data_final = %s,
                            hora_final = %s,
                            km_final = %s,
                            km_percorrido = %s,
                            tempo_de_uso = %s,
                            destino = %s
                        WHERE id = %s
                    """, (
                        data_fim_sql,
                        hora_fim_sql,
                        km_fim,
                        km_percorrido,
                        tempo_uso,
                        destino,
                        int(viagem_id)
                    ))
                else:
                    cur.execute("""
                        UPDATE controle_uso
                        SET data_final = %s,
                            hora_final = %s,
                            km_final = %s,
                            km_percorrido = %s,
                            tempo_de_uso = %s,
                            destino = %s
                        WHERE UPPER(TRIM(registro_de_viagem)) = %s
                    """, (
                        data_fim_sql,
                        hora_fim_sql,
                        km_fim,
                        km_percorrido,
                        tempo_uso,
                        destino,
                        rv.upper()
                    ))

                conn.commit()
                return True, f"Viagem {rv} finalizada com sucesso!"

            return False, "Ação inválida."
    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return False, f"Erro ao gravar no banco Supabase: {str(e)}"
    finally:
        if conn:
            conn.close()


# -------------------------------------------------------------
# 5. TELA DE LOGIN
# -------------------------------------------------------------
def tela_login(df_usuarios):
    renderizar_cabecalho("Portal de Acesso do Condutor")

    caminho_frota = obter_caminho_imagem_frota()
    if caminho_frota:
        try:
            img_frota = Image.open(caminho_frota)
            col_esq, col_centro, col_dir = st.columns([1, 2.8, 1])
            with col_centro:
                st.image(img_frota, use_container_width=True)
        except Exception:
            pass

    with st.form("form_login"):
        st.markdown('<div class="section-subheading">Identificação do Condutor</div>', unsafe_allow_html=True)
        usuario_digitado = st.text_input("Usuário:", placeholder="Digite seu usuário").strip().lower()
        senha_digitada = st.text_input("Senha:", type="password", placeholder="Digite sua senha").strip()
        btn_login = st.form_submit_button("Entrar no Sistema", use_container_width=True)

        if btn_login:
            if df_usuarios.empty:
                st.error("Não foi possível carregar os condutores da tabela usuario_frota.")
                return

            usuario_valido = df_usuarios[
                (df_usuarios["usuario"] == usuario_digitado) &
                (df_usuarios["senha"].str.lower() == senha_digitada.lower())
            ]

            if not usuario_valido.empty:
                row_user = usuario_valido.iloc[0]
                st.session_state["autenticado"] = True
                st.session_state["usuario_logado"] = usuario_digitado
                st.session_state["nome_condutor"] = row_user["nome"]
                st.session_state["acesso_local"] = row_user.get("acesso_local", "Geral")
                st.query_params["u"] = usuario_digitado
                st.rerun()
            else:
                st.error("Usuário ou senha incorretos.")


# -------------------------------------------------------------
# 6. APLICATIVO PRINCIPAL
# -------------------------------------------------------------
def main():
    df_usuarios = carregar_usuarios()

    if not st.session_state.get("autenticado", False):
        usuario_url = st.query_params.get("u", None)
        if usuario_url and not df_usuarios.empty:
            usuario_url = str(usuario_url).strip().lower()
            usuario_valido = df_usuarios[df_usuarios["usuario"] == usuario_url]
            if not usuario_valido.empty:
                row_user = usuario_valido.iloc[0]
                st.session_state["autenticado"] = True
                st.session_state["usuario_logado"] = usuario_url
                st.session_state["nome_condutor"] = row_user["nome"]
                st.session_state["acesso_local"] = row_user.get("acesso_local", "Geral")

    if not st.session_state.get("autenticado", False):
        tela_login(df_usuarios)
        return

    usuario_atual = st.session_state.get("usuario_logado")
    nome_condutor = st.session_state.get("nome_condutor", "Condutor")
    acesso_local = st.session_state.get("acesso_local", "Geral")

    df_lanc = carregar_lancamentos_existentes()
    lista_abertas, veiculos_em_uso = mapear_viagens_abertas(df_lanc)
    viagem_pendente_condutor = encontrar_viagem_aberta_do_condutor(lista_abertas, nome_condutor, usuario_atual)

    # ---------------------------------------------------------------------------------
    # MENU DO CONDUTOR
    # ---------------------------------------------------------------------------------
    with st.expander("Menu do Condutor", expanded=False):
        col_m1, col_m2 = st.columns([1.5, 1])
        with col_m1:
            st.write(f"👤 **Condutor:** {nome_condutor}")
            st.caption(f"📍 **Base:** {acesso_local}")
            if viagem_pendente_condutor:
                st.warning(f"⚠️ Viagem em aberto no veículo: **{viagem_pendente_condutor['placa']}** ({viagem_pendente_condutor['rv']})")
        with col_m2:
            if st.button("🔄 Atualizar Dados", use_container_width=True, key="btn_menu_refresh"):
                st.cache_data.clear()
                st.session_state["ultima_transacao"] = None
                st.rerun()
            if st.button("🚪 Sair do Sistema", use_container_width=True, key="btn_menu_logout"):
                st.session_state.clear()
                st.query_params.clear()
                st.rerun()

    renderizar_cabecalho("Registro e Controle de Saída de Veículos")
    agora = obter_agora_brasil()
    ano_atual = agora.strftime("%Y")

    # =========================================================================
    # CENÁRIO 1: VIAGEM ABERTA (BLOQUEIA NOVA ABERTURA E EXIBE FINALIZAÇÃO)
    # =========================================================================
    if viagem_pendente_condutor is not None:
        dados_ativos = viagem_pendente_condutor
        km_inicial_val = extrair_inteiro_km(dados_ativos.get("km_inicial"))

        st.warning("⚠️ **Você possui uma viagem em andamento!** Não é permitido abrir uma nova viagem até finalizar o retorno abaixo.")
        st.markdown(f"""
            <div class="card-active-trip">
                <b>🎫 Registro de Viagem:</b> {dados_ativos.get('rv')}<br>
                <b>👤 Condutor:</b> {dados_ativos.get('condutor')}<br>
                <b>🚙 Veículo:</b> {dados_ativos.get('veiculo')} (Placa: {dados_ativos.get('placa')})<br>
                <b>📍 Destino:</b> {dados_ativos.get('destino')}<br>
                <b>⏱️ Saída:</b> {dados_ativos.get('data_inicial')} às {dados_ativos.get('horario_inicial')}<br>
                <b>🔢 Km Inicial:</b> {km_inicial_val} km
            </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="section-subheading">Start Final (Retorno do Veículo)</div>', unsafe_allow_html=True)
        with st.form("form_start_final"):
            col_df, col_hf = st.columns(2)
            with col_df:
                data_fim = st.date_input("Data Final:", value=agora.date(), format="DD/MM/YYYY")
            with col_hf:
                hora_fim = st.time_input("Horário Final:", value=agora.time().replace(microsecond=0))

            km_fim = st.number_input(
                "Km Final:",
                value=None,
                placeholder="Digite o KM Final",
                min_value=0.0,
                step=1.0,
                format="%.0f",
                key="km_fim_input"
            )

            destino_atualizado = st.text_input(
                "Destino / Rota realizada:",
                value=dados_ativos.get("destino", "")
            )

            btn_start_final = st.form_submit_button("🏁 Concluir Viagem (Start Final)", use_container_width=True)

        if btn_start_final:
            if km_fim is None or km_fim == 0:
                st.error("⚠️ Por favor, digite o Km Final.")
                return

            km_final_int = extrair_inteiro_km(km_fim)
            if km_final_int < km_inicial_val:
                st.error(f"⚠️ O Km Final ({km_final_int}) não pode ser menor que o Km Inicial ({km_inicial_val}).")
                return

            km_percorrido = int(km_final_int - km_inicial_val)
            tempo_uso_calculado = calcular_duracao(
                dados_ativos.get("data_inicial", ""),
                dados_ativos.get("horario_inicial", ""),
                data_fim,
                hora_fim
            )

            chave_transacao_final = f"finalizar_{dados_ativos.get('rv')}_{km_final_int}"
            if st.session_state.get("ultima_transacao") == chave_transacao_final:
                st.warning("⚠️ Esta finalização já está sendo processada. Aguarde...")
                return
            st.session_state["ultima_transacao"] = chave_transacao_final

            payload_finalizar = {
                "acao": "finalizar",
                "id": dados_ativos.get("id"),
                "rv": str(dados_ativos.get("rv")).strip(),
                "placa": str(dados_ativos.get("placa")).strip(),
                "condutor": str(dados_ativos.get("condutor")).strip(),
                "data_final_sql": data_fim.strftime("%Y-%m-%d"),
                "horario_final": hora_fim.strftime("%H:%M:%S"),
                "km_inicial": int(km_inicial_val),
                "km_final": int(km_final_int),
                "km_percorrido": int(km_percorrido),
                "tempo_uso": tempo_uso_calculado,
                "destino": destino_atualizado.strip() if destino_atualizado.strip() else dados_ativos.get("destino")
            }

            with st.spinner("Finalizando viagem no banco de dados..."):
                sucesso, msg = gravar_viagem_supabase(payload_finalizar)

            if sucesso:
                st.success(f"✅ Viagem {dados_ativos.get('rv')} finalizada com sucesso! Total percorrido: {km_percorrido} km.")
                st.cache_data.clear()
                st.session_state["ultima_transacao"] = None
                time.sleep(2)
                st.rerun()
            else:
                st.session_state["ultima_transacao"] = None
                st.error(f"❌ {msg}")

    # =========================================================================
    # CENÁRIO 2: INÍCIO DE NOVA VIAGEM (SOMENTE SE NÃO HOUVER VIAGEM EM ABERTO)
    # =========================================================================
    else:
        df_veiculos_todos = carregar_veiculos()
        if df_veiculos_todos.empty:
            st.error("Nenhum veículo disponível na tabela frota.")
            return

        acesso_norm = normalizar_texto(acesso_local)

        if acesso_norm in ["geral", "todas", "todos", "adm", "admin", ""]:
            df_veiculos = df_veiculos_todos.copy()
            st.caption("🌐 **Acesso Geral:** Todos os veículos da frota estão disponíveis para escolha.")
        else:
            df_veiculos = df_veiculos_todos[
                df_veiculos_todos["local_pernoite"].apply(lambda loc: acesso_norm in normalizar_texto(loc))
            ].copy()
            st.caption(f"📍 **Acesso Restrito:** Exibindo veículos com pernoite em **{acesso_local}**.")

        if df_veiculos.empty:
            st.warning(f"⚠️ Nenhum veículo cadastrado com pernoite para sua localidade ({acesso_local}). Contate o gestor de frota.")
            return

        st.markdown('<div class="section-subheading">1. Seleção do Veículo</div>', unsafe_allow_html=True)

        df_veiculos["rotulo_completo"] = df_veiculos.apply(
            lambda r: f"{r['placa']} - {r['veiculo']} ({r['local_pernoite']})" if r.get('local_pernoite') else f"{r['placa']} - {r['veiculo']}",
            axis=1
        )
        opcoes = ["-- Selecione um veículo --"] + df_veiculos["rotulo_completo"].tolist()
        veiculo_escolhido = st.selectbox("Veículo da Frota:", options=opcoes, key="select_veiculo")

        if veiculo_escolhido != "-- Selecione um veículo --":
            dados_veiculo = df_veiculos[df_veiculos["rotulo_completo"] == veiculo_escolhido].iloc[0]
            placa = dados_veiculo["placa"]
            modelo = dados_veiculo["veiculo"]
            cidade_veiculo = dados_veiculo.get("local_pernoite", "Não informado")
            placa_limpa = limpar_placa(placa)

            if placa_limpa in veiculos_em_uso:
                ocupante = veiculos_em_uso[placa_limpa]
                st.error(f"🚫 **Veículo Indisponível!** O veículo de placa **{placa}** já está em viagem aberta iniciada por **{ocupante['condutor']}** em {ocupante['data_inicial']} às {ocupante['horario_inicial']}.")
                st.info(f"Código da viagem aberta em andamento: **{ocupante['rv']}**. Escolha outro veículo ou aguarde a finalização.")
                return

            codigo_rv_previsto = gerar_proximo_rv(df_lanc, placa, ano_atual)

            st.markdown(f"""
                <div class="card-vehicle-info">
                    <b>🎫 Registro de Viagem:</b> {codigo_rv_previsto}<br>
                    <b>👤 Condutor:</b> {nome_condutor}<br>
                    <b>🚙 Veículo:</b> {modelo}<br>
                    <b>🔢 Placa:</b> {placa}<br>
                    <b>📍 Base/Pernoite:</b> {cidade_veiculo}
                </div>
            """, unsafe_allow_html=True)

            st.markdown('<div class="section-subheading">2. Start Inicial (Saída do Veículo)</div>', unsafe_allow_html=True)
            with st.form("form_start_inicial"):
                col_d, col_h = st.columns(2)
                with col_d:
                    data_ini = st.date_input("Data Inicial:", value=agora.date(), format="DD/MM/YYYY")
                with col_h:
                    hora_ini = st.time_input("Horário Inicial:", value=agora.time().replace(microsecond=0))

                km_ini = st.number_input(
                    "Km Inicial:",
                    value=None,
                    placeholder="Digite o Km Inicial...",
                    min_value=0.0,
                    step=1.0,
                    format="%.0f",
                    key="km_ini_input"
                )
                destino_ini = st.text_input("Destino / Rota planejada:", placeholder="Ex: Rota Araraquara, São Carlos...")

                btn_start_inicial = st.form_submit_button("🚀 Iniciar Viagem (Start Inicial)", use_container_width=True)

            if btn_start_inicial:
                # Revalida em tempo real antes de gravar se surgiu viagem aberta
                df_lanc_tempo_real = carregar_lancamentos_existentes()
                abertas_agora, veiculos_agora = mapear_viagens_abertas(df_lanc_tempo_real)
                pendente_agora = encontrar_viagem_aberta_do_condutor(abertas_agora, nome_condutor, usuario_atual)

                if pendente_agora is not None:
                    st.error(f"🚫 **Abertura Bloqueada:** Você já possui a viagem **{pendente_agora['rv']}** em aberto no veículo **{pendente_agora['placa']}**.")
                    time.sleep(1.5)
                    st.rerun()
                    return

                if placa_limpa in veiculos_agora:
                    st.error(f"🚫 **Veículo Indisponível:** A placa **{placa}** acabou de ser iniciada em outra viagem.")
                    time.sleep(1.5)
                    st.rerun()
                    return

                if km_ini is None:
                    st.error("⚠️ Por favor, digite o Km Inicial do veículo.")
                    return

                km_ini_val = extrair_inteiro_km(km_ini)
                if km_ini_val <= 0:
                    st.error("⚠️ O Km Inicial deve ser maior que zero.")
                    return
                if not destino_ini.strip():
                    st.error("⚠️ Por favor, informe o Destino da viagem.")
                    return

                duplicado, motivo_duplicado = verificar_lancamento_duplicado(
                    df_lanc_tempo_real,
                    rv_codigo=codigo_rv_previsto,
                    placa=placa,
                    condutor=nome_condutor,
                    data_ini_br=data_ini.strftime("%d/%m/%Y"),
                    km_ini=km_ini_val
                )

                if duplicado:
                    st.error(f"🚫 **Lançamento Duplicado Impedido:** {motivo_duplicado}")
                    return

                chave_transacao_ini = f"iniciar_{codigo_rv_previsto}_{placa}_{km_ini_val}"
                if st.session_state.get("ultima_transacao") == chave_transacao_ini:
                    st.warning("⚠️ Esta viagem já está sendo enviada. Aguarde a confirmação...")
                    return
                st.session_state["ultima_transacao"] = chave_transacao_ini

                payload_iniciar = {
                    "acao": "iniciar",
                    "rv": codigo_rv_previsto,
                    "condutor": nome_condutor,
                    "usuario": usuario_atual,
                    "placa": placa,
                    "veiculo": modelo,
                    "data_inicial_sql": data_ini.strftime("%Y-%m-%d"),
                    "horario_inicial": hora_ini.strftime("%H:%M:%S"),
                    "km_inicial": km_ini_val,
                    "destino": destino_ini.strip()
                }

                with st.spinner("Registrando saída no banco de dados..."):
                    sucesso, msg = gravar_viagem_supabase(payload_iniciar)

                if sucesso:
                    st.success(f"✅ Viagem {codigo_rv_previsto} iniciada com sucesso!")
                    st.cache_data.clear()
                    st.session_state["ultima_transacao"] = None
                    time.sleep(1.5)
                    st.rerun()
                else:
                    st.session_state["ultima_transacao"] = None
                    st.error(f"❌ {msg}")


if __name__ == "__main__":
    main()