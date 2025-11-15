# Sistema de Notificação de Chamados via WhatsApp

## Visão Geral
notificação de chamados técnicos via WhatsApp, integrando-se a bancos de dados PostgreSQL e Oracle para processamento de solicitações e envio de notificações em tempo real.

## 🚀 Funcionalidades Principais

### 1. Monitoramento de Chamados
- Consulta automática de novos chamados em banco de dados PostgreSQL
- Filtragem e priorização baseada em critérios de criticidade
- Rastreamento de chamados já processados para evitar duplicação

### 2. Notificações Inteligentes
- Envio automatizado de mensagens via WhatsApp utilizando a API da Twilio
- Templates personalizados para diferentes níveis de criticidade
- Formatação automática de mensagens para melhor legibilidade

### 3. Gestão de Técnicos
- Mapeamento de técnicos e seus respectivos números de WhatsApp
- Atribuição automática de responsáveis
- Registro de transferências de chamados

### 4. Logs e Rastreabilidade
- Registro de execuções no banco de dados Oracle
- Controle de erros e falhas
- Rastreamento de status de execução

## 🛠️ Requisitos Técnicos

### Dependências Principais
- Python 3.8+
- psycopg2 (PostgreSQL)
- cx_Oracle
- python-dotenv
- twilio

### Variáveis de Ambiente
O sistema requer as seguintes variáveis de ambiente configuradas:
```
# Twilio
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_CONTENT_TEMPLATE_SID=
TWILIO_WHATSAPP_FROM=

# PostgreSQL
DB_HOST=
DB_PORT=
DB_NAME=
DB_USER=
DB_PASSWORD=

# Oracle
ORACLE_ROBO_ID=
ORACLE_DB_USER=
ORACLE_DB_PASS=
ORACLE_DB_DSN=
```

## 📋 Instalação

1. Clone o repositório
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure as variáveis de ambiente no arquivo `.env`
4. Execute o sistema:
   ```bash
   python 3.0.PY
   ```

## ⚙️ Configuração

### Arquivos de Configuração
- `3.0.PY`: Script principal do sistema
- `.env`: Armazena as credenciais e configurações sensíveis
- `chamados_processados.txt`: Mantém o histórico de chamados processados
- `usuarios_whatsapp.txt`: Mapeamento de técnicos e seus contatos

## 📊 Fluxo de Processamento

1. O sistema inicia e registra o início da execução no banco Oracle
2. Consulta novos chamados no PostgreSQL
3. Filtra e processa apenas chamados não atendidos
4. Formata as mensagens conforme o template da Twilio
5. Envia as notificações via WhatsApp
6. Atualiza o status dos chamados processados
7. Registra o término da execução no Oracle

## 📞 Suporte
Para suporte ou dúvidas, entre em contato com o desenvolvedor responsável:

**Desenvolvedor:** Rudieri  
**Versão:** 3.0  
**Última Atualização:** Novembro 2024
