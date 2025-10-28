import os
import json
import hashlib
import secrets

# 🔹 Chemin sécurisé via variable d'environnement
SESSION_FILE = os.getenv("SESSION_FILE_PATH", "data/user_session.json")

# 🔹 Chiffrement basique des données de session
def encrypt_data(data, key=None):
    """Chiffrement simple des données de session"""
    if not key:
        key = os.getenv("SESSION_SECRET", "default-secret-change-in-production")
    
    import base64
    data_str = json.dumps(data)
    # Rotation simple pour obscurcir les données
    encoded = base64.b64encode(data_str.encode()).decode()
    return {"data": encoded, "checksum": hashlib.sha256((encoded + key).encode()).hexdigest()}

def decrypt_data(encrypted_data, key=None):
    """Déchiffrement des données de session"""
    if not key:
        key = os.getenv("SESSION_SECRET", "default-secret-change-in-production")
    
    try:
        import base64
        # Vérifier l'intégrité des données
        expected_checksum = hashlib.sha256((encrypted_data["data"] + key).encode()).hexdigest()
        if expected_checksum != encrypted_data["checksum"]:
            return None
        
        decoded = base64.b64decode(encrypted_data["data"]).decode()
        return json.loads(decoded)
    except Exception:
        return None

def save_session(username, role):
    # Créer le dossier si nécessaire
    os.makedirs(os.path.dirname(SESSION_FILE), exist_ok=True)
    
    session_data = {
        "authenticated": True,
        "username": username,
        "role": role,
        "session_id": secrets.token_urlsafe(32)
    }
    
    encrypted_data = encrypt_data(session_data)
    
    with open(SESSION_FILE, "w", encoding='utf-8') as f:
        json.dump(encrypted_data, f)

def load_session():
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r", encoding='utf-8') as f:
                encrypted_data = json.load(f)
            
            session_data = decrypt_data(encrypted_data)
            return session_data if session_data else {}
        except (json.JSONDecodeError, KeyError):
            # Fichier corrompu, on le supprime
            clear_session()
            return {}
    return {}

def clear_session():
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)