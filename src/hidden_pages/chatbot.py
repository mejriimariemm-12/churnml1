import os
import glob
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st

# Import sécurisé avec gestion d'erreurs
try:
    from langchain_community.document_loaders import PyPDFLoader, CSVLoader
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_community.vectorstores import FAISS
    from langchain_groq import ChatGroq
    from langchain.chains import RetrievalQA
    from langchain.document_loaders.merge import MergedDataLoader
    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    st.error(f"❌ Modules LangChain manquants: {str(e)}")
    LANGCHAIN_AVAILABLE = False

# Configuration sécurisée
load_dotenv()

# Chemins sécurisés via variables d'environnement
DATA_DIR = os.getenv("DATA_DIR", "data")
KNOWLEDGE_DIR = os.getenv("KNOWLEDGE_DIR", "knowledge_docs")
MODELS_DIR = os.getenv("MODELS_DIR", "models")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama3-8b-8192")

def setup_data_environment():
    """Crée les dossiers nécessaires de manière sécurisée"""
    try:
        os.makedirs(KNOWLEDGE_DIR, exist_ok=True)
        os.makedirs(DATA_DIR, exist_ok=True)
        os.makedirs(MODELS_DIR, exist_ok=True)
        
        # Vérification des dépendances
        if not LANGCHAIN_AVAILABLE:
            st.error("❌ Les modules LangChain ne sont pas disponibles. Installez-les avec: pip install langchain-community langchain-huggingface langchain-groq")
            st.stop()
            
        # Vérification de la clé API
        if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
            st.error("""
            ❌ GROQ_API_KEY manquante ou non configurée.
            
            🔧 Configuration requise:
            1. Créez un fichier `.env`
            2. Ajoutez: GROQ_API_KEY=votre_clé_réelle_ici
            3. Redémarrez l'application
            """)
            st.stop()

        # Vérification des fichiers de données
        pdf_files = glob.glob(os.path.join(KNOWLEDGE_DIR, "*.pdf"))
        if len(pdf_files) == 0:
            st.warning(f"""
            ⚠️ Aucun PDF trouvé dans '{KNOWLEDGE_DIR}'. 
            
            📥 Vous pouvez:
            • Ajouter des PDFs dans le dossier '{KNOWLEDGE_DIR}'
            • Ou utiliser l'uploader ci-dessous
            """)

        csv_path = os.path.join(DATA_DIR, "Telco-Customer-Churn.csv")
        if not os.path.exists(csv_path):
            st.warning(f"⚠️ Fichier CSV manquant: {csv_path}")
            
        return True
        
    except Exception as e:
        st.error(f"❌ Erreur lors de l'initialisation: {str(e)}")
        st.stop()

class TelecomChurnChatbot:
    def __init__(self):
        self.vectorstore = None
        self.qa_chain = None
        self.initialized = False

    def load_data(self, pdf_dir=KNOWLEDGE_DIR, csv_path=None):
        """Charge les documents de manière sécurisée"""
        try:
            pdf_files = glob.glob(os.path.join(pdf_dir, "*.pdf"))
            loaders = []
            
            # Chargement des PDFs
            for pdf in pdf_files:
                try:
                    loader = PyPDFLoader(pdf)
                    loaders.append(loader)
                except Exception as e:
                    st.warning(f"⚠️ Impossible de charger {pdf}: {str(e)}")
                    continue
            
            # Chargement du CSV si disponible
            if csv_path and os.path.exists(csv_path):
                try:
                    csv_loader = CSVLoader(file_path=csv_path)
                    loaders.append(csv_loader)
                except Exception as e:
                    st.warning(f"⚠️ Impossible de charger le CSV: {str(e)}")
            
            if not loaders:
                raise ValueError("Aucun document valide trouvé")
                
            merged_loader = MergedDataLoader(loaders=loaders)
            documents = merged_loader.load()
            
            st.success(f"✅ {len(documents)} documents chargés avec succès")
            return documents
            
        except Exception as e:
            st.error(f"❌ Erreur lors du chargement des données: {str(e)}")
            raise

    def preprocess_data(self, documents):
        """Prétraite les documents"""
        try:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len
            )
            chunks = splitter.split_documents(documents)
            st.success(f"✅ Documents divisés en {len(chunks)} chunks")
            return chunks
        except Exception as e:
            st.error(f"❌ Erreur lors du prétraitement: {str(e)}")
            raise

    def create_vectorstore(self, chunks):
        """Crée le vectorstore"""
        try:
            embedding_model = HuggingFaceEmbeddings(
                model_name='all-MiniLM-L6-v2',
                model_kwargs={'device': 'cpu'}
            )
            self.vectorstore = FAISS.from_documents(chunks, embedding_model)
            st.success("✅ Base vectorielle créée avec succès")
            return self.vectorstore
        except Exception as e:
            st.error(f"❌ Erreur lors de la création du vectorstore: {str(e)}")
            raise

    def initialize_rag(self):
        """Initialise le système RAG"""
        try:
            llm = ChatGroq(
                api_key=GROQ_API_KEY,
                model=GROQ_MODEL,
                temperature=0.3
            )

            self.qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(search_kwargs={"k": 3}),
                return_source_documents=True
            )
            
            self.initialized = True
            st.success("✅ Système RAG initialisé avec succès")
            
        except Exception as e:
            st.error(f"❌ Erreur lors de l'initialisation RAG: {str(e)}")
            raise

    def query(self, question):
        """Interroge le chatbot"""
        if not self.initialized or not self.qa_chain:
            raise ValueError("Chatbot non initialisé")

        try:
            result = self.qa_chain({"query": question})

            # Extraction sécurisée des sources
            sources = set()
            for doc in result.get('source_documents', []):
                source_path = doc.metadata.get('source', '')
                if source_path:
                    sources.add(os.path.basename(source_path))

            response = {
                "answer": result['result'],
                "sources": list(sources)
            }
            return response
            
        except Exception as e:
            st.error(f"❌ Erreur lors de la requête: {str(e)}")
            return {
                "answer": "Désolé, une erreur s'est produite lors du traitement de votre question.",
                "sources": []
            }

def initialize_chatbot():
    """Initialise le chatbot avec gestion d'erreurs"""
    try:
        with st.spinner("🔧 Initialisation du chatbot..."):
            chatbot = TelecomChurnChatbot()
            
            csv_path = os.path.join(DATA_DIR, "Telco-Customer-Churn.csv")
            documents = chatbot.load_data(
                pdf_dir=KNOWLEDGE_DIR,
                csv_path=csv_path if os.path.exists(csv_path) else None
            )
            
            chunks = chatbot.preprocess_data(documents)
            chatbot.create_vectorstore(chunks)
            chatbot.initialize_rag()

            return chatbot
            
    except Exception as e:
        st.error(f"❌ Échec de l'initialisation: {str(e)}")
        return None

def main():
    st.set_page_config(
        page_title="Chatbot Expert Churn Télécom",
        page_icon="🤖",
        layout="wide"
    )

    # Initialisation de l'environnement
    setup_data_environment()

    # Initialisation du chatbot
    if 'chatbot' not in st.session_state:
        st.session_state.chatbot = initialize_chatbot()
        st.session_state.messages = []
        
        if not st.session_state.chatbot:
            st.stop()

    # Header
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("🤖 Chatbot Expert Churn Télécom")
        st.markdown(f"*Modèle: {GROQ_MODEL}*")
    with col2:
        if st.button("🔄 Réinitialiser", use_container_width=True):
            for key in ['chatbot', 'messages']:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

    # Section d'information
    st.markdown("""
    ### 💡 Exemples de questions :
    - **Analyse** : Quelles sont les principales causes de churn ?
    - **Données** : Comment interpréter la variable 'TotalCharges' ?
    - **Stratégie** : Quelles stratégies de rétention sont efficaces ?
    - **Prédiction** : Quels clients ont le plus de risque de churn ?
    """)

    # Upload de documents
    with st.expander("📥 Gérer les documents", expanded=False):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            uploaded_pdfs = st.file_uploader(
                "Ajouter des documents PDF",
                type="pdf",
                accept_multiple_files=True,
                help="Format accepté: PDF uniquement"
            )
            
        with col2:
            if st.button("📋 Lister les documents", use_container_width=True):
                pdf_files = glob.glob(os.path.join(KNOWLEDGE_DIR, "*.pdf"))
                if pdf_files:
                    st.write("**Documents disponibles:**")
                    for pdf in pdf_files:
                        st.write(f"- {os.path.basename(pdf)}")
                else:
                    st.info("Aucun document PDF trouvé")
        
        if uploaded_pdfs:
            success_count = 0
            for pdf in uploaded_pdfs:
                try:
                    file_path = os.path.join(KNOWLEDGE_DIR, pdf.name)
                    with open(file_path, "wb") as f:
                        f.write(pdf.getbuffer())
                    success_count += 1
                except Exception as e:
                    st.error(f"Erreur avec {pdf.name}: {str(e)}")
            
            if success_count > 0:
                st.success(f"✅ {success_count} fichier(s) ajouté(s) avec succès")
                st.info("🔄 Redémarrage nécessaire pour prendre en compte les nouveaux documents")
                if st.button("Redémarrer maintenant"):
                    if 'chatbot' in st.session_state:
                        del st.session_state.chatbot
                    st.rerun()

    # Historique de conversation
    st.divider()
    st.subheader("💬 Conversation")

    # Affichage des messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
        if msg.get("sources"):
            with st.expander("📚 Sources utilisées"):
                for src in msg["sources"]:
                    st.write(f"- {src}")

    # Saisie utilisateur
    if prompt := st.chat_input("Posez votre question sur le churn télécom..."):
        # Ajout du message utilisateur
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)

        # Génération de la réponse
        with st.chat_message("assistant"):
            try:
                with st.spinner("🔍 Analyse en cours..."):
                    response = st.session_state.chatbot.query(prompt)
                
                # Affichage de la réponse
                st.markdown(response['answer'])
                
                # Affichage des sources
                if response['sources']:
                    with st.expander("📚 Sources utilisées"):
                        for src in response['sources']:
                            st.write(f"- {src}")
                
                # Sauvegarde dans l'historique
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response['answer'],
                    "sources": response['sources']
                })
                
            except Exception as e:
                error_msg = "❌ Désolé, une erreur s'est produite. Veuillez réessayer."
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": error_msg,
                    "sources": []
                })

if __name__ == "__main__":
    main()