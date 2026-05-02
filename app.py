"""
Sistema de Gerenciamento de Estoque
Flask + PyMySQL + Bootstrap 5
"""

import csv
import io
import os
from datetime import datetime
from functools import wraps

import pymysql
import pymysql.cursors
from dotenv import load_dotenv
from flask import (
    Flask, flash, g, redirect, render_template,
    request, Response, session, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-insecure-key-change-me")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# ---------------------------------------------------------------------------
# Conexão com MySQL
# ---------------------------------------------------------------------------

def get_db() -> pymysql.connections.Connection:
    """Retorna (e cacheia no contexto da requisição) uma conexão com o banco."""
    if "db" not in g:
        g.db = pymysql.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", 3306)),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "estoque_db"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql: str, args=(), one: bool = False):
    """Executa SELECT e retorna lista de dicts (ou um dict se one=True)."""
    with get_db().cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone() if one else cur.fetchall()


def execute(sql: str, args=()):
    """Executa INSERT/UPDATE/DELETE com commit automático."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, args)
        last_id = cur.lastrowid
    db.commit()
    return last_id

# ---------------------------------------------------------------------------
# Decoradores de autenticação / autorização
# ---------------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Faça login para continuar.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("nivel_acesso") != "admin":
            flash("Acesso restrito a administradores.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return login_required(decorated)

# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        user = query(
            "SELECT id, nome, senha_hash, nivel_acesso, ativo FROM usuarios WHERE email = %s",
            (email,),
            one=True,
        )

        if not user or not user["ativo"]:
            flash("Credenciais inválidas ou conta desativada.", "danger")
            return render_template("login.html")

        if not check_password_hash(user["senha_hash"], senha):
            flash("Credenciais inválidas.", "danger")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["user_nome"] = user["nome"]
        session["nivel_acesso"] = user["nivel_acesso"]
        flash(f"Bem-vindo, {user['nome']}!", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Sessão encerrada.", "info")
    return redirect(url_for("login"))

# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.route("/")
@login_required
def dashboard():
    total_produtos = query("SELECT COUNT(*) AS n FROM produtos WHERE ativo=1", one=True)["n"]
    total_categorias = query("SELECT COUNT(*) AS n FROM categorias", one=True)["n"]
    total_fornecedores = query("SELECT COUNT(*) AS n FROM fornecedores WHERE ativo=1", one=True)["n"]

    # Produtos abaixo do estoque mínimo
    criticos = query(
        """SELECT p.nome, p.quantidade_atual, p.quantidade_minima, c.nome AS categoria
           FROM produtos p
           JOIN categorias c ON c.id = p.id_categoria
           WHERE p.ativo = 1 AND p.quantidade_atual <= p.quantidade_minima
           ORDER BY p.quantidade_atual ASC
           LIMIT 10"""
    )

    # Últimas 5 movimentações (entradas + saídas)
    movimentos = query(
        """(SELECT 'Entrada' AS tipo, e.criado_em, p.nome AS produto,
                   e.quantidade, u.nome AS usuario
            FROM entradas_estoque e
            JOIN produtos p ON p.id = e.id_produto
            JOIN usuarios u ON u.id = e.id_usuario)
           UNION ALL
           (SELECT 'Saída' AS tipo, s.criado_em, p.nome AS produto,
                   s.quantidade, u.nome AS usuario
            FROM saidas_estoque s
            JOIN produtos p ON p.id = s.id_produto
            JOIN usuarios u ON u.id = s.id_usuario)
           ORDER BY criado_em DESC
           LIMIT 8"""
    )

    return render_template(
        "dashboard.html",
        total_produtos=total_produtos,
        total_categorias=total_categorias,
        total_fornecedores=total_fornecedores,
        criticos=criticos,
        movimentos=movimentos,
    )

# ---------------------------------------------------------------------------
# Produtos — CRUD
# ---------------------------------------------------------------------------

@app.route("/produtos")
@login_required
def produtos_list():
    busca = request.args.get("q", "").strip()
    cat_id = request.args.get("categoria", "")

    sql = """
        SELECT p.id, p.nome, p.sku, p.preco_custo, p.preco_venda,
               p.quantidade_atual, p.quantidade_minima, p.ativo,
               c.nome AS categoria,
               COALESCE(f.nome, '—') AS fornecedor
        FROM produtos p
        JOIN categorias c ON c.id = p.id_categoria
        LEFT JOIN fornecedores f ON f.id = p.id_fornecedor
        WHERE 1=1
    """
    args = []

    if busca:
        sql += " AND (p.nome LIKE %s OR p.sku LIKE %s)"
        args += [f"%{busca}%", f"%{busca}%"]

    if cat_id:
        sql += " AND p.id_categoria = %s"
        args.append(cat_id)

    sql += " ORDER BY p.nome"
    produtos = query(sql, args)
    categorias = query("SELECT id, nome FROM categorias ORDER BY nome")

    return render_template(
        "products/list.html",
        produtos=produtos,
        categorias=categorias,
        busca=busca,
        cat_id=cat_id,
    )


@app.route("/produtos/novo", methods=["GET", "POST"])
@login_required
def produtos_new():
    categorias = query("SELECT id, nome FROM categorias ORDER BY nome")
    fornecedores = query("SELECT id, nome FROM fornecedores WHERE ativo=1 ORDER BY nome")

    if request.method == "POST":
        dados = _extrair_produto_form(request.form)
        erro = _validar_produto(dados)
        if erro:
            flash(erro, "danger")
            return render_template("products/form.html", categorias=categorias,
                                   fornecedores=fornecedores, produto=dados)

        execute(
            """INSERT INTO produtos
               (nome, descricao, sku, preco_custo, preco_venda,
                quantidade_atual, quantidade_minima, id_categoria, id_fornecedor)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (dados["nome"], dados["descricao"], dados["sku"],
             dados["preco_custo"], dados["preco_venda"],
             dados["quantidade_atual"], dados["quantidade_minima"],
             dados["id_categoria"], dados["id_fornecedor"] or None),
        )
        flash("Produto cadastrado com sucesso!", "success")
        return redirect(url_for("produtos_list"))

    return render_template("products/form.html", categorias=categorias,
                           fornecedores=fornecedores, produto={})


@app.route("/produtos/<int:pid>/editar", methods=["GET", "POST"])
@login_required
def produtos_edit(pid: int):
    produto = query("SELECT * FROM produtos WHERE id=%s", (pid,), one=True)
    if not produto:
        flash("Produto não encontrado.", "warning")
        return redirect(url_for("produtos_list"))

    categorias = query("SELECT id, nome FROM categorias ORDER BY nome")
    fornecedores = query("SELECT id, nome FROM fornecedores WHERE ativo=1 ORDER BY nome")

    if request.method == "POST":
        dados = _extrair_produto_form(request.form)
        erro = _validar_produto(dados, pid)
        if erro:
            flash(erro, "danger")
            return render_template("products/form.html", categorias=categorias,
                                   fornecedores=fornecedores, produto=dados, pid=pid)

        execute(
            """UPDATE produtos SET
               nome=%s, descricao=%s, sku=%s, preco_custo=%s, preco_venda=%s,
               quantidade_minima=%s, id_categoria=%s, id_fornecedor=%s
               WHERE id=%s""",
            (dados["nome"], dados["descricao"], dados["sku"],
             dados["preco_custo"], dados["preco_venda"],
             dados["quantidade_minima"], dados["id_categoria"],
             dados["id_fornecedor"] or None, pid),
        )
        flash("Produto atualizado!", "success")
        return redirect(url_for("produtos_list"))

    return render_template("products/form.html", categorias=categorias,
                           fornecedores=fornecedores, produto=produto, pid=pid)


@app.route("/produtos/<int:pid>/excluir", methods=["POST"])
@login_required
def produtos_delete(pid: int):
    # Soft-delete para preservar histórico de movimentações
    execute("UPDATE produtos SET ativo=0 WHERE id=%s", (pid,))
    flash("Produto desativado.", "info")
    return redirect(url_for("produtos_list"))


def _extrair_produto_form(form):
    return {
        "nome": form.get("nome", "").strip(),
        "descricao": form.get("descricao", "").strip(),
        "sku": form.get("sku", "").strip().upper(),
        "preco_custo": form.get("preco_custo", "0").replace(",", "."),
        "preco_venda": form.get("preco_venda", "0").replace(",", "."),
        "quantidade_atual": form.get("quantidade_atual", "0"),
        "quantidade_minima": form.get("quantidade_minima", "0"),
        "id_categoria": form.get("id_categoria", ""),
        "id_fornecedor": form.get("id_fornecedor", "") or None,
    }


def _validar_produto(dados: dict, pid: int = None) -> str | None:
    if not dados["nome"]:
        return "O nome do produto é obrigatório."
    if not dados["sku"]:
        return "O SKU é obrigatório."
    if not dados["id_categoria"]:
        return "Selecione uma categoria."

    # Verifica unicidade do SKU (excluindo o próprio produto na edição)
    sql = "SELECT id FROM produtos WHERE sku=%s"
    args = [dados["sku"]]
    if pid:
        sql += " AND id != %s"
        args.append(pid)
    if query(sql, args, one=True):
        return f"SKU '{dados['sku']}' já está em uso."
    return None

# ---------------------------------------------------------------------------
# Categorias — CRUD
# ---------------------------------------------------------------------------

@app.route("/categorias")
@login_required
def categorias_list():
    cats = query(
        """SELECT c.id, c.nome, c.descricao,
                  COUNT(p.id) AS total_produtos
           FROM categorias c
           LEFT JOIN produtos p ON p.id_categoria = c.id AND p.ativo=1
           GROUP BY c.id
           ORDER BY c.nome"""
    )
    return render_template("categories/list.html", categorias=cats)


@app.route("/categorias/nova", methods=["GET", "POST"])
@login_required
def categorias_new():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        descricao = request.form.get("descricao", "").strip()
        if not nome:
            flash("Nome obrigatório.", "danger")
            return render_template("categories/form.html", categoria={})
        execute("INSERT INTO categorias (nome, descricao) VALUES (%s,%s)", (nome, descricao))
        flash("Categoria criada!", "success")
        return redirect(url_for("categorias_list"))
    return render_template("categories/form.html", categoria={})


@app.route("/categorias/<int:cid>/editar", methods=["GET", "POST"])
@login_required
def categorias_edit(cid: int):
    cat = query("SELECT * FROM categorias WHERE id=%s", (cid,), one=True)
    if not cat:
        flash("Categoria não encontrada.", "warning")
        return redirect(url_for("categorias_list"))
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        descricao = request.form.get("descricao", "").strip()
        if not nome:
            flash("Nome obrigatório.", "danger")
            return render_template("categories/form.html", categoria=cat, cid=cid)
        execute("UPDATE categorias SET nome=%s, descricao=%s WHERE id=%s",
                (nome, descricao, cid))
        flash("Categoria atualizada!", "success")
        return redirect(url_for("categorias_list"))
    return render_template("categories/form.html", categoria=cat, cid=cid)


@app.route("/categorias/<int:cid>/excluir", methods=["POST"])
@login_required
def categorias_delete(cid: int):
    tem_produto = query(
        "SELECT id FROM produtos WHERE id_categoria=%s AND ativo=1 LIMIT 1", (cid,), one=True
    )
    if tem_produto:
        flash("Não é possível excluir: há produtos ativos nesta categoria.", "danger")
        return redirect(url_for("categorias_list"))
    execute("DELETE FROM categorias WHERE id=%s", (cid,))
    flash("Categoria excluída.", "info")
    return redirect(url_for("categorias_list"))

# ---------------------------------------------------------------------------
# Fornecedores — CRUD
# ---------------------------------------------------------------------------

@app.route("/fornecedores")
@login_required
def fornecedores_list():
    fors = query(
        """SELECT f.id, f.nome, f.cnpj, f.email, f.telefone, f.ativo,
                  COUNT(p.id) AS total_produtos
           FROM fornecedores f
           LEFT JOIN produtos p ON p.id_fornecedor = f.id AND p.ativo=1
           GROUP BY f.id
           ORDER BY f.nome"""
    )
    return render_template("suppliers/list.html", fornecedores=fors)


@app.route("/fornecedores/novo", methods=["GET", "POST"])
@login_required
def fornecedores_new():
    if request.method == "POST":
        dados = _extrair_fornecedor_form(request.form)
        execute(
            """INSERT INTO fornecedores (nome, cnpj, email, telefone, endereco)
               VALUES (%s,%s,%s,%s,%s)""",
            (dados["nome"], dados["cnpj"] or None, dados["email"] or None,
             dados["telefone"] or None, dados["endereco"] or None),
        )
        flash("Fornecedor cadastrado!", "success")
        return redirect(url_for("fornecedores_list"))
    return render_template("suppliers/form.html", fornecedor={})


@app.route("/fornecedores/<int:fid>/editar", methods=["GET", "POST"])
@login_required
def fornecedores_edit(fid: int):
    forn = query("SELECT * FROM fornecedores WHERE id=%s", (fid,), one=True)
    if not forn:
        flash("Fornecedor não encontrado.", "warning")
        return redirect(url_for("fornecedores_list"))
    if request.method == "POST":
        dados = _extrair_fornecedor_form(request.form)
        execute(
            """UPDATE fornecedores
               SET nome=%s, cnpj=%s, email=%s, telefone=%s, endereco=%s
               WHERE id=%s""",
            (dados["nome"], dados["cnpj"] or None, dados["email"] or None,
             dados["telefone"] or None, dados["endereco"] or None, fid),
        )
        flash("Fornecedor atualizado!", "success")
        return redirect(url_for("fornecedores_list"))
    return render_template("suppliers/form.html", fornecedor=forn, fid=fid)


@app.route("/fornecedores/<int:fid>/excluir", methods=["POST"])
@login_required
def fornecedores_delete(fid: int):
    execute("UPDATE fornecedores SET ativo=0 WHERE id=%s", (fid,))
    flash("Fornecedor desativado.", "info")
    return redirect(url_for("fornecedores_list"))


def _extrair_fornecedor_form(form):
    return {
        "nome": form.get("nome", "").strip(),
        "cnpj": form.get("cnpj", "").strip() or None,
        "email": form.get("email", "").strip() or None,
        "telefone": form.get("telefone", "").strip() or None,
        "endereco": form.get("endereco", "").strip() or None,
    }

# ---------------------------------------------------------------------------
# Entradas de Estoque
# ---------------------------------------------------------------------------

@app.route("/estoque/entradas")
@login_required
def entradas_list():
    entradas = query(
        """SELECT e.id, e.criado_em, e.quantidade, e.preco_unitario, e.observacao,
                  p.nome AS produto, p.sku,
                  u.nome AS usuario
           FROM entradas_estoque e
           JOIN produtos p ON p.id = e.id_produto
           JOIN usuarios u ON u.id = e.id_usuario
           ORDER BY e.criado_em DESC
           LIMIT 200"""
    )
    return render_template("stock/entries.html", entradas=entradas)


@app.route("/estoque/entradas/nova", methods=["GET", "POST"])
@login_required
def entradas_new():
    produtos = query(
        "SELECT id, nome, sku, quantidade_atual FROM produtos WHERE ativo=1 ORDER BY nome"
    )

    if request.method == "POST":
        id_produto = request.form.get("id_produto")
        quantidade = request.form.get("quantidade", "0")
        preco_unitario = request.form.get("preco_unitario", "0").replace(",", ".")
        observacao = request.form.get("observacao", "").strip()

        if not id_produto or int(quantidade) <= 0:
            flash("Produto e quantidade (> 0) são obrigatórios.", "danger")
            return render_template("stock/entry_form.html", produtos=produtos)

        execute(
            "INSERT INTO entradas_estoque (id_produto, id_usuario, quantidade, preco_unitario, observacao) "
            "VALUES (%s,%s,%s,%s,%s)",
            (id_produto, session["user_id"], quantidade, preco_unitario, observacao),
        )
        # Atualiza quantidade no produto
        execute(
            "UPDATE produtos SET quantidade_atual = quantidade_atual + %s WHERE id=%s",
            (quantidade, id_produto),
        )
        flash("Entrada registrada com sucesso!", "success")
        return redirect(url_for("entradas_list"))

    return render_template("stock/entry_form.html", produtos=produtos)

# ---------------------------------------------------------------------------
# Saídas de Estoque
# ---------------------------------------------------------------------------

@app.route("/estoque/saidas")
@login_required
def saidas_list():
    saidas = query(
        """SELECT s.id, s.criado_em, s.quantidade, s.preco_unitario, s.motivo, s.observacao,
                  p.nome AS produto, p.sku,
                  u.nome AS usuario
           FROM saidas_estoque s
           JOIN produtos p ON p.id = s.id_produto
           JOIN usuarios u ON u.id = s.id_usuario
           ORDER BY s.criado_em DESC
           LIMIT 200"""
    )
    return render_template("stock/exits.html", saidas=saidas)


@app.route("/estoque/saidas/nova", methods=["GET", "POST"])
@login_required
def saidas_new():
    produtos = query(
        "SELECT id, nome, sku, quantidade_atual FROM produtos WHERE ativo=1 ORDER BY nome"
    )

    if request.method == "POST":
        id_produto = request.form.get("id_produto")
        quantidade = int(request.form.get("quantidade", "0"))
        preco_unitario = request.form.get("preco_unitario", "0").replace(",", ".")
        motivo = request.form.get("motivo", "venda")
        observacao = request.form.get("observacao", "").strip()

        if not id_produto or quantidade <= 0:
            flash("Produto e quantidade (> 0) são obrigatórios.", "danger")
            return render_template("stock/exit_form.html", produtos=produtos)

        # Verifica estoque disponível
        prod = query("SELECT quantidade_atual FROM produtos WHERE id=%s", (id_produto,), one=True)
        if prod["quantidade_atual"] < quantidade:
            flash(f"Estoque insuficiente. Disponível: {prod['quantidade_atual']} unidades.", "danger")
            return render_template("stock/exit_form.html", produtos=produtos)

        execute(
            "INSERT INTO saidas_estoque (id_produto, id_usuario, quantidade, preco_unitario, motivo, observacao) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (id_produto, session["user_id"], quantidade, preco_unitario, motivo, observacao),
        )
        execute(
            "UPDATE produtos SET quantidade_atual = quantidade_atual - %s WHERE id=%s",
            (quantidade, id_produto),
        )
        flash("Saída registrada com sucesso!", "success")
        return redirect(url_for("saidas_list"))

    return render_template("stock/exit_form.html", produtos=produtos)

# ---------------------------------------------------------------------------
# Relatório — Exportação CSV
# ---------------------------------------------------------------------------

@app.route("/relatorios/exportar-csv")
@login_required
def exportar_csv():
    produtos = query(
        """SELECT p.nome, p.sku,
                  c.nome AS categoria,
                  COALESCE(f.nome, '') AS fornecedor,
                  p.quantidade_atual, p.quantidade_minima,
                  p.preco_custo, p.preco_venda,
                  CASE WHEN p.ativo=1 THEN 'Ativo' ELSE 'Inativo' END AS status,
                  p.atualizado_em
           FROM produtos p
           JOIN categorias c ON c.id = p.id_categoria
           LEFT JOIN fornecedores f ON f.id = p.id_fornecedor
           ORDER BY c.nome, p.nome"""
    )

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_ALL)

    writer.writerow([
        "Nome", "SKU", "Categoria", "Fornecedor",
        "Qtd Atual", "Qtd Mínima", "Preço Custo (R$)", "Preço Venda (R$)",
        "Status", "Última Atualização",
    ])

    for p in produtos:
        writer.writerow([
            p["nome"], p["sku"], p["categoria"], p["fornecedor"],
            p["quantidade_atual"], p["quantidade_minima"],
            str(p["preco_custo"]).replace(".", ","),
            str(p["preco_venda"]).replace(".", ","),
            p["status"],
            p["atualizado_em"].strftime("%d/%m/%Y %H:%M") if p["atualizado_em"] else "",
        ])

    output.seek(0)
    filename = f"estoque_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        "﻿" + output.getvalue(),  # BOM UTF-8 para compatibilidade com Excel
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

# ---------------------------------------------------------------------------
# Usuários (apenas admin)
# ---------------------------------------------------------------------------

@app.route("/usuarios")
@admin_required
def usuarios_list():
    users = query("SELECT id, nome, email, nivel_acesso, ativo, criado_em FROM usuarios ORDER BY nome")
    return render_template("users/list.html", usuarios=users)


@app.route("/usuarios/novo", methods=["GET", "POST"])
@admin_required
def usuarios_new():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        nivel = request.form.get("nivel_acesso", "operador")

        if not nome or not email or not senha:
            flash("Todos os campos são obrigatórios.", "danger")
            return render_template("users/form.html", usuario={})

        if query("SELECT id FROM usuarios WHERE email=%s", (email,), one=True):
            flash("E-mail já cadastrado.", "danger")
            return render_template("users/form.html", usuario={})

        execute(
            "INSERT INTO usuarios (nome, email, senha_hash, nivel_acesso) VALUES (%s,%s,%s,%s)",
            (nome, email, generate_password_hash(senha), nivel),
        )
        flash("Usuário criado!", "success")
        return redirect(url_for("usuarios_list"))
    return render_template("users/form.html", usuario={})


@app.route("/usuarios/<int:uid>/toggle", methods=["POST"])
@admin_required
def usuarios_toggle(uid: int):
    if uid == session["user_id"]:
        flash("Você não pode desativar a própria conta.", "warning")
        return redirect(url_for("usuarios_list"))
    execute("UPDATE usuarios SET ativo = NOT ativo WHERE id=%s", (uid,))
    flash("Status do usuário atualizado.", "info")
    return redirect(url_for("usuarios_list"))

# ---------------------------------------------------------------------------
# Context processor — injeta dados globais nos templates
# ---------------------------------------------------------------------------

@app.context_processor
def inject_globals():
    return {
        "current_user": {
            "id": session.get("user_id"),
            "nome": session.get("user_nome"),
            "nivel": session.get("nivel_acesso"),
        },
        "now": datetime.now(),
    }


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
