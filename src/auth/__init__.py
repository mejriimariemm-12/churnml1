import streamlit as st
import json
import os
import hashlib
import secrets
from streamlit.components.v1 import html

# 🔹 Import du gestionnaire de session persistée
from .session_manager import load_session, save_session, clear_session

# 🔹 Chemins sécurisés via variables d'environnement
USER_FILE = os.getenv("USER_FILE_PATH", "data/users.json")

# 🔹 Fonctions de hachage sécurisées
def hash_password(password):
    salt = secrets.token_hex(16)
    return hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt

def verify_password(password, hashed):
    try:
        stored_hash, salt = hashed.split(":")
        return hashlib.sha256((password + salt).encode()).hexdigest() == stored_hash
    except:
        return False

# 🔹 Chargement et préparation des utilisateurs
def load_users():
    users = {}

    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r", encoding='utf-8') as f:
            user_list = json.load(f)

        for user in user_list:
            username = f"{user['firstname']}.{user['lastname']}".lower()
            password_hash = user['password_hash']  # Maintenant stocké haché
            users[username] = {
                "password_hash": password_hash,
                "role": "user"
            }

    # Ajout sécurisé des comptes admin/manager
    admin_password = os.getenv("ADMIN_PASSWORD")
    manager_password = os.getenv("MANAGER_PASSWORD")
    
    if admin_password:
        users["admin"] = {
            "password_hash": hash_password(admin_password),
            "role": "admin"
        }
    
    if manager_password:
        users["manager"] = {
            "password_hash": hash_password(manager_password),
            "role": "manager"
        }

    return users

# 🔹 Cookie JS sécurisé
def set_auth_cookie(username, token):
    js = f"""
    <script>
        const token = btoa("{username}:" + "{token}");
        document.cookie = "auth_token=" + token + "; path=/; max-age=" + (60*60*24) + "; Secure; SameSite=Strict";
    </script>
    """
    html(js)

def clear_auth_cookie():
    js = """
    <script>
        document.cookie = "auth_token=; path=/; expires=Thu, 01 Jan 1970 00:00:01 GMT;";
    </script>
    """
    html(js)

def get_cookie(name):
    js = f"""
    <script>
        const value = document.cookie
          .split('; ')
          .find(row => row.startsWith('{name}='))?.split('=')[1];
        if (value) {{
            const params = new URLSearchParams(window.location.search);
            params.set("{name}", value);
            window.location.search = params.toString();
        }}
    </script>
    """
    html(js)
    return st.experimental_get_query_params().get(name, [None])[0]

# 🔹 Initialisation de la session
def init_session():
    if 'initialized' not in st.session_state:
        load_session()

        st.session_state.update({
            'initialized': True,
            'authenticated': st.session_state.get('authenticated', False),
            'username': st.session_state.get('username', ''),
            'role': st.session_state.get('role', ''),
            'page': 'login' if not st.session_state.get('authenticated', False) else 'app'
        })

        token = get_cookie("auth_token")
        if token:
            try:
                import base64
                decoded = base64.b64decode(token).decode('utf-8')
                username, _ = decoded.split(":")
                
                users = load_users()
                if username in users:
                    st.session_state.update({
                        'authenticated': True,
                        'username': username,
                        'role': users[username]["role"],
                        'page': 'app'
                    })
                    save_session(username, users[username]["role"])
            except Exception:
                clear_auth_cookie()

# 🔹 Connexion sécurisée
def login():
    st.title("Connexion")
    username = st.text_input("Nom d'utilisateur")
    password = st.text_input("Mot de passe", type="password")
    remember = st.checkbox("Rester connecté", value=True)

    if st.button("Se connecter"):
        users = load_users()
        if username in users and verify_password(password, users[username]["password_hash"]):
            st.session_state.update({
                'authenticated': True,
                'username': username,
                'role': users[username]["role"],
                'page': 'app'
            })
            save_session(username, users[username]["role"])

            if remember:
                # Génération d'un token sécurisé
                secure_token = secrets.token_urlsafe(32)
                set_auth_cookie(username, secure_token)

            st.rerun()
        else:
            st.error("Identifiants incorrects.")

# 🔹 Déconnexion
def logout():
    clear_auth_cookie()
    clear_session()
    st.session_state.update({
        'authenticated': False,
        'username': '',
        'role': '',
        'page': 'login'
    })
    st.rerun()

# 🔹 Panel admin
def admin_panel():
    st.title("🔐 Panel Admin")
    st.success("Bienvenue Admin !")
    users = load_users()
    st.subheader("Liste des utilisateurs :")
    # Ne montrer que les informations non sensibles
    safe_users = {user: {"role": data["role"]} for user, data in users.items()}
    st.json(safe_users)

# 🔹 Panel manager
def manager_panel():
    st.title("📋 Panel Manager")
    st.success(f"Bienvenue Manager {st.session_state.username} !")
    st.write("Vous pouvez voir ici des informations de gestion.")

# 🔹 Panel utilisateur
def user_panel():
    st.title(f"👋 Bienvenue {st.session_state.username} !")
    st.info("Vous êtes connecté en tant qu'utilisateur.")

# 🔹 Page principale
def app_page():
    if st.session_state.role == "admin":
        admin_panel()
    elif st.session_state.role == "manager":
        manager_panel()
    else:
        user_panel()

    if st.button("Déconnexion"):
        logout()

# 🔹 Main
def main():
    init_session()

    if st.session_state.authenticated:
        app_page()
    else:
        login()

if __name__ == "__main__":
    main()