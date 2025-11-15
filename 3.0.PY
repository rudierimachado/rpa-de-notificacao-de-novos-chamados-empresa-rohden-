import psycopg2
import cx_Oracle
import os
import time
import json
import re
from datetime import datetime
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from dotenv import load_dotenv

# ==============================================================
# CONFIGURAÇÕES - PRODUÇÃO
# ==============================================================
load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_CONTENT_TEMPLATE_SID = os.getenv('TWILIO_CONTENT_TEMPLATE_SID')
TWILIO_WHATSAPP_FROM = os.getenv('TWILIO_WHATSAPP_FROM')

DB_HOST = os.getenv('DB_HOST')
DB_PORT = int(os.getenv('DB_PORT', '5432'))
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')

ORACLE_ROBO_ID = os.getenv('ORACLE_ROBO_ID')
ORACLE_DB_USER = os.getenv('ORACLE_DB_USER')
ORACLE_DB_PASS = os.getenv('ORACLE_DB_PASS')
ORACLE_DB_DSN = os.getenv('ORACLE_DB_DSN')

CHAMADOS_ARQUIVO = 'chamados_processados.txt'
USUARIOS_ARQUIVO = 'usuarios_whatsapp.txt'

# ==============================================================
# CLIENTE TWILIO
# ==============================================================
client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# ==============================================================
# LIMPEZA DE DADOS
# ==============================================================
def limpar_para_template(texto):
    if not texto:
        return "N/A"
    
    texto = str(texto)
    texto = re.sub(r'[^\w\s-]', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    texto = texto.strip()
    
    return texto if texto else "N/A"

# ==============================================================
# ENVIO DE MENSAGEM (ATUALIZADO PARA NOVO LAYOUT)
# ==============================================================
def enviar_mensagem_template(cd_chamado, tecnico, criticidade, detalhes, telefone, transferidor, responsavel):
    """Envio com lógica adaptada para o novo layout"""
    try:
        print(f" Enviando para {tecnico} ({telefone})...")
        
        # Preparar dados limpos
        cd_chamado_limpo = limpar_para_template(str(cd_chamado))
        tecnico_limpo = limpar_para_template(tecnico)
        criticidade_limpa = limpar_para_template(criticidade or 'Normal')
        
        setor = limpar_para_template(detalhes.get('setor', 'N/A'))
        contato = limpar_para_template(detalhes.get('contato', 'N/A'))
        assunto = limpar_para_template(detalhes.get('assunto', 'N/A'))
        descricao = limpar_para_template(detalhes.get('descricao', 'N/A'))
        transferidor_limpo = limpar_para_template(transferidor or 'Sistema')
        responsavel_limpo = limpar_para_template(responsavel or tecnico)
        
        # Variáveis do template (NOVO LAYOUT)
        vars_dict = {
            '1': cd_chamado_limpo,
            '2': setor,
            '3': criticidade_limpa,
            '4': contato,
            '5': transferidor_limpo,
            '6': responsavel_limpo,
            '7': assunto,
            '8': descricao
        }
        
        content_vars = json.dumps(vars_dict, ensure_ascii=True, separators=(',', ':'))
        print(f" Variables: {content_vars}")
        
        # Enviar
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_FROM,
            to=telefone,
            content_sid=TWILIO_CONTENT_TEMPLATE_SID,
            content_variables=content_vars
        )
        
        print(f" Enviado! SID: {message.sid}")
        
        # LÓGICA DE VERIFICAÇÃO
        for i in range(8):
            time.sleep(4)
            msg = client.messages(message.sid).fetch()
            status = msg.status
            error_code = msg.error_code
            
            print(f"[{i+1}/8] Status: {status}")
            
            # Se tem erro definitivo
            if error_code:
                print(f" ERRO {error_code}: {msg.error_message}")
                return False
            
            # SUCESSOS (incluindo "sent")
            if status in ['delivered', 'read', 'sent']:
                if status == 'sent':
                    print(f" ENVIADO para {tecnico}! (Status: {status})")
                else:
                    print(f" ENTREGUE para {tecnico}! (Status: {status})")
                return True
                
            # FALHAS DEFINITIVAS
            elif status in ['failed', 'undelivered']:
                print(f" FALHA na entrega para {tecnico}! (Status: {status})")
                return False
        
        # Se chegou até aqui, assumir sucesso se não houve erro
        final_status = msg.status
        print(f" Status final: {final_status}")
        
        # "sent" é considerado sucesso!
        return final_status in ['delivered', 'read', 'sent', 'queued', 'accepted']
        
    except Exception as e:
        print(f" ERRO ao enviar para {tecnico}: {e}")
        return False

# ==============================================================
# PROCESSAR CHAMADO - VERSÃO CORRIGIDA
# ==============================================================
def processar_chamado(chamado_info, usuarios):
    print("DEBUG - processar_chamado recebeu:", chamado_info)
    (cd_chamado, ds_setor, tp_criticidade, nm_contato, ds_assunto, ds_chamado,
     dt_abertura, hr_abertura, cd_exec_destino, cd_transferidor) = chamado_info

    # VALIDAÇÕES EXTRAS DE SEGURANÇA
    tecnico_destino = cd_exec_destino.strip().upper()
    usuario_origem = cd_transferidor.strip().upper() if cd_transferidor else ""
    
    # Não enviar se destino é ATEND ou vazio
    if tecnico_destino in ['ATEND', '', 'NULL']:
        print(f"SKIP: Destino inválido: '{tecnico_destino}'")
        return False
        
    # Não enviar se é o mesmo usuário
    if tecnico_destino == usuario_origem:
        print(f"SKIP: Mesmo usuário: {usuario_origem} = {tecnico_destino}")
        return False

    # Mapear criticidade
    criticidade_texto = mapear_criticidade(tp_criticidade)
    
    # Buscar telefone
    telefone = usuarios.get(tecnico_destino)
    if not telefone:
        print(f"ERRO: Técnico {tecnico_destino} não encontrado no arquivo de usuários")
        return False

    print(f"✅ ENVIANDO: {usuario_origem} → {tecnico_destino} (Chamado {cd_chamado})")
    
    detalhes = {
        'setor': ds_setor,
        'contato': nm_contato,
        'assunto': ds_assunto,
        'descricao': ds_chamado
    }

    sucesso = enviar_mensagem_template(cd_chamado, tecnico_destino, criticidade_texto, detalhes, telefone, cd_transferidor, cd_exec_destino)
    if sucesso:
        marcar_chamado_processado(cd_chamado)
    return sucesso

# ==============================================================
# CARREGAR TÉCNICOS (MANTIDO IGUAL)
# ==============================================================
def carregar_usuarios_whatsapp():
    usuarios = {}
    if not os.path.exists(USUARIOS_ARQUIVO):
        print(f"ERRO: Arquivo {USUARIOS_ARQUIVO} não encontrado!")
        return usuarios

    with open(USUARIOS_ARQUIVO, 'r', encoding='utf-8') as f:
        for linha in f:
            linha = linha.strip()
            if not linha or '=' not in linha:
                continue
            nome, numero = linha.split('=', 1)
            nome = nome.strip().upper()
            numero = numero.strip()

            # Formatar número para Twilio
            if numero.startswith('55'):
                numero_formatado = f"whatsapp:+{numero}"
            elif numero.startswith('5'):
                numero_formatado = f"whatsapp:+{numero}"
            else:
                numero_formatado = f"whatsapp:+55{numero}"

            usuarios[nome] = numero_formatado

    print(f"[OK] {len(usuarios)} técnicos carregados")
    return usuarios

# ==============================================================
# CONEXÃO BANCO (MANTIDO IGUAL)
# ==============================================================
def conectar_banco_postgres():
    try:
        return psycopg2.connect(
            host=DB_HOST, port=DB_PORT, database=DB_NAME,
            user=DB_USER, password=DB_PASSWORD
        )
    except Exception as e:
        print(f"Erro PostgreSQL: {e}")
        return None

def conectar_banco_oracle():
    try:
        return cx_Oracle.connect(ORACLE_DB_USER, ORACLE_DB_PASS, ORACLE_DB_DSN)
    except Exception as e:
        print(f"Erro Oracle: {e}")
        return None

# ==============================================================
# LOG ORACLE (MANTIDO IGUAL)
# ==============================================================
def registrar_inicio_oracle():
    conn = conectar_banco_oracle()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("SELECT NOME FROM SYSROH.ROBOS_CADASTRADOS WHERE ID = :id", id=ORACLE_ROBO_ID)
        row = cur.fetchone()
        nome = row[0] if row else "Robô WhatsApp"
        cur.execute("""
            INSERT INTO SYSROH.ROBOS_LOG_EXECUCOES 
            (ROBO_ID, DATA_EXECUCAO, STATUS, USUARIO_EXECUCAO, NOME_ROBO)
            VALUES (:id, CURRENT_TIMESTAMP, 'INICIADO', 'SISTEMA', :nome)
        """, id=ORACLE_ROBO_ID, nome=nome)
        cur.execute("UPDATE SYSROH.ROBOS_CADASTRADOS SET ULTIMA_EXECUCAO = CURRENT_TIMESTAMP WHERE ID = :id", id=ORACLE_ROBO_ID)
        conn.commit()
        print(f"[OK] Início registrado: {nome}")
        return True
    except Exception as e:
        print(f"Erro ao registrar início: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def registrar_fim_oracle(exit_code):
    conn = conectar_banco_oracle()
    if not conn: return False
    try:
        cur = conn.cursor()
        status = "CONCLUIDO" if exit_code == 0 else "ERRO"
        cur.execute("""
            SELECT ID FROM SYSROH.ROBOS_LOG_EXECUCOES
            WHERE ROBO_ID = :id AND STATUS = 'INICIADO'
            ORDER BY DATA_EXECUCAO DESC FETCH FIRST 1 ROWS ONLY
        """, id=ORACLE_ROBO_ID)
        row = cur.fetchone()
        if not row:
            print("AVISO: Nenhum log INICIADO encontrado.")
            return False
        log_id = row[0]
        cur.execute("""
            UPDATE SYSROH.ROBOS_LOG_EXECUCOES
            SET DATA_FIM = CURRENT_TIMESTAMP, STATUS = :status,
                TEMPO_EXECUCAO_SEGUNDOS = ROUND(
                    (CAST(CURRENT_TIMESTAMP AS DATE) - CAST(DATA_EXECUCAO AS DATE)) * 86400, 2
                )
            WHERE ID = :log_id
        """, status=status, log_id=log_id)
        conn.commit()
        print(f"[OK] Fim registrado: {status}")
        return True
    except Exception as e:
        print(f"Erro ao registrar fim: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

# ==============================================================
# CONTROLE DE CHAMADOS (MANTIDO IGUAL)
# ==============================================================
def ler_chamados_processados():
    if not os.path.exists(CHAMADOS_ARQUIVO):
        with open(CHAMADOS_ARQUIVO, 'w') as f: pass
        return set()
    with open(CHAMADOS_ARQUIVO, 'r') as f:
        return set(f.read().splitlines())

def marcar_chamado_processado(cd_chamado):
    if str(cd_chamado) not in ler_chamados_processados():
        with open(CHAMADOS_ARQUIVO, 'a') as f:
            f.write(f"{cd_chamado}\n")
        print(f" Chamado {cd_chamado} processado com sucesso")
    else:
        print(f" Falha no chamado {cd_chamado}")

# ==============================================================
# CONSULTA CHAMADOS - VERSÃO CORRIGIDA
# ==============================================================
def obter_chamados_novos():
    conn = conectar_banco_postgres()
    if not conn:
        return []
    processados = ler_chamados_processados()
    novos = []
    data_ref = datetime.now().date()
    data_ref_str = data_ref.strftime('%Y-%m-%d')
    data_ref_compact = data_ref.strftime('%Y%m%d')
    print(f"DEBUG - Data de referência local para busca: {data_ref_str}")
    
    try:
        with conn.cursor() as cur:
            # Consulta corrigida com lógica melhorada
            cur.execute("""
                WITH movimentos_do_dia AS (
                    -- Pega todos os movimentos do dia
                    SELECT M.CD_CHAMADO, M.CD_EXEC_DESTINO, M.CD_USUARIO,
                           M.DT_MOVIMENTO, M.HR_MOVIMENTO, M.CD_STATUS,
                           ROW_NUMBER() OVER (
                               PARTITION BY M.CD_CHAMADO 
                               ORDER BY M.DT_MOVIMENTO DESC, M.HR_MOVIMENTO DESC
                           ) as rn_movimento
                    FROM CRM.MOVIMENTO M
                    WHERE (
                            LEFT(M.DT_MOVIMENTO::text, 10) = %(data_ref)s
                            OR REPLACE(REPLACE(M.DT_MOVIMENTO::text, '-', ''), '/', '') = %(data_ref_compact)s
                         )
                      AND M.CD_STATUS <> '99'
                ),
                ultimo_status_geral AS (
                    -- Pega o último movimento de cada chamado (independente da data)
                    SELECT M.CD_CHAMADO, 
                           M.CD_EXEC_DESTINO as DESTINO_ATUAL,
                           M.CD_USUARIO as ULTIMO_USUARIO,
                           ROW_NUMBER() OVER (
                               PARTITION BY M.CD_CHAMADO 
                               ORDER BY M.DT_MOVIMENTO DESC, M.HR_MOVIMENTO DESC
                           ) as rn_geral
                    FROM CRM.MOVIMENTO M
                    WHERE M.CD_STATUS <> '99'
                ),
                movimentos_validos AS (
                    -- Filtra apenas movimentos válidos para notificação
                    SELECT MD.CD_CHAMADO, MD.CD_EXEC_DESTINO, MD.CD_USUARIO
                    FROM movimentos_do_dia MD
                    JOIN ultimo_status_geral USG ON USG.CD_CHAMADO = MD.CD_CHAMADO AND USG.rn_geral = 1
                    WHERE MD.rn_movimento = 1  -- Último movimento do dia
                      -- REGRAS DE NEGÓCIO:
                      AND UPPER(MD.CD_EXEC_DESTINO) <> 'ATEND'  -- Destino não pode ser ATEND
                      AND UPPER(USG.DESTINO_ATUAL) <> 'ATEND'   -- Status atual não pode ser ATEND
                      AND MD.CD_USUARIO <> MD.CD_EXEC_DESTINO   -- Quem moveu ≠ destino
                      -- Evita notificar o próprio usuário que fez o movimento
                      AND MD.CD_EXEC_DESTINO NOT IN (
                          SELECT DISTINCT CD_USUARIO 
                          FROM CRM.MOVIMENTO M2 
                          WHERE M2.CD_CHAMADO = MD.CD_CHAMADO 
                            AND M2.DT_MOVIMENTO::date >= CURRENT_DATE - INTERVAL '1 day'
                      )
                )
                -- Consulta final com dados do chamado
                SELECT C.CD_CHAMADO, C.DS_SETOR, C.TP_CRITICIDADE, C.NM_CONTATO,
                       C.DS_ASSUNTO, C.DS_CHAMADO, C.DT_ABERTURA, C.HR_ABERTURA,
                       MV.CD_EXEC_DESTINO, MV.CD_USUARIO
                FROM CRM.CHAMADO C
                JOIN movimentos_validos MV ON C.CD_CHAMADO = MV.CD_CHAMADO
                WHERE C.CD_STATUS NOT IN ('90', '99')  -- Chamado deve estar ativo
                  AND C.nm_equipe = 'TI'              -- Apenas equipe TI
                ORDER BY C.CD_CHAMADO
            """, {'data_ref': data_ref_str, 'data_ref_compact': data_ref_compact})

            rows = cur.fetchall()
            print("DEBUG - CHAMADOS RETORNADOS PELA CONSULTA CORRIGIDA:")
            for r in rows:
                cd_chamado = r[0]
                destino = r[8]
                transferidor = r[9]
                print(f"   Chamado {cd_chamado}: {transferidor} → {destino}")

            for row in rows:
                cd = str(row[0])
                if cd in processados:
                    print(f"DEBUG - Chamado {cd} já processado, pulando.")
                    continue
                print(f"DEBUG - Chamado {cd} é NOVO e válido para notificação.")
                novos.append(row)

            print(f"DEBUG - Total de chamados novos: {len(novos)}")
            return novos

    except Exception as e:
        print(f"Erro na consulta: {e}")
        return []
    finally:
        conn.close()

# ==============================================================
# FUNÇÃO PARA MAPEAR CRITICIDADE
# ==============================================================
def mapear_criticidade(valor_criticidade):
    try:
        # Converte para inteiro caso venha como string
        if valor_criticidade is not None and valor_criticidade != '':
            valor_num = int(valor_criticidade)
            
            # Mapeamento conforme solicitado
            if valor_num == 0:
                return "Ambiente Parado"
            elif valor_num == 1:
                return "Urgente"
            elif valor_num == 2:
                return "Normal"
            else:
                return f"Criticidade {valor_criticidade}"
        else:
            return "Normal"  # Valor padrão
    except:
        return f"Criticidade {valor_criticidade}"

# ==============================================================
# AUTOMAÇÃO PRINCIPAL (MANTIDA IGUAL)
# ==============================================================
def automacao():
    print(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] INICIANDO CICLO")
    
    usuarios = carregar_usuarios_whatsapp()
    if not usuarios:
        print("❌ Nenhum técnico carregado")
        return

    novos = obter_chamados_novos()
    if not novos:
        print("ℹ️ Nenhum chamado novo encontrado")
        return

    print(f"📋 {len(novos)} chamados novos para processar")
    
    sucessos = 0
    for i, chamado in enumerate(novos, 1):
        cd_chamado = chamado[0]
        if str(cd_chamado) in ler_chamados_processados():
            continue
            
        print(f"\n📄 Processando {i}/{len(novos)}")
        if processar_chamado(chamado, usuarios):
            sucessos += 1
        
        if i < len(novos):
            print("⏳ Aguardando 10 segundos...")
            time.sleep(10)

    print(f"\n📊 RESULTADO: {sucessos}/{len(novos)} mensagens entregues")

# ==============================================================
# EXECUÇÃO
# ==============================================================
if __name__ == '__main__':
    print("🤖 ROBÔ WHATSAPP CHAMADOS - VERSÃO CORRIGIDA")
    print("📞 Número:", TWILIO_WHATSAPP_FROM)
    print("📄 Template:", TWILIO_CONTENT_TEMPLATE_SID)
    print("=" * 50)
    
    if not os.path.exists(USUARIOS_ARQUIVO):
        print(f"❌ {USUARIOS_ARQUIVO} não encontrado!")
        exit(1)
    
    print("✅ Iniciando monitoramento...")
    
    try:
        while True:
            try:
                automacao()
            except KeyboardInterrupt:
                print("\n🛑 Interrompido pelo usuário")
                break
            except Exception as e:
                print(f"❌ ERRO GERAL: {e}")
            
            print(f"\n⏰ Próximo ciclo em 2 minutos...")
            time.sleep(120)
    except KeyboardInterrupt:
        print("\n👋 Robô finalizado")