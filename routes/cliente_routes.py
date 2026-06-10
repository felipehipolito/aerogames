# =========================================
# IMPORTAÇÕES
# =========================================

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    session,
    url_for
)

from database.banco import conectar_banco


# =========================================
# BLUEPRINT
# =========================================

cliente_bp = Blueprint(
    'cliente',
    __name__
)

# =========================================
# LOGIN + CADASTRO
# =========================================

@cliente_bp.route('/', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        acao = request.form.get('acao')


        # =========================================
        # LOGIN
        # =========================================

        if acao == 'login':

            email = request.form.get('email')
            senha = request.form.get('senha')

            conn = conectar_banco()
            cursor = conn.cursor()

            cursor.execute(
                '''
                SELECT *
                FROM CLIENTE
                WHERE email = ?
                AND senha = ?
                ''',
                (
                    email,
                    senha
                )
            )

            cliente = cursor.fetchone()
            conn.close()

            # erro login
            if cliente is None:
                return render_template(
                    'cliente/login.html',
                    erro='Email ou senha incorretos'
                )
            
            # Salva o id do usuário logado na sessão comum
            session['id_cliente'] = cliente['id_cliente']

            # =========================================================
            # VERIFICAÇÃO DE EXCLUSIVIDADE: ADMIN VS CLIENTE COMUM
            # =========================================================
            # Mude o email abaixo para o email que você deseja usar como Admin do sistema
            if cliente['email'] == 'admin@aerogames.com':
                session['is_admin'] = True
                return redirect('/dashboard')  # Admin vai direto para o painel de controle
            else:
                session['is_admin'] = False    # Cliente comum não tem acesso admin
                return redirect('/index')       # Cliente comum vai para a loja

        # =========================================
        # CADASTRO
        # =========================================

        elif acao == 'cadastro':

            nome = request.form.get('nome')

            email = request.form.get('email')

            senha = request.form.get('senha')

            conn = conectar_banco()

            cursor = conn.cursor()

            # verifica email existente
            cursor.execute(
                '''
                SELECT *
                FROM CLIENTE
                WHERE email = ?
                ''',
                (email,)
            )

            email_existente = cursor.fetchone()

            # email já existe
            if email_existente is not None:

                conn.close()

                return render_template(
                    'cliente/login.html',
                    erro='Esse email já está cadastrado'
                )

            # cadastra cliente
            cursor.execute(
                '''
                INSERT INTO CLIENTE
                (
                    nome,
                    email,
                    senha
                )
                VALUES (?, ?, ?)
                ''',
                (
                    nome,
                    email,
                    senha
                )
            )

            conn.commit()

            conn.close()

            return render_template(
                'cliente/login.html',
                sucesso='Conta criada com sucesso'
            )


    return render_template(
        'cliente/login.html'
    )


# =========================================
# INDEX
# =========================================
@cliente_bp.route('/index')
def index():
    conn = conectar_banco()
    cursor = conn.cursor()

    # 1. Busca todas as categorias reais para o menu
    cursor.execute(
        '''
        SELECT *
        FROM CATEGORIA
        ORDER BY nome_categoria
        '''
    )
    categorias = cursor.fetchall()

    # 2. Busca todos os jogos trazendo o nome da categoria junto (LEFT JOIN)
    # Isso resolve o sumiço do {{ jogo['nome_categoria'] }} no card!
    cursor.execute(
        '''
        SELECT
            JOGO.*,
            CATEGORIA.nome_categoria
        FROM JOGO
        LEFT JOIN CATEGORIA
        ON JOGO.id_categoria = CATEGORIA.id_categoria
        '''
    )
    jogos = cursor.fetchall()
    conn.close()

    # 3. Renderiza enviando TODAS as variáveis que o seu index.html exige
    return render_template(
        'cliente/index.html',
        categorias=categorias,
        jogos=jogos,
        categoria_ativa=None,  # Evita o erro no {% if categoria_ativa %}
        pesquisa=None          # Evita o erro no campo de busca
    )

# =========================================
# PAGAMENTO
# =========================================

@cliente_bp.route('/pagamento')
def pagamento():

    return render_template(
        'cliente/pagamento.html'
    )
# =========================================
# HOME
# =========================================

@cliente_bp.route('/home')
def home():

    conn = conectar_banco()
    cursor = conn.cursor()

    # pega categoria da URL
    id_categoria = request.args.get('categoria')

    # pesquisa jogos
    pesquisa = request.args.get('pesquisa')

    # busca categorias
    cursor.execute('SELECT * FROM CATEGORIA')
    categorias = cursor.fetchall()

    # busca jogos
    if id_categoria and pesquisa:

        cursor.execute(
            '''
            SELECT
                JOGO.*,
                CATEGORIA.nome_categoria

            FROM JOGO

            LEFT JOIN CATEGORIA
            ON JOGO.id_categoria = CATEGORIA.id_categoria

            WHERE JOGO.id_categoria = ?
            AND JOGO.titulo LIKE ?
            ''',
            (
                id_categoria,
                f'%{pesquisa}%'
            )
        )

    elif id_categoria:

        cursor.execute(
            '''
            SELECT
                JOGO.*,
                CATEGORIA.nome_categoria

            FROM JOGO

            LEFT JOIN CATEGORIA
            ON JOGO.id_categoria = CATEGORIA.id_categoria

            WHERE JOGO.id_categoria = ?
            ''',
            (
                id_categoria,
            )
        )

    elif pesquisa:

        cursor.execute(
            '''
            SELECT
                JOGO.*,
                CATEGORIA.nome_categoria

            FROM JOGO

            LEFT JOIN CATEGORIA
            ON JOGO.id_categoria = CATEGORIA.id_categoria

            WHERE JOGO.titulo LIKE ?
            ''',
            (
                f'%{pesquisa}%',
            )
        )

    else:

        cursor.execute(
            '''
            SELECT
                JOGO.*,
                CATEGORIA.nome_categoria

            FROM JOGO

            LEFT JOIN CATEGORIA
            ON JOGO.id_categoria = CATEGORIA.id_categoria
            '''
        )

    jogos = cursor.fetchall()

    conn.close()

    return render_template(
        'cliente/index.html',
        jogos=jogos,
        categorias=categorias,
        categoria_ativa=id_categoria,
        pesquisa=pesquisa
)


    # =========================================
    # ADICIONAR AO CARRINHO
    # =========================================

@cliente_bp.route('/adicionar-carrinho/<int:id_jogo>')
def adicionar_carrinho(id_jogo):

        # se carrinho não existir
        if 'carrinho' not in session:
            session['carrinho'] = []


        # adiciona jogo
        session['carrinho'].append(id_jogo)


        # atualiza sessão
        session.modified = True


        # volta pro site
        return redirect('/carrinho')

# =========================================
# CARRINHO
# =========================================

@cliente_bp.route('/carrinho')
def carrinho():

    # pega carrinho
    carrinho = session.get(
        'carrinho',
        []
    )


    # conecta banco
    conn = conectar_banco()

    cursor = conn.cursor()


    jogos = []


    # total
    total = 0


    # busca jogos
    for id_jogo in carrinho:

        cursor.execute(
            '''
            SELECT *
            FROM JOGO
            WHERE id_jogo = ?
            ''',
            (
                id_jogo,
            )
        )

        jogo = cursor.fetchone()


        if jogo:

            jogos.append(jogo)

            total += jogo['preco']


    conn.close()


    return render_template(
        'cliente/carrinho.html',
        jogos=jogos,
        total=total
    )

# =========================================
# REMOVER DO CARRINHO
# =========================================

@cliente_bp.route('/remover-carrinho/<int:id_jogo>')
def remover_carrinho(id_jogo):

    # pega carrinho
    carrinho = session.get(
        'carrinho',
        []
    )


    # remove item
    if id_jogo in carrinho:
        carrinho.remove(id_jogo)

    # salva sessão
    session['carrinho'] = carrinho
    session.modified = True

    # volta carrinho
    return redirect('/carrinho')

# =========================================
# CHECKOUT
# =========================================

@cliente_bp.route('/checkout')
def checkout():

    carrinho = session.get('carrinho', [])

    if not carrinho:
        return redirect('/carrinho')

    id_cliente = session.get('id_cliente')

    conn = conectar_banco()
    cursor = conn.cursor()

    valor_total = 0

    # calcula total
    for id_jogo in carrinho:

        cursor.execute(
            '''
            SELECT preco
            FROM JOGO
            WHERE id_jogo = ?
            ''',
            (id_jogo,)
        )

        jogo = cursor.fetchone()

        valor_total += jogo['preco']

    # cria pedido
    cursor.execute(
        '''
        INSERT INTO PEDIDO
        (
            data_pedido,
            valor_total,
            id_cliente
        )
        VALUES
        (
            DATE('now'),
            ?,
            ?
        )
        ''',
        (
            valor_total,
            id_cliente
        )
    )

    id_pedido = cursor.lastrowid

    # cria itens e reduz estoque
    for id_jogo in carrinho:

        cursor.execute(
            '''
            SELECT *
            FROM JOGO
            WHERE id_jogo = ?
            ''',
            (id_jogo,)
        )

        jogo = cursor.fetchone()

        cursor.execute(
            '''
            INSERT INTO ITEM_PEDIDO
            (
                quantidade,
                preco_unitario,
                id_pedido,
                id_jogo
            )
            VALUES
            (
                1,
                ?,
                ?,
                ?
            )
            ''',
            (
                jogo['preco'],
                id_pedido,
                id_jogo
            )
        )

        cursor.execute(
            '''
            UPDATE JOGO
            SET estoque = estoque - 1
            WHERE id_jogo = ?
            ''',
            (id_jogo,)
        )

    conn.commit()
    conn.close()

    session['carrinho'] = []
    session.modified = True

    return render_template(
        'cliente/checkout.html'
    )

# =========================================
# PERFIL
# =========================================

@cliente_bp.route('/perfil')
def perfil():
    # O url_for descobre o endereço do seu login sozinho, sem risco de dar Not Found
    if 'id_cliente' not in session:
        return redirect(url_for('cliente.login'))
        
    conn = conectar_banco()
    cursor = conn.cursor()
    
    # Adicionado 'senha' na busca
    cursor.execute('SELECT nome, email, senha FROM CLIENTE WHERE id_cliente = ?', (session['id_cliente'],))
    cliente = cursor.fetchone()
    conn.close()
    
    if not cliente:
        return redirect(url_for('cliente.login'))
        
    return render_template('cliente/perfil.html', cliente=cliente)

# =========================================
# EDITAR DADOS DO PERFIL
# =========================================

@cliente_bp.route('/perfil/editar', methods=['POST'])
def editar_perfil():
    if 'id_cliente' not in session:
        return 'Sessão expirada. Faça login novamente.', 401
        
    nome = request.form.get('nome')
    email = request.form.get('email')
    senha = request.form.get('senha')
    
    if not nome or not email or not senha:
        return 'Campos inválidos.', 400
        
    try:
        conn = conectar_banco()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE CLIENTE 
            SET nome = ?, email = ?, senha = ? 
            WHERE id_cliente = ?
        ''', (nome, email, senha, session['id_cliente']))
        
        conn.commit()
        conn.close()
        return 'Sucesso', 200
    except Exception as e:
        return f'Erro no banco: {str(e)}', 500
    
# Certifique-se de que NÃO HÁ espaços antes do @ e do def
@cliente_bp.route('/logout')
def logout():
    session.clear()
    return redirect('/home')