# =========================================
# IMPORTAÇÕES
# =========================================

# importa flask
from flask import Flask

# importa rotas cliente
from routes.cliente_routes import cliente_bp

# importa rotas admin
from routes.admin_routes import admin_bp


# =========================================
# CRIA APP FLASK
# =========================================

app = Flask(__name__)

#chave da sessão
app.secret_key = 'aerogames123'


# =========================================
# REGISTRA ROTAS
# =========================================

# registra rotas cliente
app.register_blueprint(cliente_bp)

# registra rotas admin
app.register_blueprint(admin_bp)


# =========================================
# INICIA SERVIDOR
# =========================================

if __name__ == '__main__':

    app.run(debug=True)