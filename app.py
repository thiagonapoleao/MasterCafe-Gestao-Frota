import os
import json
import base64
import traceback
from typing import Dict, Any
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import psycopg
from psycopg.rows import dict_row
import tempfile


# =========================================================================
# CONFIGURAÇÃO DA PÁGINA STREAMLIT (TELA CHEIA SEM BORDAS)
# =========================================================================
st.set_page_config(
    page_title="Gestão de Frotas",
    page_icon="🚚",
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

# 1. Localiza o index.html em frontend/, templates/ ou na raiz
ARQUIVO_HTML_ORIGEM = None
for caminho_teste in [
    BASE_DIR / "frontend" / "index.html",
    BASE_DIR / "templates" / "index.html",
    BASE_DIR / "index.html",
]:
    if caminho_teste.is_file():
        ARQUIVO_HTML_ORIGEM = caminho_teste
        break

if ARQUIVO_HTML_ORIGEM is None:
    st.error("Erro crítico: index.html não encontrado no repositório.")
    st.stop()


# 2. Carrega o logotipo em Base64 de static/img/Logotipo.png
def obter_logo_base64() -> str:
    caminhos_possiveis = [
        BASE_DIR / "static" / "img" / "Logotipo.png",
        Path.cwd() / "static" / "img" / "Logotipo.png",
        BASE_DIR / "static" / "img" / "logotipo.png",
        BASE_DIR / "Logotipo.png",
    ]
    for caminho in caminhos_possiveis:
        if caminho.is_file():
            with open(caminho, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
                return f"data:image/png;base64,{b64}"
    return ""


LOGO_DATA_URI = obter_logo_base64()

# 3. Cria pasta isolada com o index.html e injeta o logotipo diretamente nas tags <img>
BUILD_COMPONENT_DIR = Path(tempfile.gettempdir()) / "mastercafe_gestao_frotas_component"
BUILD_COMPONENT_DIR.mkdir(parents=True, exist_ok=True)
DESTINO_HTML = BUILD_COMPONENT_DIR / "index.html"

html_conteudo = ARQUIVO_HTML_ORIGEM.read_text(encoding="utf-8")
if LOGO_DATA_URI:
    html_conteudo = html_conteudo.replace('id="loginLogoImg"', f'id="loginLogoImg" src="{LOGO_DATA_URI}"')
    html_conteudo = html_conteudo.replace('id="headerLogoImg"', f'id="headerLogoImg" src="{LOGO_DATA_URI}"')

DESTINO_HTML.write_text(html_conteudo, encoding="utf-8")

# 4. Declara o componente bidirecional
frotas_component = components.declare_component("painel_gestao_frotas_app", path=str(BUILD_COMPONENT_DIR))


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


def serializar_linha_controle_uso(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    for campo_data in ("data_inicial", "data_final"):
        val = item.get(campo_data)
        if val is not None:
            item[campo_data] = str(val)[:10]
    for campo_hora in ("hora_inicial", "hora_final"):
        val = item.get(campo_hora)
        if val is not None:
            item[campo_hora] = str(val)[:5]
    for campo_num in ("km_inicial", "km_final", "km_percorrido"):
        val = item.get(campo_num)
        if val is not None:
            item[campo_num] = float(val)
    return item


def carregar_dados_iniciais_banco() -> Dict[str, Any]:
    usuarios = []
    viagens = []
    locais_pernoite = []

    with get_db_connection(autocommit=True) as conn:
        with conn.cursor() as cur:
            # 1. Usuários (tabela usuario_frota)
            try:
                cur.execute("SELECT id, nome, usuario, senha, acesso FROM usuario_frota ORDER BY nome ASC")
                usuarios = [dict(u) for u in (cur.fetchall() or [])]
            except Exception:
                try:
                    cur.execute("SELECT nome, usuario, senha, acesso FROM usuario_frota ORDER BY nome ASC")
                    usuarios = [dict(u) for u in (cur.fetchall() or [])]
                except Exception:
                    usuarios = []

            # 2. Locais de Pernoite distintos da tabela frota (para Nível de Acesso)
            try:
                cur.execute("SELECT * FROM frota LIMIT 0")
                cols_frota = [d[0] for d in (cur.description or [])]
                col_pernoite = next(
                    (c for c in cols_frota if c.lower().replace(" ", "_") in ("local_pernoite", "localdepernoite")),
                    None
                )
                if col_pernoite:
                    cur.execute(
                        f'SELECT DISTINCT TRIM("{col_pernoite}"::text) AS local '
                        f'FROM frota '
                        f'WHERE "{col_pernoite}" IS NOT NULL AND TRIM("{col_pernoite}"::text) <> \'\' '
                        f'ORDER BY 1 ASC'
                    )
                    locais_pernoite = [r["local"] for r in (cur.fetchall() or []) if r.get("local")]
            except Exception:
                locais_pernoite = []

            # 3. Controle de Uso (tabela controle_uso)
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
            viagens_raw = cur.fetchall() or []
            viagens = [serializar_linha_controle_uso(r) for r in viagens_raw]

    return {
        "usuarios": usuarios,
        "locais_pernoite": locais_pernoite,
        "viagens": viagens
    }


def executar_sync_tempo_real() -> Dict[str, Any]:
    try:
        dados = carregar_dados_iniciais_banco()
        return {
            "status": "success",
            "viagens": dados["viagens"],
            "usuarios": dados["usuarios"],
            "locais_pernoite": dados["locais_pernoite"]
        }
    except Exception as e:
        return {"status": "error", "detail": str(e), "message": str(e)}


def processar_acao_banco(payload: Dict[str, Any]) -> Dict[str, Any]:
    payload = payload or {}
    acao = (payload.get("acao") or payload.get("action") or "").lower().strip()

    conn = None
    try:
        conn = get_db_connection(autocommit=False)
        with conn.cursor() as cur:

            # =========================================================================
            # 1. EDITAR / FECHAR VIAGEM EM controle_uso
            # =========================================================================
            if acao == "editar_viagem":
                viagem_id = payload.get("id")
                if not viagem_id:
                    raise ValueError("ID da viagem ausente para atualização.")

                placa = str(payload.get("placa") or "").strip().upper()
                veiculo = str(payload.get("veiculo") or "").strip()
                registro_de_viagem = str(payload.get("registro_de_viagem") or "").strip()
                condutor = str(payload.get("condutor") or "").strip()
                destino = str(payload.get("destino") or "").strip()
                data_inicial = payload.get("data_inicial") or None
                hora_inicial = payload.get("hora_inicial") or None
                km_inicial = float(payload.get("km_inicial") or 0)

                data_final = payload.get("data_final") or None
                hora_final = payload.get("hora_final") or None
                km_final_raw = payload.get("km_final")
                km_final = float(km_final_raw) if (km_final_raw is not None and str(km_final_raw).strip() != "") else None
                km_percorrido = float(payload.get("km_percorrido") or 0)
                tempo_de_uso = payload.get("tempo_de_uso") or None

                cur.execute("""
                    UPDATE controle_uso
                    SET placa = %s,
                        veiculo = %s,
                        registro_de_viagem = %s,
                        condutor = %s,
                        destino = %s,
                        data_inicial = %s,
                        hora_inicial = %s,
                        km_inicial = %s,
                        data_final = %s,
                        hora_final = %s,
                        km_final = %s,
                        km_percorrido = %s,
                        tempo_de_uso = %s
                    WHERE id = %s
                """, (
                    placa,
                    veiculo,
                    registro_de_viagem,
                    condutor,
                    destino,
                    data_inicial,
                    hora_inicial,
                    km_inicial,
                    data_final,
                    hora_final,
                    km_final,
                    km_percorrido,
                    tempo_de_uso,
                    int(viagem_id)
                ))

                conn.commit()
                return {"status": "success", "message": "Viagem atualizada com sucesso."}

            # =========================================================================
            # 2. USUÁRIOS EM usuario_frota (INSERIR, EDITAR, EXCLUIR)
            # =========================================================================
            elif acao in ["inserir_usuario", "editar_usuario"]:
                nome_usr = str(payload.get("nome") or payload.get("Nome") or "").strip()
                login_usr = str(payload.get("usuario") or payload.get("Usuario") or "").strip().lower()
                senha_usr = str(payload.get("senha") or payload.get("Senha") or "").strip()
                acesso_usr = str(payload.get("acesso") or payload.get("Acesso") or "").strip()

                if not nome_usr or not login_usr or not senha_usr or not acesso_usr:
                    raise ValueError("Nome, usuário, senha e nível de acesso são obrigatórios.")

                preposicoes = {"de", "da", "do", "das", "dos", "e"}
                partes_nome = nome_usr.split()
                nome_formatado = " ".join(
                    p.lower() if (i > 0 and p.lower() in preposicoes) else p.capitalize()
                    for i, p in enumerate(partes_nome)
                )

                cur.execute("SELECT * FROM usuario_frota LIMIT 0")
                cols_usr = [d[0].lower() for d in (cur.description or [])]
                tem_id = "id" in cols_usr

                if acao == "inserir_usuario":
                    cur.execute("SELECT 1 FROM usuario_frota WHERE LOWER(TRIM(usuario)) = %s", (login_usr,))
                    if cur.fetchone():
                        raise ValueError(f"O usuário '{login_usr}' já está cadastrado.")
                    cur.execute("""
                        INSERT INTO usuario_frota (nome, usuario, senha, acesso)
                        VALUES (%s, %s, %s, %s)
                    """, (nome_formatado, login_usr, senha_usr, acesso_usr))
                else:
                    usr_id = payload.get("id")
                    usuario_original = str(payload.get("usuarioOriginal") or login_usr).strip().lower()

                    if tem_id and usr_id:
                        cur.execute("""
                            UPDATE usuario_frota
                            SET nome = %s, usuario = %s, senha = %s, acesso = %s
                            WHERE id = %s
                        """, (nome_formatado, login_usr, senha_usr, acesso_usr, usr_id))
                    else:
                        cur.execute("""
                            UPDATE usuario_frota
                            SET nome = %s, usuario = %s, senha = %s, acesso = %s
                            WHERE LOWER(TRIM(usuario)) = %s
                        """, (nome_formatado, login_usr, senha_usr, acesso_usr, usuario_original))

                conn.commit()
                return {"status": "success", "message": f"Usuário '{login_usr}' salvo com sucesso em usuario_frota."}

            elif acao == "excluir_usuario":
                usr_id = payload.get("id")
                login_del = str(payload.get("usuario") or "").strip().lower()

                cur.execute("SELECT * FROM usuario_frota LIMIT 0")
                cols_usr = [d[0].lower() for d in (cur.description or [])]
                tem_id = "id" in cols_usr

                if tem_id and usr_id:
                    cur.execute("DELETE FROM usuario_frota WHERE id = %s", (usr_id,))
                elif login_del:
                    cur.execute("DELETE FROM usuario_frota WHERE LOWER(TRIM(usuario)) = %s", (login_del,))
                else:
                    raise ValueError("Identificador do usuário ausente para exclusão.")

                conn.commit()
                return {"status": "success", "message": f"Usuário '{login_del}' excluído com sucesso de usuario_frota."}

    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        erro_formatado = traceback.format_exc()
        print(f"ERRO SQL EM processar_acao_banco:\n{erro_formatado}")
        return {"status": "error", "detail": str(e), "message": str(e)}
    finally:
        if conn:
            conn.close()

    return {"status": "ignored"}


def main():
    if "frotas_state" not in st.session_state:
        try:
            st.session_state["frotas_state"] = {
                "logo_base64_src": obter_logo_base64(),
                "dados_frotas": carregar_dados_iniciais_banco(),
                "last_request_id": None,
                "api_response": None
            }
        except Exception:
            tb = traceback.format_exc()
            st.error("Erro ao conectar no banco de dados PostgreSQL/Supabase:")
            st.code(tb)
            return

    state = st.session_state["frotas_state"]
    dados_frotas = state["dados_frotas"]
    dados_frotas_json_str = json.dumps(dados_frotas, default=str, ensure_ascii=False)
    dados_frotas_b64 = base64.b64encode(dados_frotas_json_str.encode("utf-8")).decode("ascii")
    total_viagens = len(dados_frotas.get("viagens", []))

    supabase_url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", "https://asptoykwjnpxwvnixslw.supabase.co"))
    supabase_key = st.secrets.get("SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY", ""))

    evento_frontend = frotas_component(
        logo_base64_src=state["logo_base64_src"],
        dados_frotas_b64=dados_frotas_b64,
        total_viagens_carregadas=total_viagens,
        api_response=state["api_response"],
        supabase_url=supabase_url,
        supabase_key=supabase_key,
        key="painel_gestao_frotas_principal"
    )

    if isinstance(evento_frontend, dict):
        req_id = evento_frontend.get("request_id")
        endpoint = evento_frontend.get("endpoint")

        if req_id and req_id != state["last_request_id"]:
            state["last_request_id"] = req_id
            payload = evento_frontend.get("payload") or {}

            if endpoint == "/api/action":
                res = processar_acao_banco(payload)
                if res.get("status") == "success":
                    try:
                        state["dados_frotas"] = carregar_dados_iniciais_banco()
                    except Exception:
                        pass
                state["api_response"] = {"request_id": req_id, "data": res}
                st.rerun()

            elif endpoint == "/api/sync":
                res = executar_sync_tempo_real()
                state["api_response"] = {"request_id": req_id, "data": res}
                components.html(
                    f"""
                    <script>
                      const respPayload = {json.dumps({"type": "frotas_sync_reply", "request_id": req_id, "data": res})};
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