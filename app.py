import os
import re
import json
import base64
import tempfile
import traceback
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
import psycopg
from psycopg.rows import dict_row

try:
    from zoneinfo import ZoneInfo
    FUSO_BRASIL = ZoneInfo("America/Sao_Paulo")
except Exception:
    FUSO_BRASIL = timezone(timedelta(hours=-3))


def agora_brasil() -> datetime:
    return datetime.now(FUSO_BRASIL)


# =========================================================================
# CONFIGURAÇÃO DA PÁGINA E CSS
# =========================================================================
st.set_page_config(
    page_title="Gestão de Frota",
    page_icon="🚗",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
        div[data-testid="stMarkdownContainer"]:empty,
        div[data-testid="stMarkdownContainer"]:has(> style:only-child) {
            display: none !important;
            height: 0px !important;
            margin: 0px !important;
            padding: 0px !important;
        }

        div[data-testid="element-container"]:has(> div[data-testid="stMarkdownContainer"]:empty),
        div[data-testid="element-container"]:has(> div[data-testid="stMarkdownContainer"] > style:only-child) {
            display: none !important;
            height: 0px !important;
            margin: 0px !important;
            padding: 0px !important;
        }

        section[data-testid="stSidebar"],
        [data-testid="stSidebar"],
        header[data-testid="stHeader"],
        [data-testid="stHeader"],
        div[data-testid="stSidebarCollapsedControl"],
        [data-testid="stSidebarCollapsedControl"],
        button[data-testid="baseButton-headerNoPadding"] {
            display: none !important;
            visibility: hidden !important;
            height: 0px !important;
            width: 0px !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        #MainMenu, footer, .stDeployButton, [data-testid="stToolbarActions"],
        [data-testid="manage-app-button"], div[data-testid="stDecoration"] {
            display: none !important;
            visibility: hidden !important;
        }

        :root, html, body, .stApp, [data-testid="stAppViewContainer"] {
            background-color: #110426 !important;
            background-image: 
                radial-gradient(at 93.6% 5.6%, hsla(267.8, 100%, 14%, 1) 0%, hsla(267.8, 100%, 14%, 0) 100%), 
                radial-gradient(at 49.6% 50.1%, hsla(264.1, 100%, 20%, 1) 0%, hsla(264.1, 100%, 20%, 0) 100%), 
                radial-gradient(at 37.0% 89.3%, hsla(240.8, 100%, 29%, 1) 0%, hsla(240.8, 100%, 29%, 0) 100%) !important;
            background-attachment: fixed !important;
            background-size: cover !important;
        }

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
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 0px !important;
        }

        div[data-baseweb="input"],
        div[data-baseweb="base-input"],
        div[data-baseweb="select"],
        div[data-baseweb="select"] > div,
        div[data-testid="stTextInput"] > div,
        div[data-testid="stDateInput"] > div,
        div[data-testid="stTimeInput"] > div,
        div[data-testid="stNumberInput"] > div,
        div[data-testid="stNumberInputContainer"] {
            background-color: #F8FAFC !important;
            border: 1px solid #CBD5E1 !important;
            color: #0F172A !important;
            border-radius: 8px !important;
        }

        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="select"]:focus-within,
        div[data-testid="stNumberInputContainer"]:focus-within {
            border-color: #2563EB !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15) !important;
        }

        input[type="text"], 
        input[type="number"], 
        input[type="password"],
        input {
            background-color: transparent !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            border: none !important;
            font-size: 0.94rem !important;
            font-weight: 500 !important;
        }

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

        div[data-testid="stFormSubmitButton"] > button:hover,
        div.stButton > button[kind="primary"]:hover {
            filter: brightness(1.18) !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(168, 85, 247, 0.5) !important;
            border-color: rgba(168, 85, 247, 0.75) !important;
        }

        /* Quando logado, o componente ocupa a largura completa sem limitar o card estreito */
        .app-logado-mode .block-container,
        .app-logado-mode div[data-testid="stAppViewContainer"] > .main > .block-container,
        .app-logado-mode div[data-testid="stAppViewBlockContainer"] {
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
            margin: 0 !important;
            max-width: 100% !important;
        }
        .app-logado-mode iframe:not([height="0"]) {
            border: none !important;
            width: 100% !important;
            min-height: 100vh !important;
            display: block !important;
        }
        .app-logado-mode iframe[height="0"] {
            display: none !important;
            height: 0 !important;
            min-height: 0 !important;
        }
    </style>
""", unsafe_allow_html=True)

BASE_DIR = Path(__file__).resolve().parent

DATABASE_URL = "postgresql://postgres.asptoykwjnpxwvnixslw:napoleao140205@aws-1-us-east-1.pooler.supabase.com:6543/postgres"

# 1. Localiza o frontend/mobile_frota.html como caminho padrão
ARQUIVO_HTML_ORIGEM = None
for caminho_teste in [
    BASE_DIR / "frontend" / "mobile_frota.html",
    Path.cwd() / "frontend" / "mobile_frota.html",
]:
    if caminho_teste.is_file():
        ARQUIVO_HTML_ORIGEM = caminho_teste
        break

if ARQUIVO_HTML_ORIGEM is None:
    st.error("Erro crítico: frontend/mobile_frota.html não encontrado no repositório.")
    st.stop()


def obter_logo_base64() -> str:
    caminhos_possiveis = [
        BASE_DIR / "static" / "img" / "Logotipo.png",
        Path.cwd() / "static" / "img" / "Logotipo.png",
        BASE_DIR / "static" / "img" / "logotipo.png",
        BASE_DIR / "Logotipo.png",
        Path.cwd() / "Logotipo.png",
    ]
    for caminho in caminhos_possiveis:
        if caminho.is_file():
            with open(caminho, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
                return f"data:image/png;base64,{b64}"
    return ""


LOGO_DATA_URI = obter_logo_base64()

BUILD_COMPONENT_DIR = Path(tempfile.gettempdir()) / "app_mobile_frota_component"
BUILD_COMPONENT_DIR.mkdir(parents=True, exist_ok=True)
DESTINO_HTML = BUILD_COMPONENT_DIR / "index.html"

html_conteudo = ARQUIVO_HTML_ORIGEM.read_text(encoding="utf-8")
if LOGO_DATA_URI:
    html_conteudo = html_conteudo.replace('id="loginLogoImg"', f'id="loginLogoImg" src="{LOGO_DATA_URI}"')
    html_conteudo = html_conteudo.replace('id="headerLogoImg"', f'id="headerLogoImg" src="{LOGO_DATA_URI}"')

DESTINO_HTML.write_text(html_conteudo, encoding="utf-8")

mobile_frota_component = components.declare_component("app_mobile_frota", path=str(BUILD_COMPONENT_DIR))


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


def limpar_placa(placa: Any) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", str(placa or "")).upper()


def validar_credenciais_usuario_frota(usuario_digitado: str, senha_digitada: str) -> Optional[Dict[str, Any]]:
    """Valida exatamente o que foi digitado nos campos contra a tabela usuario_frota."""
    u_input = str(usuario_digitado or "").strip().lower()
    s_input = str(senha_digitada or "").strip()

    if not u_input or not s_input:
        return None

    with get_db_connection(autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM usuario_frota")
            rows = cur.fetchall() or []

    for row in rows:
        mapa = {str(k).strip().lower(): v for k, v in dict(row).items()}
        u_db = str(mapa.get("usuario") or mapa.get("login") or "").strip().lower()
        s_db = str(mapa.get("senha") or mapa.get("password") or "").strip()
        if u_db == u_input and s_db == s_input:
            return {
                "id": mapa.get("id"),
                "nome": str(mapa.get("nome") or u_db).strip(),
                "usuario": u_db,
                "acesso": str(mapa.get("acesso") or mapa.get("nivel_acesso") or "Geral").strip()
            }
    return None


def serializar_viagem(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    for k in ("data_inicial", "data_final"):
        if item.get(k) is not None:
            item[k] = str(item[k])[:10]
    for k in ("hora_inicial", "hora_final"):
        if item.get(k) is not None:
            item[k] = str(item[k])[:5]
    for k in ("km_inicial", "km_final", "km_percorrido"):
        if item.get(k) is not None:
            item[k] = float(item[k])
    return item


def calcular_tempo_de_uso(data_ini: str, hora_ini: str, data_fim: str, hora_fim: str) -> str:
    try:
        dt_ini = datetime.strptime(f"{data_ini.strip()} {hora_ini.strip()[:5]}", "%Y-%m-%d %H:%M")
        dt_fim = datetime.strptime(f"{data_fim.strip()} {hora_fim.strip()[:5]}", "%Y-%m-%d %H:%M")
        if dt_fim < dt_ini:
            return "00h 00min"
        total_min = int((dt_fim - dt_ini).total_seconds() // 60)
        horas = total_min // 60
        mins = total_min % 60
        return f"{horas:02d}h {mins:02d}min"
    except Exception:
        return ""


def gerar_proximo_rv_postgres(cur, placa: str, ano_str: str) -> str:
    placa_limpa = limpar_placa(placa)
    chave_lock = abs(hash(f"{placa_limpa}_{ano_str}")) % 2147483647
    cur.execute("SELECT pg_advisory_xact_lock(%s)", (chave_lock,))

    prefixo = f"RV-{placa_limpa}-{ano_str}-"
    cur.execute("""
        SELECT registro_de_viagem
        FROM controle_uso
        WHERE UPPER(TRIM(registro_de_viagem)) LIKE %s
           OR UPPER(TRIM(placa)) = %s
    """, (f"{prefixo}%", placa_limpa))

    maior_seq = 0
    for r in (cur.fetchall() or []):
        rv_val = str(r.get("registro_de_viagem") or "").strip().upper()
        if rv_val.startswith(prefixo):
            partes = rv_val.split("-")
            if len(partes) == 4 and partes[3].isdigit():
                maior_seq = max(maior_seq, int(partes[3]))

    return f"{prefixo}{str(maior_seq + 1).zfill(4)}"


def carregar_estado_frota() -> Dict[str, Any]:
    frota = []
    viagens_abertas = []
    ultimas_viagens = []

    with get_db_connection(autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id,
                       COALESCE(placa::text, '') AS placa,
                       COALESCE(descricao::text, '') AS descricao,
                       COALESCE(local_pernoite::text, 'Geral') AS local_pernoite,
                       COALESCE(tipo::text, '') AS tipo
                FROM frota
                WHERE placa IS NOT NULL AND TRIM(placa::text) <> ''
                ORDER BY placa ASC
            """)
            frota = [dict(f) for f in (cur.fetchall() or [])]

            cur.execute("""
                SELECT id,
                       data_inicial,
                       hora_inicial,
                       COALESCE(km_inicial, 0) AS km_inicial,
                       data_final,
                       hora_final,
                       km_final,
                       COALESCE(condutor::text, '') AS condutor,
                       COALESCE(destino::text, '') AS destino,
                       COALESCE(placa::text, '') AS placa,
                       COALESCE(veiculo::text, '') AS veiculo,
                       COALESCE(km_percorrido, 0) AS km_percorrido,
                       COALESCE(tempo_de_uso::text, '') AS tempo_de_uso,
                       COALESCE(registro_de_viagem::text, '') AS registro_de_viagem
                FROM controle_uso
                WHERE data_final IS NULL OR km_final IS NULL OR km_final <= 0
                ORDER BY data_inicial DESC, id DESC
            """)
            viagens_abertas = [serializar_viagem(r) for r in (cur.fetchall() or [])]

            cur.execute("""
                SELECT id,
                       data_inicial,
                       hora_inicial,
                       COALESCE(km_inicial, 0) AS km_inicial,
                       data_final,
                       hora_final,
                       km_final,
                       COALESCE(condutor::text, '') AS condutor,
                       COALESCE(destino::text, '') AS destino,
                       COALESCE(placa::text, '') AS placa,
                       COALESCE(veiculo::text, '') AS veiculo,
                       COALESCE(km_percorrido, 0) AS km_percorrido,
                       COALESCE(tempo_de_uso::text, '') AS tempo_de_uso,
                       COALESCE(registro_de_viagem::text, '') AS registro_de_viagem
                FROM controle_uso
                ORDER BY id DESC
                LIMIT 100
            """)
            ultimas_viagens = [serializar_viagem(r) for r in (cur.fetchall() or [])]

    agora = agora_brasil()
    return {
        "frota": frota,
        "viagens_abertas": viagens_abertas,
        "ultimas_viagens": ultimas_viagens,
        "server_date": agora.strftime("%Y-%m-%d"),
        "server_time": agora.strftime("%H:%M"),
        "server_year": agora.strftime("%Y")
    }


def processar_acao_mobile(payload: Dict[str, Any]) -> Dict[str, Any]:
    payload = payload or {}
    acao = str(payload.get("acao") or "").strip().lower()

    if acao == "sync":
        try:
            estado = carregar_estado_frota()
            return {"status": "success", **estado}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    conn = None
    try:
        conn = get_db_connection(autocommit=False)
        with conn.cursor() as cur:

            if acao == "iniciar_viagem":
                condutor = str(payload.get("condutor") or "").strip()
                placa = limpar_placa(payload.get("placa"))
                veiculo = str(payload.get("veiculo") or "").strip()
                data_inicial = str(payload.get("data_inicial") or "").strip()
                hora_inicial = str(payload.get("hora_inicial") or "").strip()
                km_inicial = float(payload.get("km_inicial") or 0)
                destino = str(payload.get("destino") or "").strip()

                if not condutor or not placa or not data_inicial or not hora_inicial or km_inicial <= 0 or not destino:
                    raise ValueError("Preencha todos os campos obrigatórios (Placa, Data, Hora, Km Inicial > 0 e Destino).")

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
                    return {
                        "status": "error",
                        "message": f"Você já possui uma viagem em aberto ({aberta_cond.get('registro_de_viagem')}) no veículo {aberta_cond.get('placa')}."
                    }

                cur.execute("""
                    SELECT id, condutor, registro_de_viagem
                    FROM controle_uso
                    WHERE REGEXP_REPLACE(UPPER(TRIM(placa)), '[^A-Z0-9]', '', 'g') = %s
                      AND (data_final IS NULL OR km_final IS NULL OR km_final <= 0)
                    LIMIT 1
                """, (placa,))
                aberta_veic = cur.fetchone()
                if aberta_veic:
                    conn.rollback()
                    return {
                        "status": "error",
                        "message": f"O veículo {placa} já está em uso na viagem {aberta_veic.get('registro_de_viagem')} por {aberta_veic.get('condutor')}."
                    }

                ano_rv = data_inicial[:4] if len(data_inicial) >= 4 else agora_brasil().strftime("%Y")
                rv_gerado = gerar_proximo_rv_postgres(cur, placa, ano_rv)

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
                    RETURNING id
                """, (
                    data_inicial,
                    hora_inicial,
                    km_inicial,
                    condutor,
                    destino,
                    placa,
                    veiculo,
                    rv_gerado
                ))
                novo_id = cur.fetchone()["id"]
                conn.commit()

                estado = carregar_estado_frota()
                return {
                    "status": "success",
                    "id": novo_id,
                    "rv": rv_gerado,
                    "message": f"Viagem {rv_gerado} iniciada com sucesso!",
                    **estado
                }

            elif acao == "finalizar_viagem":
                viagem_id = payload.get("id")
                rv = str(payload.get("registro_de_viagem") or "").strip()
                data_final = str(payload.get("data_final") or "").strip()
                hora_final = str(payload.get("hora_final") or "").strip()
                km_final = float(payload.get("km_final") or 0)
                destino = str(payload.get("destino") or "").strip()

                if not viagem_id or not data_final or not hora_final or km_final <= 0:
                    raise ValueError("Data final, hora final e Km final são obrigatórios.")

                cur.execute("""
                    SELECT id, data_inicial, hora_inicial, km_inicial, destino, registro_de_viagem
                    FROM controle_uso
                    WHERE id = %s
                """, (int(viagem_id),))
                viagem_atual = cur.fetchone()
                if not viagem_atual:
                    raise ValueError("Viagem não encontrada no banco de dados.")

                km_ini = float(viagem_atual.get("km_inicial") or 0)
                if km_final < km_ini:
                    raise ValueError(f"O Km Final ({km_final:.0f}) não pode ser menor que o Km Inicial ({km_ini:.0f}).")

                km_percorrido = round(km_final - km_ini, 2)
                dt_ini_str = str(viagem_atual.get("data_inicial"))[:10]
                hr_ini_str = str(viagem_atual.get("hora_inicial"))[:5]
                tempo_de_uso = calcular_tempo_de_uso(dt_ini_str, hr_ini_str, data_final, hora_final)
                destino_final = destino if destino else str(viagem_atual.get("destino") or "")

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
                    data_final,
                    hora_final,
                    km_final,
                    km_percorrido,
                    tempo_de_uso,
                    destino_final,
                    int(viagem_id)
                ))
                conn.commit()

                estado = carregar_estado_frota()
                return {
                    "status": "success",
                    "message": f"Viagem {rv} concluída! Percorrido: {km_percorrido:.0f} km ({tempo_de_uso}).",
                    **estado
                }

    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return {"status": "error", "message": str(e), "detail": traceback.format_exc()}
    finally:
        if conn:
            conn.close()

    return {"status": "ignored"}


def renderizar_tela_login_nativa():
    st.markdown('<div class="logo-wrapper">', unsafe_allow_html=True)
    if LOGO_DATA_URI:
        col_l1, col_logo, col_l2 = st.columns([1, 1.4, 1])
        with col_logo:
            st.image(LOGO_DATA_URI, use_container_width=True)
    else:
        st.markdown('<div class="corporate-title" style="text-align: center;">🚗 Controle de Frotas</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="corporate-header"><p class="corporate-subtitle">Portal de Acesso do Condutor</p></div>', unsafe_allow_html=True)

    with st.form("form_login_usuario_frota", clear_on_submit=False):
        st.markdown('<div class="section-subheading">Identificação do Condutor</div>', unsafe_allow_html=True)
        usuario_inp = st.text_input("Usuário:", placeholder="Digite seu usuário")
        senha_inp = st.text_input("Senha:", type="password", placeholder="Digite sua senha")
        entrar_btn = st.form_submit_button("Entrar no Sistema", use_container_width=True)

        if entrar_btn:
            try:
                user_validado = validar_credenciais_usuario_frota(usuario_inp, senha_inp)
            except Exception as err:
                st.error(f"Erro ao conectar na tabela usuario_frota: {err}")
                return

            if user_validado:
                st.session_state["usuario_autenticado"] = user_validado
                st.rerun()
            else:
                st.error("Usuário ou senha inválidos na tabela usuario_frota.")


def main():
    if "usuario_autenticado" not in st.session_state:
        st.session_state["usuario_autenticado"] = None

    usuario_atual: Optional[Dict[str, Any]] = st.session_state["usuario_autenticado"]
    if not usuario_atual:
        renderizar_tela_login_nativa()
        return

    st.markdown('<div class="app-logado-mode">', unsafe_allow_html=True)

    if "mobile_frota_state" not in st.session_state:
        try:
            st.session_state["mobile_frota_state"] = {
                "logo_base64_src": obter_logo_base64(),
                "dados_iniciais": carregar_estado_frota(),
                "last_request_id": None,
                "api_response": None
            }
        except Exception:
            st.error("Erro ao conectar no banco de dados Supabase:")
            st.code(traceback.format_exc())
            st.markdown("</div>", unsafe_allow_html=True)
            return

    state = st.session_state["mobile_frota_state"]
    dados_payload = {
        "user": usuario_atual,
        **state["dados_iniciais"]
    }
    dados_json_str = json.dumps(dados_payload, default=str, ensure_ascii=False)
    dados_b64 = base64.b64encode(dados_json_str.encode("utf-8")).decode("ascii")

    evento = mobile_frota_component(
        logo_base64_src=state["logo_base64_src"],
        dados_b64=dados_b64,
        api_response=state["api_response"],
        key="app_mobile_frota_principal"
    )

    if isinstance(evento, dict):
        req_id = evento.get("request_id")
        endpoint = evento.get("endpoint")

        if req_id and req_id != state["last_request_id"]:
            state["last_request_id"] = req_id
            payload = evento.get("payload") or {}

            if str(payload.get("acao") or "").strip().lower() == "logout":
                st.session_state["usuario_autenticado"] = None
                st.session_state.pop("mobile_frota_state", None)
                st.rerun()
                return

            if endpoint == "/api/action":
                res = processar_acao_mobile(payload)
                if res.get("status") == "success":
                    try:
                        state["dados_iniciais"] = carregar_estado_frota()
                    except Exception:
                        pass
                state["api_response"] = {"request_id": req_id, "data": res}
                st.rerun()

            elif endpoint == "/api/sync":
                try:
                    res = {"status": "success", **carregar_estado_frota()}
                except Exception as e:
                    res = {"status": "error", "message": str(e)}
                state["api_response"] = {"request_id": req_id, "data": res}
                components.html(
                    f"""
                    <script>
                      const respPayload = {json.dumps({"type": "mobile_frota_sync_reply", "request_id": req_id, "data": res})};
                      const frames = window.parent.document.querySelectorAll('iframe');
                      frames.forEach(f => {{
                        try {{ f.contentWindow.postMessage(respPayload, '*'); }} catch (e) {{}}
                      }});
                    </script>
                    """,
                    height=0,
                    width=0,
                )

    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()