import streamlit as st
import os
import base64
from auth import login, logout
from hidden_pages import history, admin, dashboard, app
from hidden_pages.assistant import EnhancedChurnAssistant

# Configuration sécurisée
IMAGES_DIR = os.getenv("IMAGES_DIR", "images")
DATA_DIR = os.getenv("DATA_DIR", "data")

# Créer les dossiers nécessaires de manière sécurisée
def setup_directories():
    """Crée les dossiers nécessaires avec gestion d'erreurs"""
    try:
        os.makedirs(IMAGES_DIR, exist_ok=True)
        os.makedirs(DATA_DIR, exist_ok=True)
        return True
    except Exception as e:
        st.error(f"❌ Erreur création des dossiers: {str(e)}")
        return False

# 🔧 Fonction pour ajouter un fond d'écran sécurisé
def add_bg_from_local(image_file):
    """Ajoute un fond d'écran avec gestion d'erreurs"""
    try:
        if not os.path.exists(image_file):
            st.warning(f"⚠️ Image non trouvée: {image_file}")
            return False
            
        with open(image_file, "rb") as f:
            encoded_string = base64.b64encode(f.read()).decode()
        
        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: url("data:image/png;base64,{encoded_string}");
                background-size: cover;
                background-position: center;
                background-repeat: no-repeat;
            }}
            </style>
            """,
            unsafe_allow_html=True
        )
        return True
    except Exception as e:
        st.error(f"❌ Erreur de chargement de l'image: {str(e)}")
        return False

# 🌟 Page d'accueil personnalisée sécurisée
def show_home_page():
    """Affiche la page d'accueil selon le rôle"""
    
    # Style CSS personnalisé
    st.markdown("""
    <style>
        .header {
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
            font-family: 'Arial', sans-serif;
        }
        .role-card {
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            background-color: rgba(255, 255, 255, 0.95);
            border: 1px solid #e0e0e0;
        }
        .feature-card {
            border-radius: 10px;
            padding: 15px;
            margin: 10px 0;
            background-color: #f8f9fa;
            border-left: 4px solid #3498db;
            transition: transform 0.2s;
        }
        .feature-card:hover {
            transform: translateX(5px);
        }
        .stats-card {
            border-radius: 10px;
            padding: 15px;
            text-align: center;
            margin: 10px;
            background-color: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .highlight {
            background-color: #e3f2fd;
            padding: 10px;
            border-radius: 5px;
            margin: 10px 0;
        }
        .app-badges {
            display: flex;
            gap: 15px;
            margin-top: 15px;
            justify-content: center;
            flex-wrap: wrap;
        }
        .security-notice {
            background-color: #fff3cd;
            border: 1px solid #ffeaa7;
            border-radius: 5px;
            padding: 10px;
            margin: 10px 0;
            font-size: 0.9em;
        }
    </style>
    """, unsafe_allow_html=True)

    # En-tête personnalisé selon le rôle
    username = st.session_state.get("username", "Utilisateur")
    role = st.session_state.get("role", "user")
    
    if role == "admin":
        st.markdown(f"<h1 class='header'>👑 Espace Administrateur - {username}</h1>", unsafe_allow_html=True)
    elif role == "manager":
        st.markdown(f"<h1 class='header'>📊 Espace Manager - {username}</h1>", unsafe_allow_html=True)
    else:
        st.markdown(f"<h1 class='header'>🌟 Bienvenue {username}</h1>", unsafe_allow_html=True)

    # Section personnalisée selon le rôle
    if role == "admin":
        st.markdown("""
        <div class="role-card">
            <h2>🛠 Actions Administrateur</h2>
            <div class="feature-card">
                <h4>📈 Tableaux de Bord Complets</h4>
                <p>Accédez à toutes les données analytiques et métriques de performance</p>
            </div>
            <div class="feature-card">
                <h4>👥 Gestion des Utilisateurs</h4>
                <p>Supervisez et gérez les comptes managers et clients</p>
            </div>
            <div class="feature-card">
                <h4>🔧 Configuration Système</h4>
                <p>Paramétrez les règles métier et les seuils d'alerte</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    elif role == "manager":
        st.markdown("""
        <div class="role-card">
            <h2>🚀 Outils Manager</h2>
            <div class="feature-card">
                <h4>🔮 Prédiction d'Attrition</h4>
                <p>Identifiez les clients à risque de résiliation avec notre IA</p>
            </div>
            <div class="feature-card">
                <h4>💡 Stratégies de Rétention</h4>
                <p>Actions personnalisées pour fidéliser chaque client</p>
            </div>
            <div class="feature-card">
                <h4>📈 Suivi Performance</h4>
                <p>Analysez l'impact de vos actions sur la fidélisation</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    else:  # Client
        st.markdown("""
        <div class="role-card">
            <h2>✨ Votre Esppace Client</h2>
            <div class="feature-card">
                <h4>📨 Offres Personnalisées</h4>
                <p>Découvrez des promotions adaptées à votre profil</p>
            </div>
            <div class="feature-card">
                <h4>💬 Service Client</h4>
                <p>Notre équipe est à votre disposition pour toute question</p>
            </div>
            <div class="feature-card">
                <h4>📊 Suivi Consommation</h4>
                <p>Visualisez votre utilisation des services</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Section commune à tous les rôles
    st.markdown("""
    <div class="role-card">
        <h2>📱 Application Mobile</h2>
        <p>Téléchargez notre application pour un accès mobile :</p>
        <div class="app-badges">
            <img src="https://upload.wikimedia.org/wikipedia/commons/3/3c/Download_on_the_App_Store_Badge.svg" width="120" alt="App Store">
            <img src="https://upload.wikimedia.org/wikipedia/commons/7/78/Google_Play_Store_badge_EN.svg" width="135" alt="Google Play">
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Notice de sécurité
    st.markdown("""
    <div class="security-notice">
        <strong>🔒 Sécurité :</strong> Votre session est sécurisée. Pensez à vous déconnecter après utilisation.
    </div>
    """, unsafe_allow_html=True)

def main():
    """Fonction principale de l'application"""
    
    # Configuration de la page
    st.set_page_config(
        page_title="Système de Gestion Churn",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialisation des dossiers
    if not setup_directories():
        st.stop()

    # 🌐 Initialisation sécurisée des variables de session
    session_defaults = {
        'authenticated': False,
        'username': '',
        'role': '',
        'current_page': 'login'
    }
    
    for key, default in session_defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default

    # 💬 Pages publiques : login
    if not st.session_state.authenticated:
        # Tentative de chargement du fond d'écran
        bg_image = os.path.join(IMAGES_DIR, "background.png")
        add_bg_from_local(bg_image)

        if st.session_state.current_page == "login":
            login()
            
            st.markdown("---")
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown("**Nouveau utilisateur ?**")
            with col2:
                if st.button("📝 Créer un compte", use_container_width=True):
                    st.session_state.current_page = "register"
                    st.rerun()

    # ✅ Pages privées après connexion
    else:
        # Sidebar avec informations utilisateur
        with st.sidebar:
            st.title(f"👋 {st.session_state.username}")
            st.markdown(f"**Rôle :** {st.session_state.role.capitalize()}")
            st.markdown("---")
            
            # Navigation selon le rôle
            role = st.session_state.role
            if role == "admin":
                menu_options = [
                    "🏠 Accueil", 
                    "📊 Dashboard", 
                    "🕰 Historique", 
                    "🔎 Prédiction", 
                    "👔 Admin"
                ]
            elif role == "manager":
                menu_options = [
                    "🏠 Accueil", 
                    "📊 Dashboard", 
                    "🕰 Historique", 
                    "🔎 Prédiction"
                ]
            else:  # user
                menu_options = [
                    "🏠 Accueil", 
                    "📊 Dashboard", 
                    "🕰 Historique", 
                    "🔎 Offres reçues"
                ]

            selected_page = st.radio("Navigation", menu_options)
            
            st.markdown("---")
            
            # Déconnexion
            if st.button("🚪 Se déconnecter", use_container_width=True):
                logout()

        # Gestion des pages
        try:
            if selected_page == "🏠 Accueil":
                show_home_page()

            elif selected_page == "📊 Dashboard":
                st.title("📊 Tableau de Bord Analytique")
                dashboard.show()

            elif selected_page == "🕰 Historique":
                st.title("📋 Historique des Activités")
                history.show()

            elif selected_page in ["🔎 Prédiction", "🔎 Offres reçues"]:
                if role in ["admin", "manager"]:
                    col1, col2 = st.columns([3, 2])
                    with col1:
                        st.title("🔮 Prédiction Churn")
                        app.show()
                    with col2:
                        st.title("🤖 Assistant IA")
                        assistant = EnhancedChurnAssistant()
                        assistant.show()
                else:
                    st.title("📨 Vos Offres Personnalisées")
                    app.show()

            elif selected_page == "👔 Admin" and role == "admin":
                st.title("👨‍💼 Panel Administrateur")
                admin.show()
                
        except Exception as e:
            st.error(f"❌ Erreur lors du chargement de la page: {str(e)}")
            st.info("🔄 Veuillez rafraîchir la page ou vous reconnecter")

if __name__ == "__main__":
    main()