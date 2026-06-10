# =========================================
# IMPORTAÇÕES
# =========================================

# flask
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    session,
    url_for,
    make_response  # Adicionado corretamente aqui no topo
)

# banco
from database.banco import conectar_banco

# =========================================
# BLUEPRINT ADMIN
# =========================================

# blueprint admin
admin_bp = Blueprint(
    'admin',
    __name__
)

# =========================================
# BLOQUEIO DE SEGURANÇA (ADMIN EXCLUSIVO)
# =========================================
@admin_bp.before_request
def verificar_admin():
    # Se for a rota de logout, deixa passar sem barrar para evitar loop
    if request.endpoint == 'admin.logout':
        return
        
    if not session.get('is_admin'):
        return redirect('/')

@admin_bp.after_request
def limpar_cache(response):
    # Destrói agressivamente qualquer tentativa do navegador de lembrar dessa página
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# =========================================
# DASHBOARD
# =========================================

@admin_bp.route('/dashboard')
def dashboard():

    # conecta banco
    conn = conectar_banco()

    # cursor
    cursor = conn.cursor()


    # total pedidos
    cursor.execute(
        '''
        SELECT COUNT(*)
        FROM PEDIDO
        '''
    )

    total_pedidos = cursor.fetchone()[0]


    # faturamento
    cursor.execute(
        '''
        SELECT SUM(valor_total)
        FROM PEDIDO
        '''
    )

    faturamento = cursor.fetchone()[0] or 0


    # jogos vendidos
    cursor.execute(
        '''
        SELECT SUM(quantidade)
        FROM ITEM_PEDIDO
        '''
    )

    jogos_vendidos = cursor.fetchone()[0] or 0


    # =========================================
    # TOTAL JOGOS
    # =========================================

    cursor.execute(
        '''
        SELECT COUNT(*)
        FROM JOGO
        '''
    )

    total_jogos = cursor.fetchone()[0]


    # =========================================
    # TOTAL CLIENTES
    # =========================================

    cursor.execute(
        '''
        SELECT COUNT(*)
        FROM CLIENTE
        '''
    )

    total_clientes = cursor.fetchone()[0]

    # =========================================
    # JOGO MAIS VENDIDO
    # =========================================

    cursor.execute(
        '''
        SELECT
            JOGO.titulo,
            SUM(ITEM_PEDIDO.quantidade) AS total_vendas

        FROM ITEM_PEDIDO

        INNER JOIN JOGO
            ON ITEM_PEDIDO.id_jogo = JOGO.id_jogo

        GROUP BY JOGO.id_jogo

        ORDER BY total_vendas DESC

        LIMIT 1
        '''
    )

    jogo_mais_vendido = cursor.fetchone()

    # =========================================
    # BUSCA CATEGORIAS
    # =========================================

    cursor.execute(
        '''
        SELECT *
        FROM CATEGORIA
        '''
    )

    categorias = cursor.fetchall()


    # =========================================
    # BUSCA JOGOS
    # =========================================

    cursor.execute('''
    SELECT
        JOGO.*,
        CATEGORIA.nome_categoria
    FROM JOGO
    LEFT JOIN CATEGORIA
    ON JOGO.id_categoria = CATEGORIA.id_categoria
''')

    jogos = cursor.fetchall()


    # =========================================
    # BUSCA CLIENTES
    # =========================================

    cursor.execute(
        '''
        SELECT *
        FROM CLIENTE
        '''
    )

    clientes = cursor.fetchall()

    # =========================================
    # BUSCA PEDIDOS
    # =========================================

    cursor.execute(
        '''
        SELECT
            C.nome,
            P.data_pedido,
            P.valor_total,

            (
                SELECT GROUP_CONCAT(
                    CASE
                        WHEN total_qtd > 1
                        THEN J.titulo || ' (' || total_qtd || 'x)'
                        ELSE J.titulo
                    END,
                    ', '
                )

                FROM (

                    SELECT
                        IP2.id_jogo,
                        SUM(IP2.quantidade) AS total_qtd

                    FROM ITEM_PEDIDO IP2

                    WHERE IP2.id_pedido = P.id_pedido

                    GROUP BY IP2.id_jogo

                ) AGRUPADO

                INNER JOIN JOGO J
                    ON AGRUPADO.id_jogo = J.id_jogo

            ) AS jogos

        FROM PEDIDO P

        INNER JOIN CLIENTE C
            ON P.id_cliente = C.id_cliente

        ORDER BY P.data_pedido DESC
        '''
    )

    pedidos = cursor.fetchall()




    # fecha banco
    conn.close()


    # abre dashboard
    return render_template(
        'admin/dashboard.html',
        categorias=categorias,
        clientes=clientes,
        jogos=jogos,
        pedidos=pedidos,
        total_pedidos=total_pedidos,
        faturamento=faturamento,
        jogos_vendidos=jogos_vendidos,
        total_clientes=total_clientes,
        jogo_mais_vendido=jogo_mais_vendido
    )
 

# =========================================
# ADICIONAR JOGO
# =========================================

@admin_bp.route(
    '/adicionar-jogo',
    methods=['GET', 'POST']
)
def adicionar_jogo():

    # =========================================
    # SE FORMULÁRIO ENVIADO
    # =========================================

    if request.method == 'POST':

        # pega dados
        titulo = request.form.get(
            'titulo'
        )

        descricao = request.form.get(
            'descricao'
        )

        preco = request.form.get(
            'preco'
        )

        # pega estoque
        estoque = request.form.get(
            'estoque'
        )

        imagem = request.form.get(
            'imagem'
        )

        id_categoria = request.form.get(
            'id_categoria'
        )


        # conecta banco
        conn = conectar_banco()

        # cursor
        cursor = conn.cursor()

        # adiciona jogo
        cursor.execute(
            '''
            INSERT INTO JOGO
            (
                titulo,
                descricao,
                preco,
                imagem,
                estoque,
                id_categoria
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ''',
            (
                titulo,
                descricao,
                preco,
                imagem,
                estoque,
                id_categoria
            )
        )


        # salva banco
        conn.commit()

        # fecha banco
        conn.close()


        # volta dashboard
        return redirect(
            '/dashboard'
        )


    # =========================================
    # BUSCA CATEGORIAS
    # =========================================

    conn = conectar_banco()

    cursor = conn.cursor()


    cursor.execute(
        '''
        SELECT *
        FROM CATEGORIA
        ORDER BY nome_categoria
        '''
    )

    categorias = cursor.fetchall()


    conn.close()


    # abre html
    return render_template(

        'admin/adicionar_jogo.html',

        categorias=categorias
    )


# =========================================
# ADICIONAR CATEGORIA
# =========================================

@admin_bp.route(
    '/adicionar-categoria',
    methods=['GET', 'POST']
)
def adicionar_categoria():

    # formulário enviado
    if request.method == 'POST':

        # pega nome categoria
        nome_categoria = request.form.get(
            'nome_categoria'
        )


        # conecta banco
        conn = conectar_banco()

        cursor = conn.cursor()


        # verifica duplicada
        cursor.execute(
            '''
            SELECT *
            FROM CATEGORIA
            WHERE nome_categoria = ?
            ''',
            (
                nome_categoria,
            )
        )

        categoria_existente = cursor.fetchone()


        # já existe
        if categoria_existente:

            conn.close()

            return redirect(
                '/dashboard'
            )


        # adiciona categoria
        cursor.execute(
            '''
            INSERT INTO CATEGORIA
            (
                nome_categoria
            )
            VALUES (?)
            ''',
            (
                nome_categoria,
            )
        )


        # salva
        conn.commit()

        conn.close()


        # volta dashboard
        return redirect(
            '/dashboard'
        )


    # abre html
    return render_template(
        'admin/adicionar_categoria.html'
    )


# =========================================
# EXCLUIR CATEGORIA
# =========================================

@admin_bp.route(
    '/excluir-categoria/<int:id_categoria>'
)
def excluir_categoria(id_categoria):

    # conecta banco
    conn = conectar_banco()

    cursor = conn.cursor()


    # exclui categoria
    cursor.execute(
        '''
        DELETE FROM CATEGORIA
        WHERE id_categoria = ?
        ''',
        (
            id_categoria,
        )
    )


    # salva alterações
    conn.commit()

    conn.close()


    # volta dashboard
    return redirect(
        '/dashboard'
    )


# =========================================
# EDITAR CATEGORIA
# =========================================

@admin_bp.route(
    '/editar-categoria/<int:id_categoria>',
    methods=['GET', 'POST']
)
def editar_categoria(id_categoria):

    # conecta banco
    conn = conectar_banco()

    cursor = conn.cursor()


    # =========================================
    # SALVAR ALTERAÇÃO
    # =========================================

    if request.method == 'POST':

        # novo nome
        nome_categoria = request.form.get(
            'nome_categoria'
        )


        # atualiza categoria
        cursor.execute(
            '''
            UPDATE CATEGORIA
            SET nome_categoria = ?
            WHERE id_categoria = ?
            ''',
            (
                nome_categoria,
                id_categoria
            )
        )


        # salva alterações
        conn.commit()

        conn.close()


        # volta dashboard
        return redirect(
            '/dashboard'
        )


    # =========================================
    # BUSCA CATEGORIA
    # =========================================

    cursor.execute(
        '''
        SELECT *
        FROM CATEGORIA
        WHERE id_categoria = ?
        ''',
        (
            id_categoria,
        )
    )

    categoria = cursor.fetchone()


    conn.close()


    # abre html
    return render_template(

        'admin/editar_categoria.html',

        categoria=categoria
    )

# =========================================
# EXCLUIR JOGO
# =========================================

@admin_bp.route(
    '/excluir-jogo/<int:id_jogo>'
)
def excluir_jogo(id_jogo):

    # conecta banco
    conn = conectar_banco()

    cursor = conn.cursor()


    # exclui jogo
    cursor.execute(
        '''
        DELETE FROM JOGO
        WHERE id_jogo = ?
        ''',
        (
            id_jogo,
        )
    )


    # salva
    conn.commit()

    conn.close()


    # volta dashboard
    return redirect(
        '/dashboard'
    )

# =========================================
# EXCLUIR CLIENTE
# =========================================

@admin_bp.route(
    '/excluir-cliente/<int:id_cliente>'
)
def excluir_cliente(id_cliente):

    # conecta banco
    conn = conectar_banco()

    cursor = conn.cursor()


    # exclui cliente
    cursor.execute(
        '''
        DELETE FROM CLIENTE
        WHERE id_cliente = ?
        ''',
        (
            id_cliente,
        )
    )


    # salva
    conn.commit()

    conn.close()


    # volta dashboard
    return redirect(
        '/dashboard'
    )

# =========================================
# EDITAR JOGO
# =========================================

@admin_bp.route(
    '/editar-jogo/<int:id_jogo>',
    methods=['GET', 'POST']
)
def editar_jogo(id_jogo):

    # conecta banco
    conn = conectar_banco()

    # cursor
    cursor = conn.cursor()


    # =========================================
    # BUSCA CATEGORIAS
    # =========================================

    cursor.execute(
        '''
        SELECT *
        FROM CATEGORIA
        '''
    )

    categorias = cursor.fetchall()


    # =========================================
    # SE ENVIAR FORMULÁRIO
    # =========================================

    if request.method == 'POST':

        # pega dados
        titulo = request.form.get(
            'titulo'
        )

        descricao = request.form.get(
            'descricao'
        )

        preco = request.form.get(
            'preco'
        )

        imagem = request.form.get(
            'imagem'
        )

        estoque = request.form.get(
            'estoque'
        )

        id_categoria = request.form.get(
            'id_categoria'
        )


        # =========================================
        # UPDATE
        # =========================================

        cursor.execute(
            '''
            UPDATE JOGO
            SET

                titulo = ?,
                descricao = ?,
                preco = ?,
                imagem = ?,
                estoque = ?,
                id_categoria = ?

            WHERE id_jogo = ?
            ''',
            (
                titulo,
                descricao,
                preco,
                imagem,
                estoque,
                id_categoria,
                id_jogo
            )
        )


        # salva banco
        conn.commit()

        # fecha banco
        conn.close()


        # volta dashboard
        return redirect(
            '/dashboard'
        )


    # =========================================
    # BUSCA JOGO
    # =========================================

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


    # fecha banco
    conn.close()


    # abre html
    return render_template(

        'admin/editar_jogo.html',

        jogo=jogo,

        categorias=categorias
    )

# =========================================
# EDITAR CLIENTE
# =========================================

@admin_bp.route(
    '/editar-cliente/<int:id_cliente>',
    methods=['GET', 'POST']
)
def editar_cliente(id_cliente):

    # conecta banco
    conn = conectar_banco()

    cursor = conn.cursor()


    # =========================================
    # SE ENVIAR FORMULÁRIO
    # =========================================

    if request.method == 'POST':

        # pega dados
        nome = request.form.get(
            'nome'
        )

        email = request.form.get(
            'email'
        )
        senha = request.form.get(
            'senha'
        )


        # update
        cursor.execute(
            '''
            UPDATE CLIENTE
            SET

                nome = ?,
                email = ?,
                senha = ?

            WHERE id_cliente = ?
            ''',
            (
                nome,
                email,
                senha,
                id_cliente
            )
        )


        # salva banco
        conn.commit()

        conn.close()


        # volta dashboard
        return redirect(
            '/dashboard'
        )


    # =========================================
    # BUSCA CLIENTE
    # =========================================

    cursor.execute(
        '''
        SELECT *
        FROM CLIENTE
        WHERE id_cliente = ?
        ''',
        (
            id_cliente,
        )
    )

    cliente = cursor.fetchone()


    # fecha banco
    conn.close()


    # abre página
    return render_template(

        'admin/editar_cliente.html',

        cliente=cliente
    )

# =========================================
# LOGOUT COMPLETO INSTANTÂNEO
# =========================================
@admin_bp.route('/logout')
def logout():
    # 1. Limpa todas as chaves de sessão no Flask
    session.clear()
    
    # 2. Prepara a resposta forçando a ida para a tela de login
    response = make_response(redirect('/'))
    
    # 3. Mata o cookie de sessão no navegador adicionando cabeçalhos anti-cache na resposta
    response.set_cookie('session', '', expires=0)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    
    return response 