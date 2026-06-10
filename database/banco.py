# =========================================
# IMPORTAÇÕES
# =========================================

import sqlite3
import os


# =========================================
# CONEXÃO BANCO
# =========================================

def conectar_banco():

    # pasta atual database
    BASE_DIR = os.path.dirname(__file__)

    # caminho banco correto
    caminho_banco = os.path.join(
        BASE_DIR,
        'aerogames.db'
    )

    # conecta banco
    conn = sqlite3.connect(
        caminho_banco,
        timeout=10
    )

    # permite acessar colunas pelo nome
    conn.row_factory = sqlite3.Row

    return conn