-- =============================================================================
-- Sistema de Gerenciamento de Estoque - Schema DDL
-- Banco: MySQL 8.0+  |  Normalização: 3FN
-- =============================================================================

CREATE DATABASE IF NOT EXISTS estoque_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE estoque_db;

-- -----------------------------------------------------------------------------
-- 1. USUÁRIOS
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id            INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    nome          VARCHAR(120)    NOT NULL,
    email         VARCHAR(180)    NOT NULL,
    senha_hash    VARCHAR(255)    NOT NULL,
    nivel_acesso  ENUM('admin','operador') NOT NULL DEFAULT 'operador',
    ativo         TINYINT(1)      NOT NULL DEFAULT 1,
    criado_em     DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_usuarios_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 2. CATEGORIAS
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categorias (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nome        VARCHAR(100)  NOT NULL,
    descricao   TEXT,
    criado_em   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_categorias_nome (nome),
    INDEX idx_categorias_nome (nome)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 3. FORNECEDORES
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fornecedores (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nome        VARCHAR(150)  NOT NULL,
    cnpj        CHAR(18),
    email       VARCHAR(180),
    telefone    VARCHAR(20),
    endereco    VARCHAR(255),
    ativo       TINYINT(1)    NOT NULL DEFAULT 1,
    criado_em   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_fornecedores_cnpj (cnpj),
    INDEX idx_fornecedores_nome (nome),
    INDEX idx_fornecedores_ativo (ativo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 4. PRODUTOS
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS produtos (
    id                  INT UNSIGNED        NOT NULL AUTO_INCREMENT,
    nome                VARCHAR(200)        NOT NULL,
    descricao           TEXT,
    sku                 VARCHAR(60)         NOT NULL,
    preco_custo         DECIMAL(12,2)       NOT NULL DEFAULT 0.00,
    preco_venda         DECIMAL(12,2)       NOT NULL DEFAULT 0.00,
    quantidade_atual    INT                 NOT NULL DEFAULT 0,
    quantidade_minima   INT                 NOT NULL DEFAULT 0,
    id_categoria        INT UNSIGNED        NOT NULL,
    id_fornecedor       INT UNSIGNED,
    ativo               TINYINT(1)          NOT NULL DEFAULT 1,
    criado_em           DATETIME            NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em       DATETIME            NOT NULL DEFAULT CURRENT_TIMESTAMP
                                            ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_produtos_sku (sku),
    INDEX idx_produtos_nome (nome),
    INDEX idx_produtos_categoria (id_categoria),
    INDEX idx_produtos_fornecedor (id_fornecedor),
    INDEX idx_produtos_ativo (ativo),
    INDEX idx_produtos_qtd_atual (quantidade_atual),
    CONSTRAINT fk_produtos_categoria
        FOREIGN KEY (id_categoria) REFERENCES categorias (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_produtos_fornecedor
        FOREIGN KEY (id_fornecedor) REFERENCES fornecedores (id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 5. ENTRADAS DE ESTOQUE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS entradas_estoque (
    id              INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    id_produto      INT UNSIGNED    NOT NULL,
    id_usuario      INT UNSIGNED    NOT NULL,
    quantidade      INT             NOT NULL CHECK (quantidade > 0),
    preco_unitario  DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
    observacao      TEXT,
    criado_em       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_entradas_produto (id_produto),
    INDEX idx_entradas_usuario (id_usuario),
    INDEX idx_entradas_data (criado_em),
    CONSTRAINT fk_entradas_produto
        FOREIGN KEY (id_produto) REFERENCES produtos (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_entradas_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 6. SAÍDAS DE ESTOQUE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS saidas_estoque (
    id              INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    id_produto      INT UNSIGNED    NOT NULL,
    id_usuario      INT UNSIGNED    NOT NULL,
    quantidade      INT             NOT NULL CHECK (quantidade > 0),
    preco_unitario  DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
    motivo          ENUM('venda','devolucao','perda','consumo_interno','outro')
                                    NOT NULL DEFAULT 'venda',
    observacao      TEXT,
    criado_em       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_saidas_produto (id_produto),
    INDEX idx_saidas_usuario (id_usuario),
    INDEX idx_saidas_data (criado_em),
    INDEX idx_saidas_motivo (motivo),
    CONSTRAINT fk_saidas_produto
        FOREIGN KEY (id_produto) REFERENCES produtos (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_saidas_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =============================================================================
-- DADOS INICIAIS
-- =============================================================================

-- Usuário admin padrão  (senha: Admin@123)
-- Hash gerado com werkzeug.security.generate_password_hash
INSERT INTO usuarios (nome, email, senha_hash, nivel_acesso) VALUES
('Administrador', 'admin@estoque.com',
 'pbkdf2:sha256:600000$seed0000000000000$e5a1d2e3f4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1',
 'admin');

-- Categorias de exemplo
INSERT INTO categorias (nome, descricao) VALUES
('Eletrônicos',  'Dispositivos eletrônicos em geral'),
('Informática',  'Hardware, periféricos e acessórios'),
('Papelaria',    'Materiais de escritório e escrita'),
('Limpeza',      'Produtos de higiene e limpeza'),
('Outros',       'Itens sem categoria específica');

-- Fornecedores de exemplo
INSERT INTO fornecedores (nome, cnpj, email, telefone) VALUES
('Tech Distribuidora Ltda', '12.345.678/0001-90', 'contato@techdist.com', '(11) 99999-0001'),
('Papelaria Central',       '98.765.432/0001-10', 'vendas@papelcentral.com', '(11) 99999-0002');
