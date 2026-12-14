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
# CONFIGURAÇÃO DA PÁGINA STREAMLIT (dashbord_frota - TELA CHEIA SEM BORDAS)
# =========================================================================
st.set_page_config(
    page_title="dashbord_frota - Gestão de Frotas",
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
    st.error("Erro crítico: index.html não encontrado no repositório do dashbord_frota.")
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
BUILD_COMPONENT_DIR = Path(tempfile.gettempdir()) / "dashbord_frota_component"
BUILD_COMPONENT_DIR.mkdir(parents=True, exist_ok=True)
DESTINO_HTML = BUILD_COMPONENT_DIR / "index.html"

html_conteudo = ARQUIVO_HTML_ORIGEM.read_text(encoding="utf-8")
if LOGO_DATA_URI:
    html_conteudo = html_conteudo.replace('id="loginLogoImg"', f'id="loginLogoImg" src="{LOGO_DATA_URI}"')
    html_conteudo = html_conteudo.replace('id="headerLogoImg"', f'id="headerLogoImg" src="{LOGO_DATA_URI}"')

DESTINO_HTML.write_text(html_conteudo, encoding="utf-8")

# 4. Declara o componente bidirecional vinculado ao dashbord_frota
dashbord_frota_component = components.declare_component("dashbord_frota_app", path=str(BUILD_COMPONENT_DIR))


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


def serializar_linha(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    for k, val in item.items():
        if val is None:
            continue
        if k in ("data_inicial", "data_final", "data"):
            item[k] = str(val)[:10]
        elif k in ("hora_inicial", "hora_final"):
            item[k] = str(val)[:5]
        elif k in ("km_inicial", "km_final", "km_percorrido", "litros", "valor", "km"):
            item[k] = float(val)
    return item


def carregar_usuarios_frota(cur) -> list:
    try:
        cur.execute("SELECT id, nome, usuario, senha, acesso FROM usuario_frota ORDER BY nome ASC")
        return [dict(u) for u in (cur.fetchall() or [])]
    except Exception:
        try:
            cur.execute("SELECT nome, usuario, senha, acesso FROM usuario_frota ORDER BY nome ASC")
            return [dict(u) for u in (cur.fetchall() or [])]
        except Exception:
            return []


def carregar_frota_e_locais(cur) -> tuple:
    try:
        cur.execute("""
            SELECT id,
                   COALESCE(placa, '') AS placa,
                   COALESCE(descricao, '') AS descricao,
                   COALESCE(local_pernoite, '') AS local_pernoite,
                   COALESCE(tipo, '') AS tipo
            FROM frota
            ORDER BY placa ASC
        """)
        frota = [dict(f) for f in (cur.fetchall() or [])]
        locais_pernoite = sorted(list(set([
            str(f.get("local_pernoite") or "").strip()
            for f in frota
            if str(f.get("local_pernoite") or "").strip()
        ])))
        return frota, locais_pernoite
    except Exception:
        return [], []


def carregar_postos_abastecimento(cur) -> list:
    try:
        cur.execute("""
            SELECT id,
                   COALESCE(nome, '') AS nome,
                   COALESCE(cidade, '') AS cidade,
                   COALESCE(observacao, '') AS observacao
            FROM postos_abastecimento
            ORDER BY nome ASC
        """)
        return [dict(p) for p in (cur.fetchall() or [])]
    except Exception:
        return []


def carregar_combustivel_frota(cur) -> list:
    try:
        cur.execute("""
            SELECT id,
                   data,
                   COALESCE(placa, '') AS placa,
                   COALESCE(veiculo, '') AS veiculo,
                   COALESCE(litros, 0) AS litros,
                   COALESCE(valor, 0) AS valor,
                   COALESCE(combustivel, '') AS combustivel,
                   COALESCE(motorista, '') AS motorista,
                   COALESCE(posto_de_abastecimento, '') AS posto_de_abastecimento,
                   COALESCE(observacao, '') AS observacao,
                   COALESCE(tipo, '') AS tipo
            FROM controle_combustivel
            ORDER BY data DESC, id DESC
        """)
        return [serializar_linha(r) for r in (cur.fetchall() or [])]
    except Exception:
        return []


def carregar_manutencoes_frota(cur) -> list:
    try:
        cur.execute("""
            SELECT id,
                   data,
                   COALESCE(placa, '') AS placa,
                   COALESCE(veiculo, '') AS veiculo,
                   COALESCE(filial, '') AS filial,
                   COALESCE(tipo, '') AS tipo,
                   COALESCE(oficina, '') AS oficina,
                   COALESCE(descricao_servico, '') AS descricao_servico,
                   COALESCE(km, 0) AS km,
                   COALESCE(valor, 0) AS valor,
                   COALESCE(observacao, '') AS observacao
            FROM manutencao_veiculos
            ORDER BY data DESC, id DESC
        """)
        return [serializar_linha(r) for r in (cur.fetchall() or [])]
    except Exception:
        return []


def carregar_dados_iniciais_banco() -> Dict[str, Any]:
    usuarios = []
    viagens = []
    frota = []
    locais_pernoite = []
    combustivel = []
    postos = []
    manutencoes = []

    with get_db_connection(autocommit=True) as conn:
        with conn.cursor() as cur:
            usuarios = carregar_usuarios_frota(cur)
            frota, locais_pernoite = carregar_frota_e_locais(cur)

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
            viagens = [serializar_linha(r) for r in (cur.fetchall() or [])]

            combustivel = carregar_combustivel_frota(cur)
            postos = carregar_postos_abastecimento(cur)
            manutencoes = carregar_manutencoes_frota(cur)

    return {
        "usuarios": usuarios,
        "frota": frota,
        "locais_pernoite": locais_pernoite,
        "viagens": viagens,
        "combustivel": combustivel,
        "postos": postos,
        "manutencoes": manutencoes
    }


def executar_sync_tempo_real() -> Dict[str, Any]:
    try:
        dados = carregar_dados_iniciais_banco()
        return {
            "status": "success",
            "viagens": dados["viagens"],
            "frota": dados["frota"],
            "combustivel": dados["combustivel"],
            "postos": dados["postos"],
            "manutencoes": dados["manutencoes"],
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

            if acao == "login_usuario_frota":
                login_in = str(payload.get("usuario") or "").strip().lower()
                senha_in = str(payload.get("senha") or "").strip()

                cur.execute("""
                    SELECT id, nome, usuario, senha, acesso
                    FROM usuario_frota
                    WHERE LOWER(TRIM(usuario)) = %s AND TRIM(senha) = %s
                    LIMIT 1
                """, (login_in, senha_in))
                user_row = cur.fetchone()
                if not user_row:
                    return {"status": "error", "message": "Usuário ou senha incorretos na tabela usuario_frota."}
                return {"status": "success", "usuario": dict(user_row)}

            elif acao == "editar_viagem":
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
                    placa, veiculo, registro_de_viagem, condutor, destino,
                    data_inicial, hora_inicial, km_inicial,
                    data_final, hora_final, km_final, km_percorrido, tempo_de_uso,
                    int(viagem_id)
                ))

                conn.commit()
                return {"status": "success", "message": "Viagem atualizada com sucesso."}

            elif acao in ["inserir_veiculo", "editar_veiculo"]:
                placa = str(payload.get("placa") or "").strip().upper()
                descricao = str(payload.get("descricao") or "").strip()
                local_pernoite = str(payload.get("local_pernoite") or "").strip()
                tipo = str(payload.get("tipo") or "").strip()

                if not placa or not descricao or not local_pernoite or not tipo:
                    raise ValueError("Placa, veículo, local de pernoite e tipo são obrigatórios.")

                novo_id = None
                if acao == "inserir_veiculo":
                    cur.execute("SELECT id FROM frota WHERE UPPER(TRIM(placa)) = %s LIMIT 1", (placa,))
                    if cur.fetchone():
                        raise ValueError(f"A placa '{placa}' já está cadastrada na tabela frota.")
                    cur.execute("""
                        INSERT INTO frota (placa, descricao, local_pernoite, tipo)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id
                    """, (placa, descricao, local_pernoite, tipo))
                    row_id = cur.fetchone()
                    novo_id = row_id["id"] if row_id else None
                else:
                    veic_id = payload.get("id")
                    if not veic_id:
                        raise ValueError("ID do veículo ausente para edição.")
                    cur.execute("""
                        UPDATE frota
                        SET placa = %s,
                            descricao = %s,
                            local_pernoite = %s,
                            tipo = %s
                        WHERE id = %s
                    """, (placa, descricao, local_pernoite, tipo, int(veic_id)))
                    novo_id = int(veic_id)

                conn.commit()
                frota_atualizada, locais_atualizados = carregar_frota_e_locais(cur)
                return {
                    "status": "success",
                    "id": novo_id,
                    "frota": frota_atualizada,
                    "locais_pernoite": locais_atualizados,
                    "message": "Veículo salvo com sucesso em frota."
                }

            elif acao == "excluir_veiculo":
                veic_id = payload.get("id")
                if not veic_id:
                    raise ValueError("ID do veículo ausente para exclusão.")
                cur.execute("DELETE FROM frota WHERE id = %s", (int(veic_id),))
                conn.commit()
                frota_atualizada, locais_atualizados = carregar_frota_e_locais(cur)
                return {
                    "status": "success",
                    "frota": frota_atualizada,
                    "locais_pernoite": locais_atualizados,
                    "message": "Veículo excluído com sucesso."
                }

            elif acao == "inserir_posto":
                nome_posto = str(payload.get("nome") or "").strip()
                cidade_posto = str(payload.get("cidade") or "").strip()
                obs_posto = str(payload.get("observacao") or "").strip()
                if not nome_posto:
                    raise ValueError("O nome do posto é obrigatório.")

                cur.execute("""
                    INSERT INTO postos_abastecimento (nome, cidade, observacao)
                    VALUES (%s, %s, %s)
                    RETURNING id
                """, (nome_posto, cidade_posto, obs_posto))
                row_id = cur.fetchone()
                novo_id = row_id["id"] if row_id else None
                conn.commit()
                postos_atualizados = carregar_postos_abastecimento(cur)
                return {
                    "status": "success",
                    "id": novo_id,
                    "postos": postos_atualizados,
                    "message": "Posto cadastrado com sucesso."
                }

            elif acao == "excluir_posto":
                posto_id = payload.get("id")
                if not posto_id:
                    raise ValueError("ID do posto ausente para exclusão.")
                cur.execute("DELETE FROM postos_abastecimento WHERE id = %s", (int(posto_id),))
                conn.commit()
                return {"status": "success", "message": "Posto excluído com sucesso."}

            elif acao in ["inserir_combustivel", "editar_combustivel"]:
                data_comb = payload.get("data") or None
                placa = str(payload.get("placa") or "").strip().upper()
                veiculo = str(payload.get("veiculo") or "").strip()
                litros = float(payload.get("litros") or 0)
                valor = float(payload.get("valor") or 0)
                combustivel = str(payload.get("combustivel") or "").strip()
                motorista = str(payload.get("motorista") or "").strip()
                posto = str(payload.get("posto_de_abastecimento") or "").strip()
                observacao = str(payload.get("observacao") or "").strip()
                tipo = str(payload.get("tipo") or "").strip()

                if not data_comb or not placa or not veiculo or litros <= 0 or valor <= 0 or not motorista:
                    raise ValueError("Data, placa, veículo, litros, valor e motorista são obrigatórios.")

                novo_id = None
                if acao == "inserir_combustivel":
                    cur.execute("""
                        INSERT INTO controle_combustivel
                            (data, placa, veiculo, litros, valor, combustivel, motorista, posto_de_abastecimento, observacao, tipo)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (data_comb, placa, veiculo, litros, valor, combustivel, motorista, posto, observacao, tipo))
                    row_id = cur.fetchone()
                    novo_id = row_id["id"] if row_id else None
                else:
                    comb_id = payload.get("id")
                    if not comb_id:
                        raise ValueError("ID do registro de combustível ausente para edição.")
                    cur.execute("""
                        UPDATE controle_combustivel
                        SET data = %s,
                            placa = %s,
                            veiculo = %s,
                            litros = %s,
                            valor = %s,
                            combustivel = %s,
                            motorista = %s,
                            posto_de_abastecimento = %s,
                            observacao = %s,
                            tipo = %s
                        WHERE id = %s
                    """, (data_comb, placa, veiculo, litros, valor, combustivel, motorista, posto, observacao, tipo, int(comb_id)))
                    novo_id = int(comb_id)

                conn.commit()
                lista_atualizada = carregar_combustivel_frota(cur)
                return {
                    "status": "success",
                    "id": novo_id,
                    "combustivel": lista_atualizada,
                    "message": "Abastecimento salvo com sucesso em controle_combustivel."
                }

            elif acao == "excluir_combustivel":
                comb_id = payload.get("id")
                if not comb_id:
                    raise ValueError("ID do abastecimento ausente para exclusão.")
                cur.execute("DELETE FROM controle_combustivel WHERE id = %s", (int(comb_id),))
                conn.commit()
                return {"status": "success", "message": "Abastecimento excluído com sucesso."}

            elif acao in ["inserir_manutencao", "editar_manutencao"]:
                data_manut = payload.get("data") or None
                placa = str(payload.get("placa") or "").strip().upper()
                veiculo = str(payload.get("veiculo") or "").strip()
                filial = str(payload.get("filial") or "").strip()
                tipo = str(payload.get("tipo") or "").strip()
                oficina = str(payload.get("oficina") or "").strip()
                descricao_servico = str(payload.get("descricao_servico") or "").strip()
                km = float(payload.get("km") or 0)
                valor = float(payload.get("valor") or 0)
                observacao = str(payload.get("observacao") or "").strip()

                if not data_manut or not placa or not veiculo or not oficina or not descricao_servico:
                    raise ValueError("Data, placa, veículo, oficina e descrição do serviço são obrigatórios.")

                novo_id = None
                if acao == "inserir_manutencao":
                    cur.execute("""
                        INSERT INTO manutencao_veiculos
                            (data, placa, veiculo, filial, tipo, oficina, descricao_servico, km, valor, observacao)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (data_manut, placa, veiculo, filial, tipo, oficina, descricao_servico, km, valor, observacao))
                    row_id = cur.fetchone()
                    novo_id = row_id["id"] if row_id else None
                else:
                    manut_id = payload.get("id")
                    if not manut_id:
                        raise ValueError("ID da manutenção ausente para edição.")
                    cur.execute("""
                        UPDATE manutencao_veiculos
                        SET data = %s,
                            placa = %s,
                            veiculo = %s,
                            filial = %s,
                            tipo = %s,
                            oficina = %s,
                            descricao_servico = %s,
                            km = %s,
                            valor = %s,
                            observacao = %s
                        WHERE id = %s
                    """, (data_manut, placa, veiculo, filial, tipo, oficina, descricao_servico, km, valor, observacao, int(manut_id)))
                    novo_id = int(manut_id)

                conn.commit()
                lista_manut_atualizada = carregar_manutencoes_frota(cur)
                return {
                    "status": "success",
                    "id": novo_id,
                    "manutencoes": lista_manut_atualizada,
                    "message": "Manutenção salva com sucesso em manutencao_veiculos."
                }

            elif acao == "excluir_manutencao":
                manut_id = payload.get("id")
                if not manut_id:
                    raise ValueError("ID da manutenção ausente para exclusão.")
                cur.execute("DELETE FROM manutencao_veiculos WHERE id = %s", (int(manut_id),))
                conn.commit()
                return {"status": "success", "message": "Manutenção excluída com sucesso."}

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
                usuarios_atualizados = carregar_usuarios_frota(cur)
                return {
                    "status": "success",
                    "usuarios": usuarios_atualizados,
                    "message": f"Usuário '{login_usr}' salvo com sucesso em usuario_frota."
                }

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
    if "dashbord_frota_state" not in st.session_state:
        try:
            st.session_state["dashbord_frota_state"] = {
                "logo_base64_src": obter_logo_base64(),
                "dados_dashbord_frota": carregar_dados_iniciais_banco(),
                "last_request_id": None,
                "api_response": None
            }
        except Exception:
            tb = traceback.format_exc()
            st.error("Erro ao conectar no banco de dados PostgreSQL/Supabase (dashbord_frota):")
            st.code(tb)
            return

    state = st.session_state["dashbord_frota_state"]
    dados_dashbord_frota = state["dados_dashbord_frota"]
    dados_json_str = json.dumps(dados_dashbord_frota, default=str, ensure_ascii=False)
    dados_dashbord_frota_b64 = base64.b64encode(dados_json_str.encode("utf-8")).decode("ascii")
    total_viagens = len(dados_dashbord_frota.get("viagens", []))

    supabase_url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", "https://asptoykwjnpxwvnixslw.supabase.co"))
    supabase_key = st.secrets.get("SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY", ""))

    evento_frontend = dashbord_frota_component(
        logo_base64_src=state["logo_base64_src"],
        dados_dashbord_frota_b64=dados_dashbord_frota_b64,
        total_viagens_carregadas=total_viagens,
        api_response=state["api_response"],
        supabase_url=supabase_url,
        supabase_key=supabase_key,
        key="dashbord_frota_principal"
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
                        state["dados_dashbord_frota"] = carregar_dados_iniciais_banco()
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
                      const respPayload = {json.dumps({"type": "dashbord_frota_sync_reply", "request_id": req_id, "data": res})};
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