import streamlit as st
import json
import pandas as pd

def show():
    st.title("👔 Administration")
    
    if st.session_state.role != "admin":
        st.error("Accès réservé aux administrateurs")
        return
    
    # Section 1: Gestion des utilisateurs
    st.header("Gestion des comptes")
    
    with open("users.json", "r") as f:
        users = json.load(f)
    
    # Afficher le tableau des utilisateurs sans les mots de passe
    users_df = pd.DataFrame.from_dict(users, orient='index')
    if 'password' in users_df.columns:
        users_df = users_df.drop(columns=['password'])
    st.dataframe(users_df)
    
    # Section 2: Supprimer un utilisateur
    with st.expander("Supprimer un utilisateur"):
        user_to_delete = st.selectbox(
            "Sélectionner un utilisateur à supprimer",
            [u for u in users.keys() if u != "admin"]  # Empêche de supprimer l'admin principal
        )
        
        if st.button("Supprimer cet utilisateur", type="primary"):
            del users[user_to_delete]
            with open("users.json", "w") as f:
                json.dump(users, f, indent=4)
            st.success(f"Utilisateur {user_to_delete} supprimé avec succès!")
            st.rerun()
    
    # Section 3: Statistiques système
    st.header("Statistiques")
    
    try:
        with open("user_feedbacks.json", "r") as f:
            feedbacks = json.load(f)
        nb_predictions = len(feedbacks)
    except:
        nb_predictions = 0
    
    col1, col2 = st.columns(2)
    col1.metric("Nombre d'utilisateurs", len(users))
    col2.metric("Prédictions effectuées", nb_predictions)
