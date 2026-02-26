from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import json
from pathlib import Path
from models import InsertCategoryRequest, InsertClientRequest, ResponseMessage, GetClientRequest, GetClientResponse, GetCategoryResponse, GiveMeNewTokenRequest, TokenResponse, DeleteCategoryRequest, DeleteClientRequest, ModifyClientRequest, ModifyClientResponse, ModifyCategoryRequest, ModifyCategoryResponse
from database import init_db, validate_token, insert_category, insert_client, get_client_by_id, get_category_by_id, find_user, get_or_create_token, migrate_tokens_table, delete_category, delete_client, modify_client, modify_category

# Inizializza il database
init_db()

# Crea l'app FastAPI
app = FastAPI(
    title="CrudPy Backend API",
    description="API REST per la gestione di categorie e cliente",
    version="1.0.0"
)

# Aggiungi CORS middleware per permettere richieste da qualsiasi origine
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _read_version_from_config() -> str | int:
    config_path = Path("data") / "config.json"
    if not config_path.exists():
        return 0
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return data.get("version", 0)
    except Exception:
        return 0


@app.get("/getVersion")
async def get_version():
    """Endpoint per recuperare la versione dal file config.json"""
    version_value = _read_version_from_config()
    return {
        "resultStatus": "ok",
        "resultCode": 0,
        "resultDesc": "",
        "version": version_value
    }


@app.post("/giveMeNewToken", response_model=TokenResponse)
async def give_me_new_token_endpoint(request: GiveMeNewTokenRequest):
    """
    Endpoint per ottenere un token di autenticazione.
    
    Args:
        request: JSON con email e pwd (password)
        
    Returns:
        JSON con token se credenziali corrette, altrimenti errore
    """
    # Verifica le credenziali
    found, error_type = find_user(request.email, request.pwd)
    
    if not found:
        if error_type == "user_not_found":
            return TokenResponse(
                resultStatus="ko",
                resultCode=1,
                resultDesc="user not found"
            )
        elif error_type == "invalid_password":
            return TokenResponse(
                resultStatus="ko",
                resultCode=2,
                resultDesc="invalid password"
            )
        else:
            return TokenResponse(
                resultStatus="ko",
                resultCode=3,
                resultDesc="error"
            )
    
    # Ottieni o crea il token
    success, token_hash = get_or_create_token(request.email)
    
    if success:
        return TokenResponse(
            resultStatus="ok",
            resultCode=0,
            resultDesc="",
            tokenid=token_hash
        )
    else:
        return TokenResponse(
            resultStatus="ko",
            resultCode=3,
            resultDesc="error"
        )


@app.post("/insertCategory", response_model=ResponseMessage)
async def insert_category_endpoint(request: InsertCategoryRequest):
    """
    Endpoint per inserire una nuova categoria.
    
    Args:
        request: JSON con tokenid e description
        
    Returns:
        JSON con resultStatus, resultCode e resultDesc
    """
    # Valida il token
    if not validate_token(request.tokenid):
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Token non valido o scaduto"
        )
    
    # Inserisci la categoria
    success, error_msg = insert_category(request.description)
    
    if success:
        return ResponseMessage(
            resultStatus="ok",
            resultCode=0,
            resultDesc=""
        )
    else:
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc=error_msg
        )


@app.post("/insertClient", response_model=ResponseMessage)
async def insert_client_endpoint(request: InsertClientRequest):
    """
    Endpoint per inserire un nuovo cliente.
    
    Args:
        request: JSON con tokenid, description, phoneNumber, email e category
        
    Returns:
        JSON con resultStatus, resultCode e resultDesc
    """
    # Valida il token
    if not validate_token(request.tokenid):
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Token non valido o scaduto"
        )
    
    # Valida l'email
    if "@" not in request.email or "." not in request.email.split("@")[-1]:
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Email non valida"
        )
    
    # Inserisci il cliente
    success, error_msg = insert_client(
        request.description,
        request.phoneNumber,
        request.email,
        request.category
    )
    
    if success:
        return ResponseMessage(
            resultStatus="ok",
            resultCode=0,
            resultDesc=""
        )
    else:
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc=error_msg
        )

@app.get("/getClient", response_model=GetClientResponse)
async def get_client_endpoint(tokenid: str, code: int):
    """
    Endpoint per recuperare i dati di un cliente.
    
    Args:
        tokenid: Token per autenticazione
        code: ID del cliente da recuperare
        
    Returns:
        JSON con i dati del cliente e della categoria
    """
    # Valida il token
    if not validate_token(tokenid):
        return GetClientResponse(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Token non valido o scaduto"
        )
    
    # Recupera il cliente
    success, client_data = get_client_by_id(code)
    
    if success:
        return GetClientResponse(
            resultStatus="ok",
            resultCode=0,
            resultDesc="",
            description=client_data['description'],
            phoneNumber=client_data['phoneNumber'],
            email=client_data['email'],
            category=client_data['category_id'],
            descCategory=client_data['category_description']
        )
    else:
        return GetClientResponse(
            resultStatus="ko",
            resultCode=1,
            resultDesc="client not found"
        )


@app.get("/getCategory", response_model=GetCategoryResponse)
async def get_category_endpoint(tokenid: str, code: int):
    """
    Endpoint per recuperare i dati di una categoria.
    
    Args:
        tokenid: Token per autenticazione
        code: ID della categoria da recuperare
        
    Returns:
        JSON con i dati della categoria
    """
    # Valida il token
    if not validate_token(tokenid):
        return GetCategoryResponse(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Token non valido o scaduto"
        )
    
    # Recupera la categoria
    success, category_data = get_category_by_id(code)
    
    if success:
        return GetCategoryResponse(
            resultStatus="ok",
            resultCode=0,
            resultDesc="",
            description=category_data['description']
        )
    else:
        return GetCategoryResponse(
            resultStatus="ko",
            resultCode=1,
            resultDesc="category not found"
        )


@app.delete("/deleteCategory", response_model=ResponseMessage)
async def delete_category_endpoint(request: DeleteCategoryRequest):
    """
    Endpoint per eliminare una categoria.
    
    Args:
        request: JSON con tokenid e code (id della categoria)
        
    Returns:
        JSON con resultStatus, resultCode e resultDesc
    """
    # Valida il token
    if not validate_token(request.tokenid):
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Token non valido o scaduto"
        )
    
    # Elimina la categoria
    success, error_msg = delete_category(request.code)
    
    if success:
        return ResponseMessage(
            resultStatus="ok",
            resultCode=0,
            resultDesc=""
        )
    else:
        if error_msg == "Category not found":
            return ResponseMessage(
                resultStatus="ko",
                resultCode=2,
                resultDesc="Category not found"
            )
        else:
            return ResponseMessage(
                resultStatus="ko",
                resultCode=3,
                resultDesc=error_msg
            )


@app.delete("/deleteClient", response_model=ResponseMessage)
async def delete_client_endpoint(request: DeleteClientRequest):
    """
    Endpoint per eliminare un cliente.
    
    Args:
        request: JSON con tokenid e code (id del cliente)
        
    Returns:
        JSON con resultStatus, resultCode e resultDesc
    """
    # Valida il token
    if not validate_token(request.tokenid):
        return ResponseMessage(
            resultStatus="ko",
            resultCode=1,
            resultDesc="Token non valido o scaduto"
        )

    # Elimina il cliente
    success, error_msg = delete_client(request.code)

    if success:
        return ResponseMessage(
            resultStatus="ok",
            resultCode=0,
            resultDesc=""
        )
    else:
        if error_msg == "Client not found":
            return ResponseMessage(
                resultStatus="ko",
                resultCode=2,
                resultDesc="Client not found"
            )
        else:
            return ResponseMessage(
                resultStatus="ko",
                resultCode=3,
                resultDesc=error_msg
            )


@app.post("/modifyClient", response_model=ModifyClientResponse)
async def modify_client_endpoint(request: ModifyClientRequest):
    """
    Endpoint per modificare un cliente.
    
    Args:
        request: JSON con tokenid, code, description, phoneNumber e category
        
    Returns:
        JSON con resultStatus, resultCode e resultDesc
    """
    # Valida il token
    if not validate_token(request.tokenid):
        return ModifyClientResponse(
            resultStatus="ko",
            resultCode=1,
            resultDesc="not valid token"
        )

    # Aggiorna il cliente
    success, error_msg = modify_client(
        request.code,
        request.description,
        request.phoneNumber,
        request.category
    )

    if success:
        return ModifyClientResponse(
            resultStatus="ok",
            resultCode=0,
            resultDesc=""
        )
    else:
        if error_msg == "client not found":
            return ModifyClientResponse(
                resultStatus="ko",
                resultCode=2,
                resultDesc="client non found"
            )
        return ModifyClientResponse(
            resultStatus="ko",
            resultCode=3,
            resultDesc=error_msg
        )


@app.post("/modifyCategory", response_model=ModifyCategoryResponse)
async def modify_category_endpoint(request: ModifyCategoryRequest):
    """
    Endpoint per modificare una categoria.
    
    Args:
        request: JSON con tokenid, code e description
        
    Returns:
        JSON con resultStatus, resultCode e resultDesc
    """
    # Valida il token
    if not validate_token(request.tokenid):
        return ModifyCategoryResponse(
            resultStatus="ko",
            resultCode=1,
            resultDesc="not valid token"
        )

    # Aggiorna la categoria
    success, error_msg = modify_category(
        request.code,
        request.description
    )

    if success:
        return ModifyCategoryResponse(
            resultStatus="ok",
            resultCode=0,
            resultDesc=""
        )
    else:
        if error_msg == "category not found":
            return ModifyCategoryResponse(
                resultStatus="ko",
                resultCode=2,
                resultDesc="category non found"
            )
        return ModifyCategoryResponse(
            resultStatus="ko",
            resultCode=3,
            resultDesc=error_msg
        )


@app.get("/health")
async def health_check():
    """Endpoint per verificare lo stato dell'API"""
    return {"status": "ok", "message": "API is running"}


@app.get("/test-db")
async def test_db():
    """Endpoint per testare la connessione al database"""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Controlla le tabelle
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        # Controlla gli utenti
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "status": "ok",
            "database": "connected",
            "tables": [t[0] for t in tables],
            "users_count": user_count
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@app.get("/debug-users")
async def debug_users():
    """Endpoint per leggere gli utenti del database (DEBUG ONLY)"""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Ottieni lo schema della tabella users
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        
        # Leggi i dati
        cursor.execute("SELECT * FROM users")
        users = cursor.fetchall()
        conn.close()
        
        # Converti in formato leggibile
        columns_names = [col[1] for col in columns]
        users_list = []
        for u in users:
            user_dict = {}
            for i, col_name in enumerate(columns_names):
                user_dict[col_name] = u[i]
            users_list.append(user_dict)
        
        return {
            "status": "ok",
            "columns": columns_names,
            "users": users_list,
            "total": len(users_list)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@app.get("/debug-categories")
async def debug_categories():
    """Endpoint per leggere le categorie del database (DEBUG ONLY)"""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Ottieni lo schema della tabella categories
        cursor.execute("PRAGMA table_info(categories)")
        columns = cursor.fetchall()
        
        # Leggi i dati
        cursor.execute("SELECT * FROM categories")
        categories = cursor.fetchall()
        conn.close()
        
        # Converti in formato leggibile
        columns_names = [col[1] for col in columns]
        categories_list = []
        for c in categories:
            cat_dict = {}
            for i, col_name in enumerate(columns_names):
                cat_dict[col_name] = c[i]
            categories_list.append(cat_dict)
        
        return {
            "status": "ok",
            "columns": columns_names,
            "categories": categories_list,
            "total": len(categories_list)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@app.get("/debug-clients")
async def debug_clients():
    """Endpoint per leggere i clienti del database (DEBUG ONLY)"""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Ottieni lo schema della tabella clients
        cursor.execute("PRAGMA table_info(clients)")
        columns = cursor.fetchall()
        
        # Leggi i dati
        cursor.execute("SELECT * FROM clients")
        clients = cursor.fetchall()
        conn.close()
        
        # Converti in formato leggibile
        columns_names = [col[1] for col in columns]
        clients_list = []
        for cl in clients:
            client_dict = {}
            for i, col_name in enumerate(columns_names):
                client_dict[col_name] = cl[i]
            clients_list.append(client_dict)
        
        return {
            "status": "ok",
            "columns": columns_names,
            "clients": clients_list,
            "total": len(clients_list)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@app.get("/debug-tokens")
async def debug_tokens():
    """Endpoint per leggere i tokens del database (DEBUG ONLY)"""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Ottieni lo schema della tabella tokens
        cursor.execute("PRAGMA table_info(tokens)")
        columns = cursor.fetchall()
        
        # Leggi i dati
        cursor.execute("SELECT * FROM tokens")
        tokens = cursor.fetchall()
        conn.close()
        
        # Converti in formato leggibile
        columns_names = [col[1] for col in columns]
        tokens_list = []
        for t in tokens:
            token_dict = {}
            for i, col_name in enumerate(columns_names):
                token_dict[col_name] = t[i]
            tokens_list.append(token_dict)
        
        return {
            "status": "ok",
            "columns": columns_names,
            "tokens": tokens_list,
            "total": len(tokens_list)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@app.post("/migrate-tokens")
async def migrate_tokens_endpoint():
    """Endpoint per migrare la tabella tokens al nuovo schema"""
    success, message = migrate_tokens_table()
    if success:
        return {
            "status": "ok",
            "message": message
        }
    else:
        return {
            "status": "error",
            "message": message
        }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8087,
        reload=True
    )
