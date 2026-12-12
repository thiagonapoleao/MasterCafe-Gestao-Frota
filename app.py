import os
import re
import json
import base64
import tempfile
import traceback
import unicodedata
from datetime import datetime, timezone, timedelta
from typing import Dict, Any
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
# CONFIGURAÇÃO DA PÁGINA STREAMLIT (MOBILE-FIRST SEM BORDAS)
# =========================================================================
st.set_page_config(
    page_title="Controle de Uso - Frota",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
        #MainMenu, header, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
            display: none !important;
        }
        .block-container {
            padding: 0 !important;
            max-width: 100% !important;
            margin: 0 !important;
        }
        iframe:not([height="0"]) {
            border: none !important;
            width: 100% !important;
            min-height: 100vh !important;
            display: block !important;
        }
        iframe[height="0"] {
            display: none !important;
            height: 0 !important;
            min-height: 0 !important;
        }
    </style>
""", unsafe_allow_html=True)

BASE_DIR = Path(__file__).resolve().parent

DATABASE_URL = "postgresql://postgres.asptoykwjnpxwvnixslw:napoleao140205@aws-1-us-east-1.pooler.supabase.com:6543/postgres"

# 1. Localiza o mobile_frota.html (ou index.html)
ARQUIVO_HTML_ORIGEM = None
for caminho_teste in [
    BASE_DIR / "frontend" / "mobile_frota.html",
    BASE_DIR / "templates" / "mobile_frota.html",
    BASE_DIR / "mobile_frota.html",
    BASE_DIR / "frontend" / "index.html",
    BASE_DIR / "index.html",
]:
    if caminho_teste.is_file():
        ARQUIVO_HTML_ORIGEM = caminho_teste
        break

if ARQUIVO_HTML_ORIGEM is None:
    st.error("Erro crítico: mobile_frota.html não encontrado no repositório.")
    st.stop()


# 2. Carrega o logotipo em Base64 (mesmo padrão do dashbord_frota)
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

# 3. Prepara pasta isolada do componente bidirecional
BUILD_COMPONENT_DIR = Path(tempfile.gettempdir()) / "app_mobile_frota_component"
BUILD_COMPONENT_DIR.mkdir(parents=True, exist_ok=True)
DESTINO_HTML = BUILD_COMPONENT_DIR / "index.html"

html_conteudo = ARQUIVO_HTML_ORIGEM.read_text(encoding="utf-8")
if LOGO_DATA_URI:
    html_conteudo = html_conteudo.replace('id="loginLogoImg"', f'id="loginLogoImg" src="{LOGO_DATA_URI}"')
    html_conteudo = html_conteudo.replace('id="headerLogoImg"', f'id="headerLogoImg" src="{LOGO_DATA_URI}"')

DESTINO_HTML.write_text(html_conteudo, encoding="utf-8")

mobile_frota_component = components.declare_component("app_mobile_frota", path=str(BUILD_COMPONENT_DIR))


# =========================================================================
# CONEXÃO E UTILITÁRIOS DO BANCO DE DADOS
# =========================================================================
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


def normalizar_texto(texto: Any) -> str:
    if texto is None:
        return ""
    s = unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"\s+", " ", s).strip().lower()


def limpar_placa(placa: Any) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", str(placa or "")).upper()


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


def buscar_usuarios_frota(cur) -> list:
    try:
        cur.execute("""
            SELECT id,
                   COALESCE(nome, usuario, 'Condutor') AS nome,
                   COALESCE(usuario, '') AS usuario,
                   COALESCE(senha::text, '') AS senha,
                   COALESCE(acesso, 'Geral') AS acesso
            FROM usuario_frota
            ORDER BY nome ASC
        """)
        return [dict(u) for u in (cur.fetchall() or [])]
    except Exception:
        cur.execute("""
            SELECT COALESCE(nome, usuario, 'Condutor') AS nome,
                   COALESCE(usuario, '') AS usuario,
                   COALESCE(senha::text, '') AS senha,
                   COALESCE(acesso, 'Geral') AS acesso
            FROM usuario_frota
            ORDER BY nome ASC
        """)
        return [dict(u) for u in (cur.fetchall() or [])]


def carregar_estado_frota() -> Dict[str, Any]:
    """Carrega usuários (usuario_frota), veículos (frota) e viagens (controle_uso)."""
    usuarios = []
    frota = []
    viagens_abertas = []
    ultimas_viagens = []

    with get_db_connection(autocommit=True) as conn:
        with conn.cursor() as cur:
            # 1. Tabela usuario_frota
            usuarios = buscar_usuarios_frota(cur)

            # 2. Tabela frota
            cur.execute("""
                SELECT id,
                       COALESCE(placa, '') AS placa,
                       COALESCE(descricao, '') AS descricao,
                       COALESCE(local_pernoite, 'Geral') AS local_pernoite,
                       COALESCE(tipo, '') AS tipo
                FROM frota
                WHERE placa IS NOT NULL AND TRIM(placa) <> ''
                ORDER BY placa ASC
            """)
            frota = [dict(f) for f in (cur.fetchall() or [])]

            # 3. Viagens em aberto na tabela controle_uso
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
                WHERE data_final IS NULL OR km_final IS NULL OR km_final <= 0
                ORDER BY data_inicial DESC, id DESC
            """)
            viagens_abertas = [serializar_viagem(r) for r in (cur.fetchall() or [])]

            # 4. Últimas 100 viagens (para cálculo do próximo RV)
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
                ORDER BY id DESC
                LIMIT 100
            """)
            ultimas_viagens = [serializar_viagem(r) for r in (cur.fetchall() or [])]

    agora = agora_brasil()
    return {
        "usuarios": usuarios,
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

    conn = None
    try:
        conn = get_db_connection(autocommit=False)
        with conn.cursor() as cur:

            # =================================================================
            # 1. LOGIN NA TABELA usuario_frota
            # =================================================================
            if acao == "login":
                usuario_in = str(payload.get("usuario") or "").strip().lower()
                senha_in = str(payload.get("senha") or "").strip()

                if not usuario_in or not senha_in:
                    return {"status": "error", "message": "Informe o usuário e a senha."}

                cur.execute("""
                    SELECT id,
                           COALESCE(nome, usuario) AS nome,
                           COALESCE(usuario, '') AS usuario,
                           COALESCE(acesso, 'Geral') AS acesso
                    FROM usuario_frota
                    WHERE LOWER(TRIM(usuario)) = %s
                      AND LOWER(TRIM(senha::text)) = LOWER(%s)
                    LIMIT 1
                """, (usuario_in, senha_in))
                user_row = cur.fetchone()
                if not user_row:
                    return {"status": "error", "message": "Usuário ou senha incorretos na tabela usuario_frota."}

                user_dict = dict(user_row)
                estado = carregar_estado_frota()
                return {
                    "status": "success",
                    "user": user_dict,
                    **estado
                }

            # =================================================================
            # 2. SINCRONIZAR ESTADO EM TEMPO REAL
            # =================================================================
            elif acao == "sync":
                estado = carregar_estado_frota()
                return {"status": "success", **estado}

            # =================================================================
            # 3. START INICIAL (ABRIR NOVA VIAGEM EM controle_uso)
            # =================================================================
            elif acao == "iniciar_viagem":
                condutor = str(payload.get("condutor") or "").strip()
                placa = limpar_placa(payload.get("placa"))
                veiculo = str(payload.get("veiculo") or "").strip()
                data_inicial = str(payload.get("data_inicial") or "").strip()
                hora_inicial = str(payload.get("hora_inicial") or "").strip()
                km_inicial = float(payload.get("km_inicial") or 0)
                destino = str(payload.get("destino") or "").strip()

                if not condutor or not placa or not data_inicial or not hora_inicial or km_inicial <= 0 or not destino:
                    raise ValueError("Preencha todos os campos obrigatórios (Placa, Data, Hora, Km Inicial > 0 e Destino).")

                # Regra 1: Impede abrir se o condutor já tiver viagem em aberto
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

                # Regra 2: Impede abrir se o veículo já estiver em viagem aberta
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

            # =================================================================
            # 4. START FINAL (ENCERRAR VIAGEM EM controle_uso)
            # =================================================================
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


# =========================================================================
# EXECUÇÃO PRINCIPAL DO STREAMLIT
# =========================================================================
def main():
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
            return

    state = st.session_state["mobile_frota_state"]
    dados_json_str = json.dumps(state["dados_iniciais"], default=str, ensure_ascii=False)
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


if __name__ == "__main__":
    main()