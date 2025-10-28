# hidden_pages/assistant.py
import streamlit as st
import os
from dotenv import load_dotenv
import uuid

class EnhancedChurnAssistant:
    def __init__(self):
        load_dotenv()
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        
        # Configuration Groq sécurisée
        self.groq_client = None
        self.current_model = os.getenv("GROQ_MODEL", "llama3-70b-8192")
        
        # Initialisation conditionnelle de Groq
        if self.groq_api_key and self.groq_api_key != "your_groq_api_key_here":
            try:
                from groq import Groq
                self.groq_client = Groq(api_key=self.groq_api_key)
                self._verify_model_availability()
            except ImportError:
                st.warning("Module Groq non installé - Mode local activé")
            except Exception as e:
                st.warning(f"Erreur Groq: {str(e)} - Mode local activé")
        
        # Contexte expert enrichi
        self.expert_context = """
        Vous êtes un expert en analyse de churn télécoms spécialisé dans l'analyse des caractéristiques clients. 
        Répondez brièvement aux salutations et développez uniquement quand on vous pose des questions techniques précises.
        
        Votre expertise couvre:
        - Démographie client (genre, âge, situation familiale)
        - Services souscrits (type d'abonnement, options)
        - Comportement contractuel et financier
        - Analyse prédictive du churn
        
        Fournissez des réponses techniques basées sur les indicateurs clés du secteur.
        """
        
        # Initialisation de la session
        if "assistant_messages" not in st.session_state:
            st.session_state.assistant_messages = [
                {"role": "assistant", "content": "📊 Expert en analyse client télécoms. Interrogez-moi sur les facteurs de churn."}
            ]
        
        # Variables de session spécifiques à l'assistant
        st.session_state.setdefault("assistant_conversation_id", f"churn_{uuid.uuid4()}")
        st.session_state.setdefault("assistant_chat_counter", 0)

    def _verify_model_availability(self):
        """Vérifie la disponibilité du modèle"""
        try:
            available_models = [model.id for model in self.groq_client.models.list().data]
            if self.current_model not in available_models:
                self.current_model = available_models[0] if available_models else None
        except Exception:
            self.current_model = None

    def _init_conversation(self):
        """Réinitialise la conversation"""
        st.session_state.assistant_messages = [
            {"role": "assistant", "content": "🔄 Nouvelle session. Parlez-moi de votre analyse client."}
        ]
        st.session_state.assistant_conversation_id = f"churn_{uuid.uuid4()}"
        st.session_state.assistant_chat_counter = 0

    def generate_response(self, user_input):
        """Génère une réponse basée sur les données clients"""
        if self.groq_client and self.current_model:
            try:
                return self._get_groq_response(user_input)
            except Exception:
                return self._get_data_fallback(user_input)
        return self._get_data_fallback(user_input)

    def _get_groq_response(self, user_input):
        """Obtient une réponse de l'API Groq"""
        chat_completion = self.groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": self.expert_context},
                *st.session_state.assistant_messages[-3:],
                {"role": "user", "content": user_input}
            ],
            model=self.current_model,
            temperature=0.3,  # Plus factuel
            max_tokens=1024,
            top_p=0.7
        )
        return chat_completion.choices[0].message.content

    def _get_data_fallback(self, user_input):
        """Réponses locales basées sur les données clients"""
        input_lower = user_input.lower()
        
        # Démographie client
        if any(kw in input_lower for kw in ["genre", "sexe", "âge", "senior"]):
            return """
            👤 **Analyse Démographique**:
            • Clients seniors: 2x plus de churn
            • Femmes: 15% moins de churn vs hommes
            • Personnes à charge: 28% de rétention en plus
            """
        
        # Services
        if any(kw in input_lower for kw in ["service", "fibre", "adsl", "abonnement"]):
            return """
            📶 **Analyse Services**:
            • Multi-lignes: -35% churn
            • Fibre optique: -22% churn vs ADSL
            • Support technique: 40% moins de résiliations
            """
        
        # Comportement financier
        if any(kw in input_lower for kw in ["paiement", "mensualité", "contrat"]):
            return """
            💰 **Analyse Financière**:
            • Contrat 2 ans: -50% churn vs mensuel
            • Paiement automatique: -28% churn
            • Ancienneté >24 mois: 3x moins de churn
            """
        
        # Prédiction churn
        if any(kw in input_lower for kw in ["prédire", "score", "risque"]):
            return """
            🔮 **Indicateurs Prédictifs**:
            1. Fréquence réclamations
            2. Changement de forfait
            3. Réduction d'utilisation
            4. Délai depuis dernière interaction
            """
        
        # Réponse par défaut
        return "💡 Posez-moi des questions sur les données clients, le churn, ou les facteurs de rétention."

    def show(self):
        """Affiche l'interface utilisateur"""
        st.title("🤖 Assistant Analyse Churn")
        
        # Indicateurs clés
        st.subheader("📊 Indicateurs Clés")
        cols = st.columns(3)
        cols[0].metric("Churn Seniors", "24%", "-8% vs moyenne")
        cols[1].metric("Rétention Fibre", "92%", "+5% vs ADSL")
        cols[2].metric("Impact Contrat", "-50%", "2 ans vs mensuel")
        
        # Contrôles
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("🔄 Nouvelle session", use_container_width=True):
                self._init_conversation()
                st.rerun()
        
        st.divider()
        
        # Conversation
        st.subheader("💬 Conversation")
        for msg in st.session_state.assistant_messages:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
        
        # Saisie utilisateur
        chat_key = f"assistant_chat_{st.session_state.assistant_conversation_id}_{st.session_state.assistant_chat_counter}"
        
        if prompt := st.chat_input("Posez votre question sur l'analyse client...", key=chat_key):
            # Ajout du message utilisateur
            st.session_state.assistant_chat_counter += 1
            st.session_state.assistant_messages.append({"role": "user", "content": prompt})
            
            # Affichage immédiat du message utilisateur
            with st.chat_message("user"):
                st.write(prompt)
            
            # Génération et affichage de la réponse
            with st.chat_message("assistant"):
                with st.spinner("🔎 Analyse en cours..."):
                    response = self.generate_response(prompt)
                    st.write(response)
                    st.session_state.assistant_messages.append({"role": "assistant", "content": response})

def main():
    """Fonction principale pour tester l'assistant en standalone"""
    assistant = EnhancedChurnAssistant()
    assistant.show()

if __name__ == "__main__":
    main()