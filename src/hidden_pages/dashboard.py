import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
from datetime import datetime
from dotenv import load_dotenv

# Chargement des variables d'environnement
load_dotenv()

def show():
    # Configuration sécurisée des chemins
    DATA_DIR = os.getenv("DATA_DIR", "data")
    FEEDBACK_FILE = os.path.join(DATA_DIR, "user_feedbacks.json")
    DATA_FILE = os.path.join(DATA_DIR, "Telco-Customer-Churn.csv")

    # Fonction pour charger les feedbacks de manière sécurisée
    def load_feedbacks():
        try:
            with open(FEEDBACK_FILE, "r", encoding='utf-8') as f:
                feedbacks = json.load(f)
                return feedbacks if isinstance(feedbacks, list) else []
        except FileNotFoundError:
            st.info("Aucun fichier de feedback trouvé.")
            return []
        except json.JSONDecodeError:
            st.error("Erreur de format dans le fichier de feedback.")
            return []
        except Exception as e:
            st.error(f"Erreur lors du chargement des feedbacks: {str(e)}")
            return []

    # Fonction pour charger les données de manière sécurisée
    def load_data():
        try:
            if not os.path.exists(DATA_FILE):
                st.error(f"Fichier de données introuvable: {DATA_FILE}")
                return None
            
            data = pd.read_csv(DATA_FILE)
            
            # Validation basique des colonnes nécessaires
            required_columns = ['Churn', 'tenure', 'MonthlyCharges', 'gender']
            missing_columns = [col for col in required_columns if col not in data.columns]
            
            if missing_columns:
                st.error(f"Colonnes manquantes dans les données: {missing_columns}")
                return None
                
            return data
            
        except Exception as e:
            st.error(f"Erreur lors du chargement des données: {str(e)}")
            return None

    # Vérification du rôle administrateur
    if st.session_state.get("role") != "admin":
        st.error("🔐 Accès refusé. Veuillez vous connecter en tant qu'administrateur.")
        st.stop()

    # Chargement des données
    data = load_data()
    if data is None:
        st.stop()

    # Titre du Dashboard
    st.markdown("<h1 style='text-align: center; color: #4CAF50;'>📊 Dashboard d'Analyse du Churn Client</h1>", unsafe_allow_html=True)

    # Calcul des métriques globales avec gestion d'erreurs
    try:
        total_clients = data.shape[0]
        total_churn = data['Churn'].value_counts().get('Yes', 0)
        churn_rate = (total_churn / total_clients) * 100 if total_clients > 0 else 0
        avg_tenure = data['tenure'].mean()
        avg_monthly_charges = data['MonthlyCharges'].mean()
        male_count = data[data['gender'] == 'Male'].shape[0]
        female_count = data[data['gender'] == 'Female'].shape[0]
    except Exception as e:
        st.error(f"Erreur lors du calcul des métriques: {str(e)}")
        st.stop()

    # Organisation des données en onglets
    tab1, tab2, tab3, tab_feedbacks = st.tabs([
        "📈 Données Brutes", 
        "📊 Visualisations", 
        "📋 Analyses", 
        "🌟 Feedbacks Clients"
    ])

    # Message d'introduction pour les administrateurs
    st.sidebar.markdown("""
    ### 🔐 Accès Administrateur
    En tant qu'administrateur, vous avez accès à ce dashboard complet qui vous permet de :
    - Consulter les données clients et les tendances de churn
    - Visualiser des insights clés sous forme de graphiques
    - Analyser les facteurs influençant le churn
    - Prendre des décisions éclairées pour réduire l'attrition client

    **Cette section est cruciale pour votre prise de décision stratégique.**
    """)

    # Onglet 1 : Données brutes et statistiques descriptives
    with tab1:
        st.markdown("<h2 style='color: #4CAF50;'>📈 Données Brutes et Statistiques</h2>", unsafe_allow_html=True)
        
        # Métriques principales
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown(f"""
            <div style='background-color: #D5E8D4; padding: 10px; border-radius: 5px;'>
                <h3 style='color: #4CAF50;'>👥 Nombre Total de Clients</h3>
                <p style='font-size: 24px; font-weight: bold;'>{total_clients}</p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div style='background-color: #F8CECC; padding: 10px; border-radius: 5px;'>
                <h3 style='color: #FF5733;'>📉 Taux de Churn (%)</h3>
                <p style='font-size: 24px; font-weight: bold;'>{churn_rate:.2f}%</p>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            st.markdown(f"""
            <div style='background-color: #D4E0F0; padding: 10px; border-radius: 5px;'>
                <h3 style='color: #2E86C1;'>🕒 Durée Moyenne d'Engagement</h3>
                <p style='font-size: 24px; font-weight: bold;'>{avg_tenure:.2f} mois</p>
            </div>
            """, unsafe_allow_html=True)

        # Métriques secondaires
        col4, col5, col6 = st.columns(3)
        with col4:
            st.markdown(f"""
            <div style='background-color: #FCF3CF; padding: 10px; border-radius: 5px;'>
                <h3 style='color: #D4AC0D;'>💰 Frais Mensuels Moyens</h3>
                <p style='font-size: 24px; font-weight: bold;'>{avg_monthly_charges:.2f} €</p>
            </div>
            """, unsafe_allow_html=True)

        with col5:
            st.markdown(f"""
            <div style='background-color: #D5E8D4; padding: 10px; border-radius: 5px;'>
                <h3 style='color: #16A085;'>♂️ Nombre d'Hommes</h3>
                <p style='font-size: 24px; font-weight: bold;'>{male_count}</p>
            </div>
            """, unsafe_allow_html=True)

        with col6:
            st.markdown(f"""
            <div style='background-color: #F5B7B1; padding: 10px; border-radius: 5px;'>
                <h3 style='color: #C0392B;'>♀️ Nombre de Femmes</h3>
                <p style='font-size: 24px; font-weight: bold;'>{female_count}</p>
            </div>
            """, unsafe_allow_html=True)

        # Données brutes
        st.subheader("📋 Exploration des Données")
        
        if st.checkbox('Afficher les données brutes'):
            with st.expander("📊 Aperçu des Données Brutes", expanded=False):
                st.dataframe(data, use_container_width=True)
                
                # Statistiques descriptives
                st.subheader("📊 Statistiques Descriptives")
                st.dataframe(data.describe(), use_container_width=True)

    # Onglet 2 : Visualisations Univariées
    with tab2:
        st.markdown("<h2 style='color: #4CAF50;'>📊 Visualisations Univariées</h2>", unsafe_allow_html=True)
        
        try:
            # Distribution du Churn
            fig_churn = px.pie(
                data, 
                names='Churn', 
                title='📊 Distribution du Churn',
                color_discrete_sequence=px.colors.qualitative.Set3
            )
            st.plotly_chart(fig_churn, use_container_width=True)

            # Distribution de la durée d'engagement
            fig_tenure = px.histogram(
                data,
                x='tenure',
                nbins=24,
                color='Churn',
                title='📅 Distribution de la durée d\'engagement par statut Churn',
                labels={'tenure': 'Durée d\'engagement (mois)', 'count': 'Nombre de clients'},
                barmode='overlay',
                opacity=0.7,
                template='plotly_white',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            fig_tenure.update_layout(
                xaxis_title_font={'size': 14},
                yaxis_title_font={'size': 14},
                hoverlabel={'bgcolor': 'white'}
            )
            st.plotly_chart(fig_tenure, use_container_width=True)

            # Distribution des frais mensuels
            fig_monthly_charges = px.histogram(
                data, 
                x='MonthlyCharges', 
                nbins=30, 
                title='💰 Distribution des Frais Mensuels',
                color_discrete_sequence=['#FFA726']
            )
            st.plotly_chart(fig_monthly_charges, use_container_width=True)

            # Répartition des services internet
            internet_service_counts = data['InternetService'].value_counts().reset_index()
            internet_service_counts.columns = ['InternetService', 'count']
            fig_internet_service = px.bar(
                internet_service_counts, 
                x='InternetService', 
                y='count', 
                title='🌐 Répartition des Types de Service Internet',
                color_discrete_sequence=['#66BB6A']
            )
            st.plotly_chart(fig_internet_service, use_container_width=True)

        except Exception as e:
            st.error(f"Erreur lors de la création des visualisations: {str(e)}")

    # Onglet 3 : Analyses Complètes et Comparaison des Services
    with tab3:
        st.markdown("<h2 style='color: #4CAF50;'>📋 Analyses Complètes et Comparaison des Services</h2>", unsafe_allow_html=True)
        
        try:
            # Churn par type de contrat
            contract_churn_data = data.groupby(['Contract', 'Churn']).size().reset_index(name='count')
            fig_contract_churn = px.bar(
                contract_churn_data, 
                x='Contract', 
                y='count', 
                color='Churn', 
                barmode='group', 
                title='📝 Churn par Type de Contrat',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            st.plotly_chart(fig_contract_churn, use_container_width=True)

            # Churn par service internet
            internet_churn_data = data.groupby(['InternetService', 'Churn']).size().reset_index(name='count')
            fig_internet_service_churn = px.bar(
                internet_churn_data, 
                x='InternetService', 
                y='count', 
                color='Churn', 
                barmode='group', 
                title='🌐 Churn par Service Internet',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            st.plotly_chart(fig_internet_service_churn, use_container_width=True)

            # Frais mensuels vs Churn
            fig_monthly_charges_churn = px.box(
                data, 
                x='Churn', 
                y='MonthlyCharges', 
                title='💰 Distribution des Frais Mensuels par Statut Churn',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            st.plotly_chart(fig_monthly_charges_churn, use_container_width=True)

            # Churn par sécurité en ligne
            security_churn_data = data.groupby(['OnlineSecurity', 'Churn']).size().reset_index(name='count')
            fig_security_churn = px.bar(
                security_churn_data, 
                x='OnlineSecurity', 
                y='count', 
                color='Churn', 
                barmode='group', 
                title='🛡️ Churn par Sécurité en Ligne',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            st.plotly_chart(fig_security_churn, use_container_width=True)

        except Exception as e:
            st.error(f"Erreur lors de l'analyse des données: {str(e)}")

    # Onglet Feedbacks Clients
    with tab_feedbacks:
        st.markdown("<h2 style='color: #4CAF50;'>🌟 Analyse des Feedbacks Clients</h2>", unsafe_allow_html=True)
        
        feedbacks = load_feedbacks()
        
        if not feedbacks:
            st.info("📝 Aucun feedback client pour le moment.")
        else:
            # Métriques des feedbacks
            total_feedbacks = len(feedbacks)
            valid_ratings = [f['rating'] for f in feedbacks if 'rating' in f and f['rating'] is not None]
            avg_rating = sum(valid_ratings) / len(valid_ratings) if valid_ratings else 0
            
            col1, col2, col3 = st.columns(3)
            col1.metric("📊 Total des Feedbacks", total_feedbacks)
            col2.metric("⭐ Note Moyenne", f"{avg_rating:.1f}/5")
            col3.metric("📈 Taux de Réponse", f"{(len(valid_ratings)/total_feedbacks)*100:.1f}%")
            
            # Analyse des types de feedback
            feedback_types = {
                "service_feedback": "Feedback Service",
                "offer_evaluation": "Évaluation Offre",
                "churn_prediction": "Prédiction Churn",
                "other": "Autre"
            }
            
            feedback_counts = {k: 0 for k in feedback_types}
            for f in feedbacks:
                fb_type = f.get('feedback_type', 'other')
                if fb_type in feedback_counts:
                    feedback_counts[fb_type] += 1
                else:
                    feedback_counts['other'] += 1
            
            # Graphique des types de feedback
            fig_types = px.pie(
                names=[feedback_types[k] for k in feedback_counts if feedback_counts[k] > 0],
                values=[feedback_counts[k] for k in feedback_counts if feedback_counts[k] > 0],
                title="📋 Répartition des Types de Feedback",
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            st.plotly_chart(fig_types, use_container_width=True)
            
            # Derniers feedbacks
            st.subheader("📝 Derniers Feedbacks Reçus")
            recent_feedbacks = sorted(feedbacks, key=lambda x: x.get('timestamp', ''), reverse=True)[:10]
            
            for feedback in recent_feedbacks:
                with st.expander(f"📅 {feedback.get('timestamp', 'Date inconnue')} - {feedback.get('username', 'Utilisateur inconnu')}", expanded=False):
                    if feedback.get('rating'):
                        stars = "⭐" * int(feedback["rating"])
                        st.write(f"**Note:** {stars} ({feedback['rating']}/5)")
                    
                    if feedback.get('custom_feedback'):
                        st.write(f"**Commentaire:** {feedback['custom_feedback']}")
                    
                    if feedback.get('services'):
                        st.write(f"**Services concernés:** {', '.join(feedback['services'])}")

# Test standalone
if __name__ == "__main__":
    # Simulation d'une session admin pour tester
    st.session_state.role = "admin"
    show()