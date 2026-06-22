from bson.decimal128 import Decimal128
from decimal import Decimal
import time
import mysql.connector
import pymongo

# ── Conectar ao MySQL (Luanda) e ao MongoDB ─────────────────────────
mysql_conn = mysql.connector.connect(
    host='127.0.0.1', 
    port=3306, 
    user='root',
    password='kwanza2024', 
    database='mercadokwanza'
)

mongo_client = pymongo.MongoClient('mongodb://localhost:27017/')
db = mongo_client['mercadokwanza']
col = db['vendas']

# Limpar colecção antes de importar
col.drop() 

cur = mysql_conn.cursor(dictionary=True)

# ── Buscar vendas com itens embutidos ───────────────────────────────
cur.execute('SELECT id, loja_id, cliente_id, data_venda, total FROM VENDA')
vendas = cur.fetchall()

docs = []
for v in vendas:
    # Query numa única linha para evitar o erro de quebra de string do original
    query_itens = 'SELECT produto_id, qtd, preco_unit, desconto FROM ITEM_VENDA WHERE venda_id=%s'
    cur.execute(query_itens, (v['id'],))
    
    v['itens'] = cur.fetchall()
    v['data_venda'] = str(v['data_venda']) # Converter data para string (compatibilidade MongoDB)
    docs.append(v)

# Inserir no MongoDB apenas se existirem documentos carregados

def converter_decimais(obj):
    if isinstance(obj, list):
        return [converter_decimais(item) for item in obj]
    elif isinstance(obj, dict):
        return {k: converter_decimais(v) for k, v in obj.items()}
    elif isinstance(obj, Decimal):
        return Decimal128(str(obj))  # O Mongo aceita a conversão via string de forma limpa
    return obj

# Aplica a conversão na tua lista de documentos
docs_convertidos = converter_decimais(docs)

# Altera a tua linha 39 para usar a nova lista
col.insert_many(docs_convertidos)

print(f'Migrados {len(docs)} documentos para o MongoDB com sucesso.')

# ── Encerrar conexões de forma limpa ────────────────────────────────
cur.close()
mysql_conn.close()
mongo_client.close()