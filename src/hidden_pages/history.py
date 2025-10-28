import streamlit as st
import json
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt
import os
from pathlib import Path

def show():
    st.title("📊 Historique des Prédictions")

    # Configuration sécurisée
    DATA_DIR = os.getenv("DATA_DIR", "data")
    PREDICTIONS_FILE = os.path.join(DATA_DIR, "manager_predictions.json")

    # Vérification d'authentification sécurisée
    if not st.session_state.get('authenticated', False):
        st.error("🔒 Veuillez vous connecter pour accéder à cette page")
        return

    if st.session_state.get('role') != "manager":
        st.warning("⛔ Cette page est réservée aux managers")
        return

    # Charger les données de manière sécurisée
    def load_predictions():
        """Charge les prédictions avec gestion d'erreurs"""
        try:
            # Vérifier que le dossier existe
            os.makedirs(DATA_DIR, exist_ok=True)
            
            if not os.path.exists(PREDICTIONS_FILE):
                return []
                
            with open(PREDICTIONS_FILE, "r", encoding='utf-8') as f:
                predictions = json.load(f)
                return predictions if isinstance(predictions, list) else []
                
        except json.JSONDecodeError:
            st.error("❌ Erreur de format dans le fichier de prédictions")
            return []
        except Exception as e:
            st.error(f"❌ Erreur lors du chargement des prédictions: {str(e)}")
            return []

    # Chargement des données
    predictions = load_predictions()

    # Filtrer pour ce manager
    manager_predictions = [
        p for p in predictions 
        if p.get("manager") == st.session_state.get("username")
    ]

    if not manager_predictions:
        st.info("🧾 Vous n'avez encore effectué aucune prédiction")
        return

    # Création du DataFrame avec gestion d'erreurs
    try:
        df_data = []
        for pred in manager_predictions:
            prediction_data = pred.get("prediction", {})
            churn_value = prediction_data.get("Churn", "No")
            probability = prediction_data.get("Probability", 0)
            
            df_data.append({
                "Client": pred.get("customer_id", "N/A"),
                "Date": pred.get("timestamp", "N/A"),
                "Prédiction": "À risque" if churn_value == "Yes" else "Stable",
                "Probabilité": f"{float(probability) * 100:.1f}%",
                "Score": float(probability)  # Pour le tri
            })
        
        df = pd.DataFrame(df_data)
        
        # Conversion des dates avec gestion d'erreurs
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        
    except Exception as e:
        st.error(f"❌ Erreur lors du traitement des données: {str(e)}")
        return

    # Sidebar : filtres
    st.sidebar.header("🎛️ Filtres")
    
    # Filtre par type de prédiction
    prediction_filter = st.sidebar.selectbox(
        "Type de prédiction", 
        ["Toutes", "À risque", "Stable"]
    )

    # Filtre par période (si des dates valides existent)
    if not df["Date"].isna().all():
        min_date = df["Date"].min()
        max_date = df["Date"].max()
        
        date_range = st.sidebar.date_input(
            "Période",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )
        
        if len(date_range) == 2:
            start_date, end_date = date_range
            df = df[
                (df["Date"] >= pd.Timestamp(start_date)) & 
                (df["Date"] <= pd.Timestamp(end_date))
            ]

    # Appliquer le filtre de prédiction
    if prediction_filter != "Toutes":
        df = df[df["Prédiction"] == prediction_filter]

    # Vérifier s'il reste des données après filtrage
    if df.empty:
        st.info("🔍 Aucune prédiction ne correspond aux filtres sélectionnés")
        return

    # Métriques de résumé
    st.subheader("📈 Résumé des Prédictions")
    
    col1, col2, col3 = st.columns(3)
    total = len(df)
    risque = len(df[df["Prédiction"] == "À risque"])
    taux_risque = (risque / total * 100) if total > 0 else 0
    
    col1.metric("📌 Total prédictions", total)
    col2.metric("🚨 Clients à risque", risque)
    col3.metric("📊 Taux de risque", f"{taux_risque:.1f}%")

    # Graphique en camembert
    if total > 0:
        st.subheader("📉 Répartition des prédictions")
        
        try:
            pred_counts = df["Prédiction"].value_counts()
            
            fig, ax = plt.subplots(figsize=(8, 6))
            colors = ["#ff6b6b", "#51cf66"]  # Rouge pour risque, Vert pour stable
            
            wedges, texts, autotexts = ax.pie(
                pred_counts.values,
                labels=pred_counts.index,
                autopct='%1.1f%%',
                colors=colors,
                startangle=90,
                textprops={'fontsize': 12}
            )
            
            # Améliorer l'apparence des pourcentages
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
            
            ax.axis('equal')
            plt.tight_layout()
            
            st.pyplot(fig)
            
        except Exception as e:
            st.warning("⚠️ Impossible de générer le graphique")

    # Tableau détaillé
    st.subheader("📋 Détails des prédictions")
    
    # Trier par score de probabilité (du plus risqué au moins risqué)
    df_display = df.sort_values("Score", ascending=False).drop("Score", axis=1)
    
    # Style conditionnel pour le tableau
    def style_predictions(row):
        styles = []
        for value in row:
            if value == "À risque":
                styles.append('background-color: #ff6b6b; color: white; font-weight: bold;')
            elif value == "Stable":
                styles.append('background-color: #51cf66; color: white; font-weight: bold;')
            else:
                styles.append('')
        return styles
    
    styled_df = df_display.style.apply(style_predictions, axis=1, subset=["Prédiction"])
    
    # Affichage du tableau
    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True,
        height=400
    )

    # Export des données
    st.subheader("📤 Export des données")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("💾 Exporter en CSV", use_container_width=True):
            try:
                csv_data = df_display.to_csv(index=False, encoding='utf-8')
                
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"predictions_{st.session_state.username}_{timestamp}.csv"
                
                st.download_button(
                    label="📥 Télécharger CSV",
                    data=csv_data,
                    file_name=filename,
                    mime="text/csv",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"❌ Erreur lors de l'export: {str(e)}")
    
    with col2:
        if st.button("🔄 Actualiser les données", use_container_width=True):
            st.rerun()

    with st.expander("ℹ️ Informations sur les données"):
        st.markdown("""
        **À propos des prédictions :**
        - **À risque** : Client avec une probabilité élevée de résiliation
        - **Stable** : Client avec une faible probabilité de résiliation
        - **Probabilité** : Score de confiance de la prédiction (0-100%)
        
        **Utilisation recommandée :**
        - Contactez les clients "À risque" pour des offres de fidélisation
        - Analysez les motifs communs parmi les clients à risque
        - Utilisez les filtres pour cibler des segments spécifiques
        """)

if __name__ == "__main__":
    # Simulation pour tester
    st.session_state.authenticated = True
    st.session_state.role = "manager"
    st.session_state.username = "test_manager"
    show()