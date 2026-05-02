# 📦 SGE — Sistema de Gerenciamento de Estoque

Aplicação web para controle de inventário, movimentações e relatórios.

**Stack:** Python · Flask · MySQL · Bootstrap 5

---

## ✨ Funcionalidades

- **Produtos** — cadastro, edição, busca por nome/SKU e filtro por categoria
- **Entradas e Saídas** — movimentações com atualização automática do estoque
- **Categorias e Fornecedores** — cadastros auxiliares completos
- **Dashboard** — KPIs em tempo real e alertas de estoque crítico
- **Exportação CSV** — relatório do estoque compatível com Excel
- **Autenticação** — login por sessão com níveis admin e operador

---

## 🚀 Como rodar

### Pré-requisitos
- Python 3.11+
- MySQL 8.0+ (XAMPP funciona)

### Passo a passo

**1. Clone e instale as dependências**
```bash
git clone https://github.com/marciomateus152/Sistema-de-Gerenciamento-de-Estoque.git
cd Sistema-de-Gerenciamento-de-Estoque
pip install -r requirements.txt
```

**2. Crie o banco de dados**
```bash
mysql -u root -p < schema.sql
```
> No XAMPP, importe o `schema.sql` pelo phpMyAdmin.

**3. Configure o `.env`**
```bash
cp .env.example .env
```
Edite o `.env` com suas credenciais:
```env
FLASK_SECRET_KEY=sua-chave-secreta
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=
DB_NAME=estoque_db
```

**4. Inicie a aplicação**
```bash
python app.py
```

Acesse **http://localhost:5000**

| Campo | Valor |
|---|---|
| E-mail | `admin@estoque.com` |
| Senha | `Admin@123` |

---

## 🗄️ Banco de Dados

6 tabelas normalizadas em 3FN:

```mermaid
erDiagram
    USUARIOS      ||--o{ ENTRADAS_ESTOQUE : registra
    USUARIOS      ||--o{ SAIDAS_ESTOQUE   : registra
    CATEGORIAS    ||--o{ PRODUTOS         : classifica
    FORNECEDORES  ||--o{ PRODUTOS         : abastece
    PRODUTOS      ||--o{ ENTRADAS_ESTOQUE : recebe
    PRODUTOS      ||--o{ SAIDAS_ESTOQUE   : consome
```

---

## 🗂️ Estrutura

```
├── app.py              # Rotas e lógica de negócio
├── schema.sql          # DDL do banco de dados
├── requirements.txt
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── products/
    ├── categories/
    ├── suppliers/
    ├── stock/
    └── users/
```

---

## 🔗 Rotas principais

| Rota | Descrição |
|---|---|
| `GET /` | Dashboard |
| `GET/POST /produtos` | Listagem e filtros |
| `GET/POST /estoque/entradas/nova` | Registrar entrada |
| `GET/POST /estoque/saidas/nova` | Registrar saída |
| `GET /relatorios/exportar-csv` | Download do CSV |
