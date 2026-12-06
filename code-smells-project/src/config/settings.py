"""Configuração central: única camada que lê variáveis de ambiente."""
import os
import secrets


def _env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes")


class Settings:
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _env_bool("FLASK_DEBUG", False)
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    # Rotas administrativas (reset do banco) ficam desligadas por padrão.
    ENABLE_ADMIN_ENDPOINTS = _env_bool("ENABLE_ADMIN_ENDPOINTS", False)

    VERSAO = "1.0.0"

    # Regras de negócio
    CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
    STATUS_PEDIDO_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
    TIPO_USUARIO_PADRAO = "cliente"
    NOME_PRODUTO_MIN = 2
    NOME_PRODUTO_MAX = 200
    # (faturamento mínimo, percentual de desconto), da maior faixa para a menor
    FAIXAS_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))
