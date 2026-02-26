import sqlite3
import os
from pathlib import Path
from datetime import datetime, timedelta
import hashlib
import random

DB_FILE = "data/crudpy.db"


def init_db():
    """Inizializza il database SQLite con le tabelle necessarie"""
    db_path = Path(DB_FILE)
    
    # Crea la directory data se non esiste
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Se il database non esiste ancora, crealo
    if not db_path.exists():
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Tabella per le categorie
        cursor.execute('''
            CREATE TABLE categories (
                code INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella per i clienti
        cursor.execute('''
            CREATE TABLE clients (
                code INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                phoneNumber TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                category_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(code)
            )
        ''')
        
        # Tabella per gli utenti
        cursor.execute('''
            CREATE TABLE users (
                code INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                pwd TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella per i token (per la validazione)
        cursor.execute('''
            CREATE TABLE tokens (
                code INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL,
                expired TEXT NOT NULL,
                FOREIGN KEY (email) REFERENCES users(email)
            )
        ''')
        
        # Inserisci un utente e un token di esempio
        cursor.execute('INSERT INTO users (email, pwd) VALUES (?, ?)', ('prova1@gmail.com', 'prova1'))
        # Token con expired nel futuro
        future_time = (datetime.now() + timedelta(hours=24)).strftime('%Y%m%d_%H%M%S')
        cursor.execute('INSERT INTO tokens (token, email, expired) VALUES (?, ?, ?)', ('token_default', 'prova1@gmail.com', future_time))
        
        conn.commit()
        conn.close()
        print("Database creato correttamente!")


def get_db_connection():
    """Ritorna una connessione al database"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def validate_token(token_value: str) -> bool:
    """Valida il token controllando se non è scaduto"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT expired FROM tokens WHERE token = ?', (token_value,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            expired_time = datetime.strptime(result[0], '%Y%m%d_%H%M%S')
            if datetime.now() < expired_time:
                return True
        return False
    except Exception:
        return False


def find_user(email: str, password: str) -> tuple[bool, str]:
    """Cerca un utente per email e password"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        print(f"[DEBUG find_user] Cerco email='{email}' password='{password}'")
        
        # Controlla prima se la tabella users esiste
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if not cursor.fetchone():
            conn.close()
            print(f"[DEBUG find_user] Tabella users non esiste")
            return False, "user_not_found"
        
        # Cerca l'utente con email e pwd corretti (la colonna si chiama pwd, non password)
        cursor.execute('SELECT email FROM users WHERE email = ? AND pwd = ?', (email, password))
        result = cursor.fetchone()
        print(f"[DEBUG find_user] Query (email + pwd): result={result}")
        
        if result:
            conn.close()
            print(f"[DEBUG find_user] Utente trovato con email e password corretti")
            return True, ""
        
        # Se non trova con entrambi, controlla se l'email esiste con password diversa
        cursor.execute('SELECT email FROM users WHERE email = ?', (email,))
        result = cursor.fetchone()
        print(f"[DEBUG find_user] Query (email sola): result={result}")
        conn.close()
        
        if result:
            print(f"[DEBUG find_user] Email trovata ma password non corretta")
            return False, "invalid_password"
        else:
            print(f"[DEBUG find_user] Email non trovata nel database")
            return False, "user_not_found"
    except Exception as e:
        print(f"[DEBUG find_user] Eccezione: {str(e)}")
        return False, "user_not_found"


def delete_expired_tokens():
    """Elimina i token scaduti"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        current_time_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        cursor.execute('DELETE FROM tokens WHERE expired < ?', (current_time_str,))
        conn.commit()
        conn.close()
    except Exception:
        pass


def get_or_create_token(email: str) -> tuple[bool, str]:
    """Ottiene un token valido per un utente o ne crea uno nuovo"""
    try:
        print(f"[DEBUG get_or_create_token] Inizio per email='{email}'")
        delete_expired_tokens()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Controlla se esiste un token valido per questa email
        current_time_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        print(f"[DEBUG get_or_create_token] current_time_str='{current_time_str}'")
        
        cursor.execute('SELECT token, expired FROM tokens WHERE email = ? AND expired > ?', (email, current_time_str))
        result = cursor.fetchone()
        print(f"[DEBUG get_or_create_token] Token esistente trovato: {result}")
        
        if result:
            # Token esiste, aggiungi 2 ore
            old_expired = datetime.strptime(result[1], '%Y%m%d_%H%M%S')
            new_expired = old_expired + timedelta(hours=2)
            new_expired_str = new_expired.strftime('%Y%m%d_%H%M%S')
            
            print(f"[DEBUG get_or_create_token] Aggiorno token esistente: {result[0]}, nuova scadenza: {new_expired_str}")
            
            cursor.execute('UPDATE tokens SET expired = ? WHERE token = ?', (new_expired_str, result[0]))
            conn.commit()
            conn.close()
            return True, result[0]
        else:
            # Crea un nuovo token
            random_num = random.randint(1, 10000000)
            token_value = hashlib.sha256(str(random_num).encode()).hexdigest()
            
            new_expired = datetime.now() + timedelta(hours=2)
            new_expired_str = new_expired.strftime('%Y%m%d_%H%M%S')
            
            print(f"[DEBUG get_or_create_token] Creo nuovo token: {token_value}, scadenza: {new_expired_str}")
            
            cursor.execute('INSERT INTO tokens (token, email, expired) VALUES (?, ?, ?)', 
                         (token_value, email, new_expired_str))
            conn.commit()
            conn.close()
            
            print(f"[DEBUG get_or_create_token] Token creato con successo")
            return True, token_value
    except Exception as e:
        print(f"[DEBUG get_or_create_token] ECCEZIONE: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, ""


def insert_category(description: str) -> tuple[bool, str]:
    """Inserisce una categoria nel database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('INSERT INTO categories (description) VALUES (?)', (description,))
        conn.commit()
        conn.close()
        return True, ""
    except sqlite3.IntegrityError:
        return False, "Categoria già esistente"
    except Exception as e:
        return False, f"Errore in inserimento dati: {str(e)}"


def insert_client(description: str, phoneNumber: str, email: str, category_id: int) -> tuple[bool, str]:
    """Inserisce un cliente nel database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verifica che la categoria esista
        cursor.execute('SELECT code FROM categories WHERE code = ?', (category_id,))
        if not cursor.fetchone():
            conn.close()
            return False, "Categoria non trovata"
        
        # Inserisci il cliente
        cursor.execute(
            'INSERT INTO clients (description, phoneNumber, email, category) VALUES (?, ?, ?, ?)',
            (description, phoneNumber, email, category_id)
        )
        conn.commit()
        conn.close()
        return True, ""
    except sqlite3.IntegrityError:
        return False, "Email già esistente nel database"
    except Exception as e:
        return False, f"Errore in inserimento dati: {str(e)}"


def _get_table_key_column(table_name: str) -> str | None:
    """Ritorna la colonna chiave principale (code) se presente."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [row[1] for row in cursor.fetchall()]
        conn.close()
        if "code" in columns:
            return "code"
        return None
    except Exception:
        return None


def get_client_by_id(client_id: int) -> tuple[bool, dict]:
    """Recupera un cliente dal database per code con i dettagli della categoria"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Recupera il client
        cursor.execute('''
            SELECT 
                code,
                description,
                phoneNumber,
                email,
                category
            FROM clients
            WHERE code = ?
        ''', (client_id,))
        
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return False, {}
        
        # Recupera la descrizione della categoria
        category_description = None
        cursor.execute('''
            SELECT description
            FROM categories
            WHERE code = ?
        ''', (result[4],))
        
        category_result = cursor.fetchone()
        if category_result:
            category_description = category_result[0]
        
        conn.close()
        
        client_data = {
            'code': result[0],
            'description': result[1],
            'phoneNumber': result[2],
            'email': result[3],
            'category_id': result[4],
            'category_description': category_description
        }
        return True, client_data
    except Exception as e:
        return False, {}


def get_category_by_id(category_id: int) -> tuple[bool, dict]:
    """Recupera una categoria dal database per code"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Recupera la categoria
        cursor.execute('''
            SELECT 
                code,
                description
            FROM categories
            WHERE code = ?
        ''', (category_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            category_data = {
                'code': result[0],
                'description': result[1]
            }
            return True, category_data
        else:
            return False, {}
    except Exception as e:
        return False, {}


def delete_category(category_id: int) -> tuple[bool, str]:
    """Elimina una categoria dal database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Controlla se la categoria esiste
        cursor.execute('SELECT code FROM categories WHERE code = ?', (category_id,))
        if not cursor.fetchone():
            conn.close()
            return False, "Category not found"
        
        # Elimina la categoria
        cursor.execute('DELETE FROM categories WHERE code = ?', (category_id,))
        conn.commit()
        conn.close()
        return True, ""
    except sqlite3.IntegrityError:
        return False, "Impossibile eliminare la categoria: è ancora associata a dei clienti"
    except Exception as e:
        return False, f"Errore nell'eliminazione: {str(e)}"


def delete_client(client_id: int) -> tuple[bool, str]:
    """Elimina un cliente dal database"""
    try:
        key_column = _get_table_key_column("clients")
        if not key_column:
            return False, "Client not found"

        conn = get_db_connection()
        cursor = conn.cursor()

        # Controlla se il cliente esiste
        cursor.execute(f"SELECT {key_column} FROM clients WHERE {key_column} = ?", (client_id,))
        if not cursor.fetchone():
            conn.close()
            return False, "Client not found"

        # Elimina il cliente
        cursor.execute(f"DELETE FROM clients WHERE {key_column} = ?", (client_id,))
        conn.commit()
        conn.close()
        return True, ""
    except Exception as e:
        return False, f"Errore nell'eliminazione: {str(e)}"


def modify_client(client_id: int, description: str, phone_number: str, category: int) -> tuple[bool, str]:
    """Aggiorna un cliente nel database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Controlla se il cliente esiste
        cursor.execute('SELECT code FROM clients WHERE code = ?', (client_id,))
        if not cursor.fetchone():
            conn.close()
            return False, "client not found"

        # Aggiorna il cliente
        cursor.execute(
            'UPDATE clients SET description = ?, phoneNumber = ?, category = ? WHERE code = ?',
            (description, phone_number, category, client_id)
        )
        conn.commit()
        conn.close()
        return True, ""
    except Exception as e:
        return False, f"Errore nell'aggiornamento: {str(e)}"


def modify_category(category_id: int, description: str) -> tuple[bool, str]:
    """Aggiorna una categoria nel database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Controlla se la categoria esiste
        cursor.execute('SELECT code FROM categories WHERE code = ?', (category_id,))
        if not cursor.fetchone():
            conn.close()
            return False, "category not found"

        # Aggiorna la categoria
        cursor.execute(
            'UPDATE categories SET description = ? WHERE code = ?',
            (description, category_id)
        )
        conn.commit()
        conn.close()
        return True, ""
    except Exception as e:
        return False, f"Errore nell'aggiornamento: {str(e)}"


def migrate_tokens_table():
    """Migra la tabella tokens al nuovo schema"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        print("[MIGRATE] Inizio migrazione tabella tokens...")
        
        # Controlla se la tabella ha già il nuovo schema
        cursor.execute("PRAGMA table_info(tokens)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        if 'token' in column_names and 'code' in column_names:
            print("[MIGRATE] La tabella tokens ha già il nuovo schema")
            conn.close()
            return True, "Schema già aggiornato"
        
        print(f"[MIGRATE] Schema attuale: {column_names}")
        
        # Rinomina la vecchia tabella
        cursor.execute("ALTER TABLE tokens RENAME TO tokens_old")
        
        # Crea la nuova tabella con lo schema corretto
        cursor.execute('''
            CREATE TABLE tokens (
                code INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL,
                expired TEXT NOT NULL,
                FOREIGN KEY (email) REFERENCES users(email)
            )
        ''')
        
        # Elimina la vecchia tabella
        cursor.execute("DROP TABLE tokens_old")
        
        conn.commit()
        conn.close()
        
        print("[MIGRATE] Migrazione completata con successo")
        return True, "Migrazione completata"
        
    except Exception as e:
        print(f"[MIGRATE] ERRORE: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, str(e)
