# SGE — Sistema de Gerenciamento de Estoque

Aplicação web full-stack para controle de inventário, movimentações de estoque e geração de relatórios CSV.

**Stack:** Python 3.11+ · Flask 3 · MySQL 8 · Bootstrap 5 · Vanilla JS

---

## Funcionalidades

| Módulo | Operações |
|---|---|
| Autenticação | Login/logout com sessão segura, dois níveis de acesso (admin/operador) |
| Produtos | CRUD completo + filtro por nome/SKU/categoria + soft-delete |
| Categorias | CRUD + proteção contra exclusão com produtos vinculados |
| Fornecedores | CRUD + soft-delete |
| Entradas | Registro de entrada com atualização automática do estoque |
| Saídas | Registro de saída com validação de estoque disponível + motivo |
| Dashboard | KPIs em tempo real, produtos críticos, últimas movimentações |
| Relatórios | Exportação CSV com BOM UTF-8 (compatível com Excel) |

---

## Setup local

### 1. Pré-requisitos

- Python 3.11+
- MySQL 8.0+
- `pip`

### 2. Clone e instale dependências

```bash
git clone <url-do-repo>
cd sistema-de-gerenciamento-de-estoque

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure o banco de dados

```sql
-- No MySQL Workbench ou CLI:
source schema.sql
```

Isso cria o banco `estoque_db`, as 6 tabelas, os índices e insere dados iniciais (categorias, fornecedores e um usuário admin).

### 4. Configure as variáveis de ambiente

```bash
cp .env.example .env
# Edite .env com suas credenciais MySQL e uma chave secreta forte
```

```env
FLASK_SECRET_KEY=gere-uma-chave-com-python-secrets
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=sua_senha
DB_NAME=estoque_db
```

> Para gerar uma chave segura: `python -c "import secrets; print(secrets.token_hex(32))"`

### 5. Execute a aplicação

```bash
python app.py
```

Acesse `http://localhost:5000`

**Credenciais padrão:**
- E-mail: `admin@estoque.com`
- Senha: `Admin@123`

> **Importante:** Troque a senha na primeira utilização. O hash no `schema.sql` é apenas demonstrativo — use a rota de criação de usuários para criar um admin real com `generate_password_hash`.

---

## Estrutura do projeto

```
├── app.py                  # Aplicação Flask (rotas, lógica, DB)
├── schema.sql              # DDL completo do banco de dados
├── requirements.txt
├── .env.example
├── static/
│   ├── css/style.css       # Estilos customizados (sobre Bootstrap)
│   └── js/main.js          # Confirmações, auto-dismiss de alertas
└── templates/
    ├── base.html           # Layout base com navbar
    ├── login.html          # Tela de login (standalone)
    ├── dashboard.html      # Dashboard com KPIs
    ├── products/           # list.html · form.html
    ├── categories/         # list.html · form.html
    ├── suppliers/          # list.html · form.html
    ├── stock/              # entries.html · entry_form.html
    │                         exits.html · exit_form.html
    └── users/              # list.html · form.html
```

---

## Diagrama do banco de dados (Mermaid)

```mermaid
erDiagram
    USUARIOS {
        int id PK
        varchar nome
        varchar email UK
        varchar senha_hash
        enum nivel_acesso
        tinyint ativo
        datetime criado_em
    }

    CATEGORIAS {
        int id PK
        varchar nome UK
        text descricao
        datetime criado_em
    }

    FORNECEDORES {
        int id PK
        varchar nome
        char cnpj UK
        varchar email
        varchar telefone
        varchar endereco
        tinyint ativo
        datetime criado_em
    }

    PRODUTOS {
        int id PK
        varchar nome
        varchar sku UK
        decimal preco_custo
        decimal preco_venda
        int quantidade_atual
        int quantidade_minima
        int id_categoria FK
        int id_fornecedor FK
        tinyint ativo
        datetime criado_em
        datetime atualizado_em
    }

    ENTRADAS_ESTOQUE {
        int id PK
        int id_produto FK
        int id_usuario FK
        int quantidade
        decimal preco_unitario
        text observacao
        datetime criado_em
    }

    SAIDAS_ESTOQUE {
        int id PK
        int id_produto FK
        int id_usuario FK
        int quantidade
        decimal preco_unitario
        enum motivo
        text observacao
        datetime criado_em
    }

    CATEGORIAS    ||--o{ PRODUTOS         : "classifica"
    FORNECEDORES  ||--o{ PRODUTOS         : "abastece"
    PRODUTOS      ||--o{ ENTRADAS_ESTOQUE : "recebe"
    PRODUTOS      ||--o{ SAIDAS_ESTOQUE   : "consome"
    USUARIOS      ||--o{ ENTRADAS_ESTOQUE : "registra"
    USUARIOS      ||--o{ SAIDAS_ESTOQUE   : "registra"
```

---

## Rotas da API

### Autenticação
| Método | Rota | Descrição |
|---|---|---|
| GET/POST | `/login` | Formulário de login |
| GET | `/logout` | Encerra a sessão |

### Dashboard
| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Dashboard com KPIs |

### Produtos
| Método | Rota | Descrição |
|---|---|---|
| GET | `/produtos` | Listagem com filtros |
| GET/POST | `/produtos/novo` | Criar produto |
| GET/POST | `/produtos/<id>/editar` | Editar produto |
| POST | `/produtos/<id>/excluir` | Soft-delete |

### Categorias
| Método | Rota | Descrição |
|---|---|---|
| GET | `/categorias` | Listagem |
| GET/POST | `/categorias/nova` | Criar |
| GET/POST | `/categorias/<id>/editar` | Editar |
| POST | `/categorias/<id>/excluir` | Excluir (se sem produtos) |

### Fornecedores
| Método | Rota | Descrição |
|---|---|---|
| GET | `/fornecedores` | Listagem |
| GET/POST | `/fornecedores/novo` | Criar |
| GET/POST | `/fornecedores/<id>/editar` | Editar |
| POST | `/fornecedores/<id>/excluir` | Soft-delete |

### Movimentações de Estoque
| Método | Rota | Descrição |
|---|---|---|
| GET | `/estoque/entradas` | Listagem de entradas |
| GET/POST | `/estoque/entradas/nova` | Registrar entrada |
| GET | `/estoque/saidas` | Listagem de saídas |
| GET/POST | `/estoque/saidas/nova` | Registrar saída |

### Usuários (admin only)
| Método | Rota | Descrição |
|---|---|---|
| GET | `/usuarios` | Listagem |
| GET/POST | `/usuarios/novo` | Criar usuário |
| POST | `/usuarios/<id>/toggle` | Ativar/desativar |

### Relatórios
| Método | Rota | Descrição |
|---|---|---|
| GET | `/relatorios/exportar-csv` | Download do CSV do estoque |

---

## Decisões técnicas

**Soft-delete em Produtos e Fornecedores:** registros nunca são deletados fisicamente, preservando a integridade do histórico de movimentações.

**Atualização de estoque via trigger na aplicação:** ao registrar uma entrada ou saída, `quantidade_atual` é atualizado via `UPDATE` na mesma transação, evitando inconsistências sem a necessidade de triggers no banco.

**BOM UTF-8 no CSV:** o caractere `﻿` (U+FEFF) é prefixado ao arquivo, garantindo que o Excel abra o arquivo sem distorção de acentos.

**Conexão MySQL por requisição:** `get_db()` usa `flask.g` para cachear a conexão dentro do ciclo de vida de cada request e `teardown_appcontext` a fecha automaticamente ao fim.

**Índices:** todas as colunas usadas em `WHERE`, `JOIN` e `ORDER BY` frequentes possuem índices declarados no DDL.
