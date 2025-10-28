import pandas as pd
import streamlit as st
import joblib
from pydantic import BaseModel, field_validator
from typing import Optional, Literal
from datetime import datetime, timedelta
import json
import os
import time
import matplotlib.pyplot as plt
from random import randint
import uuid
import seaborn as sns
from dotenv import load_dotenv

# Chargement des variables d'environnement
load_dotenv()

# Configuration sécurisée des fichiers
DATA_DIR = os.getenv("DATA_DIR", "data")
MODELS_DIR = os.getenv("MODELS_DIR", "models")

# Chemins sécurisés
NOTIFICATIONS_FILE = os.path.join(DATA_DIR, "notifications.json")
FEEDBACK_FILE = os.path.join(DATA_DIR, "user_feedbacks.json")
ARCHIVED_OFFERS_FILE = os.path.join(DATA_DIR, "archived_offers.json")
OFFERS_FILE = os.path.join(DATA_DIR, "offers.json")
PREDICTIONS_FILE = os.path.join(DATA_DIR, "manager_predictions.json")
CALLBACKS_FILE = os.path.join(DATA_DIR, "callback_requests.json")
MODEL_PATH = os.path.join(MODELS_DIR, "best_model_LogisticRegression.pkl")
DATA_PATH = os.path.join(DATA_DIR, "Telco-Customer-Churn.csv")

class CustomerDatabase:
    def __init__(self, csv_path):
        try:
            self.df = pd.read_csv(csv_path)
            self._preprocess_data()
        except Exception as e:
            st.error(f"Erreur lors du chargement de la base de données: {str(e)}")
            self.df = pd.DataFrame()
    
    def _preprocess_data(self):
        if self.df.empty:
            return
            
        self.df['TotalCharges'] = pd.to_numeric(self.df['TotalCharges'], errors='coerce')
        self.df['TotalCharges'].fillna(self.df['MonthlyCharges'] * self.df['tenure'], inplace=True)
        self.df['username'] = self.df.apply(
            lambda row: f"{str(row['FirstName']).lower()}.{str(row['LastName']).lower()}" 
            if pd.notna(row['FirstName']) and pd.notna(row['LastName']) 
            else None, axis=1
        )
    
    def get_customer(self, customer_id):
        if self.df.empty:
            return None
        customer = self.df[self.df['customerID'] == customer_id]
        return None if customer.empty else customer.iloc[0].to_dict()
    
    def get_customer_by_username(self, username):
        if self.df.empty:
            return None
        customer = self.df[self.df['username'] == username]
        return None if customer.empty else customer.iloc[0].to_dict()
    
    def get_all_customers(self):
        return self.df if not self.df.empty else pd.DataFrame()

def init_data_files():
    """Initialise les fichiers de données de manière sécurisée"""
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        os.makedirs(MODELS_DIR, exist_ok=True)
        
        for file in [FEEDBACK_FILE, OFFERS_FILE, PREDICTIONS_FILE, CALLBACKS_FILE, ARCHIVED_OFFERS_FILE]:
            if not os.path.exists(file):
                with open(file, "w", encoding='utf-8') as f:
                    json.dump([], f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        st.error(f"Erreur lors de l'initialisation des fichiers: {str(e)}")
        return False

def save_json_file(filename, data):
    """Sauvegarde sécurisée des fichiers JSON"""
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        st.error(f"Erreur lors de la sauvegarde: {str(e)}")
        return False

def load_feedbacks():
    """Charge les feedbacks de manière sécurisée"""
    try:
        with open(FEEDBACK_FILE, "r", encoding='utf-8') as f:
            feedbacks = json.load(f)
            return [f for f in feedbacks if f.get("feedback_type") is not None]
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    except Exception as e:
        return []

def save_feedback(username, feedback_type=None, rating=None, custom_feedback=None, 
                 churn_result=None, prediction_probability=None, services=None,
                 offer_evaluation=None, offer_id=None, preferences_sent=False):
    """Sauvegarde sécurisée des feedbacks"""
    feedbacks = load_feedbacks()
    
    new_feedback = {
        "username": username,
        "feedback_type": feedback_type,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    
    # Ajout conditionnel des champs
    optional_fields = {
        "custom_feedback": custom_feedback,
        "rating": rating,
        "churn_result": churn_result,
        "prediction_probability": prediction_probability,
        "services": services,
        "offer_evaluation": offer_evaluation,
        "offer_id": offer_id
    }
    
    for field, value in optional_fields.items():
        if value is not None:
            new_feedback[field] = value
            
    if preferences_sent:
        new_feedback["preferences_sent"] = True
    
    feedbacks.append(new_feedback)
    return save_json_file(FEEDBACK_FILE, feedbacks)

def load_offers():
    """Charge les offres avec vérification des offres planifiées"""
    try:
        with open(OFFERS_FILE, "r", encoding='utf-8') as f:
            offers = json.load(f)
            
        now = datetime.now()
        updated = False
        
        for offer in offers:
            if offer.get("status") == "scheduled":
                scheduled_time = datetime.strptime(
                    offer["offer_details"]["scheduled_time"], 
                    "%Y-%m-%d %H:%M:%S"
                )
                if now >= scheduled_time:
                    offer["status"] = "pending"
                    updated = True
        
        if updated:
            save_json_file(OFFERS_FILE, offers)
        
        return offers
    except Exception as e:
        return []

def notify_manager(message, priority="medium", category=None):
    """Notification sécurisée pour le manager"""
    try:
        with open(CALLBACKS_FILE, "r", encoding='utf-8') as f:
            notifications = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        notifications = []
    
    new_notification = {
        "notification_id": str(uuid.uuid4()),
        "message": message,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "priority": priority,
        "category": category,
        "read": False
    }
    
    notifications.append(new_notification)
    return save_json_file(CALLBACKS_FILE, notifications)

def save_offer(customer_id, offer_details, manager_username, status="pending"):
    """Sauvegarde sécurisée d'une offre"""
    offers = load_offers()
    new_offer = {
        "customer_id": customer_id,
        "manager": manager_username,
        "offer_details": offer_details,
        "status": status,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "response_timestamp": None,
        "churn_prediction": offer_details.get("churn_prediction"),
        "targeted_services": offer_details.get("targeted_services", []),
        "effectiveness": None,
        "evaluation": None,
        "evaluation_timestamp": None,
        "id": str(uuid.uuid4()),
        "attempt": 1
    }
    
    offers.append(new_offer)
    return save_json_file(OFFERS_FILE, offers)

def update_offer_status(customer_id, offer_id, new_status, rejection_reason=None, additional_data=None, db=None):
    """Met à jour le statut d'une offre de manière sécurisée"""
    try:
        with open(OFFERS_FILE, "r", encoding='utf-8') as f:
            offers = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        offers = []

    updated = False
    
    for offer in offers:
        if offer["customer_id"] == customer_id and offer["id"] == offer_id:
            offer["status"] = new_status
            offer["response_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            if new_status == "rejected":
                offer["rejection_details"] = {
                    "reason": rejection_reason,
                    "additional_data": additional_data or {}
                }
                offer["attempt"] = offer.get("attempt", 1)
            
            updated = True
            break
    
    if updated:
        success = save_json_file(OFFERS_FILE, offers)
        if success:
            notify_manager(
                message=f"Le client {customer_id} a {new_status} votre offre",
                priority="high",
                category="offer_update"
            )
        return success
    
    return False

def create_callback_request(customer_id, manager_id, details, priority="medium", 
                          offer_ref=None, callback_time=None, customer_data=None):
    """Crée une demande de rappel sécurisée"""
    callback_data = {
        "callback_id": str(uuid.uuid4()),
        "customer_id": customer_id,
        "manager": manager_id,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "details": details,
        "priority": priority,
        "status": "pending",
        "offer_ref": offer_ref,
        "callback_time": callback_time,
        "customer_data": customer_data or {},
        "read": False
    }
    
    try:
        with open(CALLBACKS_FILE, "r", encoding='utf-8') as f:
            callbacks = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        callbacks = []
    
    callbacks.append(callback_data)
    return save_json_file(CALLBACKS_FILE, callbacks)

def update_offer_evaluation(offer_id, evaluation_data):
    """Met à jour l'évaluation d'une offre"""
    offers = load_offers()
    updated = False
    
    for offer in offers:
        if "id" in offer and offer["id"] == offer_id:
            offer["evaluation"] = evaluation_data["evaluation"]
            offer["evaluation_comment"] = evaluation_data.get("comment", "")
            offer["evaluation_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            evaluation_mapping = {
                "very_satisfied": "highly_effective",
                "satisfied": "effective",
                "neutral": "partially_effective",
                "disappointed": "reserved_acceptance"
            }
            offer["effectiveness"] = evaluation_mapping.get(evaluation_data["evaluation"], "partially_effective")
            
            updated = True
            break
    
    if updated:
        return save_json_file(OFFERS_FILE, offers)
    return False

def get_customer_offers(customer_id):
    """Récupère les offres d'un client"""
    offers = load_offers()
    return [offer for offer in offers if offer["customer_id"] == customer_id]

def get_manager_offers(manager_username):
    """Récupère les offres d'un manager"""
    offers = load_offers()
    return [offer for offer in offers if offer["manager"] == manager_username]

def save_prediction(manager_username, customer_id, prediction_result):
    """Sauvegarde sécurisée des prédictions"""
    try:
        with open(PREDICTIONS_FILE, "r", encoding='utf-8') as f:
            predictions = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        predictions = []
    
    new_prediction = {
        "manager": manager_username,
        "customer_id": customer_id,
        "prediction": prediction_result,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    predictions.append(new_prediction)
    return save_json_file(PREDICTIONS_FILE, predictions)

def get_manager_predictions(manager_username):
    """Récupère les prédictions d'un manager"""
    try:
        with open(PREDICTIONS_FILE, "r", encoding='utf-8') as f:
            predictions = json.load(f)
        return [p for p in predictions if p["manager"] == manager_username]
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def determine_callback_priority(customer_data):
    """Détermine la priorité basée sur des métriques objectives"""
    if not customer_data:
        return 'medium'
    
    priority_score = 0
    
    # Risque de churn
    churn_prob = customer_data.get('churn_probability', 0)
    if churn_prob > 0.7:
        priority_score += 40
    elif churn_prob > 0.5:
        priority_score += 25
    elif churn_prob > 0.3:
        priority_score += 10
    
    # Valeur client
    monthly_charges = customer_data.get('MonthlyCharges', 0)
    if monthly_charges > 100:
        priority_score += 30
    elif monthly_charges > 70:
        priority_score += 20
    elif monthly_charges > 50:
        priority_score += 10
    
    # Ancienneté
    tenure = customer_data.get('tenure', 0)
    if tenure > 24:
        priority_score += 30
    elif tenure > 12:
        priority_score += 15
    
    # Découpage des priorités
    if priority_score >= 70:
        return 'high'
    elif priority_score >= 40:
        return 'medium'
    else:
        return 'low'

def save_callback_request(customer_id, manager_username, request_details):
    """Sauvegarde sécurisée d'une demande de rappel"""
    try:
        customer_df = pd.read_csv(DATA_PATH)
        customer_data = customer_df[customer_df['customerID'] == customer_id].iloc[0].to_dict()
        churn_prob = predict_churn(customer_data)['Probability']
    except:
        customer_data = {}
        churn_prob = 0

    try:
        with open(CALLBACKS_FILE, "r", encoding='utf-8') as f:
            requests = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        requests = []
    
    # Détermination de la priorité
    priority_data = {
        'churn_probability': churn_prob,
        'MonthlyCharges': customer_data.get('MonthlyCharges', 0),
        'tenure': customer_data.get('tenure', 0)
    }
    priority = determine_callback_priority(priority_data)

    # Gestion VIP
    is_vip = "VIP" in request_details
    
    new_request = {
        "callback_id": str(uuid.uuid4()),
        "customer_id": customer_id,
        "manager": manager_username,
        "details": request_details,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending",
        "read": False,
        "priority": "vip" if is_vip else priority,
        "priority_factors": priority_data,
        "vip_code": f"VIP-{customer_id[:4]}-{randint(1000,9999)}" if is_vip else None
    }
    
    requests.append(new_request)
    return save_json_file(CALLBACKS_FILE, requests)

def get_pending_callbacks(manager_username=None):
    """Récupère les rappels en attente"""
    try:
        with open(CALLBACKS_FILE, 'r', encoding='utf-8') as f:
            callbacks = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

    pending_callbacks = []
    for cb in callbacks:
        try:
            if cb.get('status', '').lower() != 'pending':
                continue
                
            if manager_username and cb.get('manager', '').lower() not in [manager_username.lower(), 'auto-assign']:
                continue
            
            pending_callbacks.append({
                'callback_id': cb.get('callback_id', str(uuid.uuid4())),
                'customer_id': cb.get('customer_id'),
                'manager': cb.get('manager'),
                'timestamp': cb.get('timestamp'),
                'details': cb.get('details', ''),
                'priority': cb.get('priority', 'medium'),
                'callback_time': cb.get('callback_time')
            })
            
        except Exception:
            continue

    return sorted(
        pending_callbacks,
        key=lambda x: (
            {'vip': 0, 'high': 1, 'medium': 2, 'low': 3}.get(x.get('priority', 'medium'), 3),
            x['timestamp']
        )
    )

def get_processed_callbacks(manager_username):
    """Récupère les rappels traités"""
    try:
        with open(CALLBACKS_FILE, 'r', encoding='utf-8') as f:
            callbacks = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

    processed = []
    for cb in callbacks:
        if cb.get('status', '').lower() == 'completed':
            if not manager_username or cb.get('manager', '').lower() == manager_username.lower():
                processed.append({
                    'callback_id': cb.get('callback_id', str(uuid.uuid4())),
                    'customer_id': cb.get('customer_id', 'inconnu'),
                    'manager': cb.get('manager', 'system'),
                    'timestamp': cb.get('timestamp', datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    'processed_timestamp': cb.get('processed_timestamp', 'Date inconnue'),
                    'details': cb.get('details', ''),
                    'priority': cb.get('priority', 'medium'),
                    'response': cb.get('response', 'Aucune réponse enregistrée'),
                    'vip_code': cb.get('vip_code')
                })
    
    return processed

def get_unread_notifications_count(manager_username):
    """Compte les notifications non lues"""
    try:
        with open(CALLBACKS_FILE, "r", encoding='utf-8') as f:
            requests = json.load(f)
        return len([r for r in requests if r.get("manager") == manager_username and not r.get("read", False)])
    except:
        return 0

def mark_notifications_as_read(manager_username):
    """Marque les notifications comme lues"""
    try:
        with open(CALLBACKS_FILE, "r", encoding='utf-8') as f:
            requests = json.load(f)
        
        updated = False
        for request in requests:
            if request.get("manager") == manager_username and not request.get("read", False):
                request["read"] = True
                updated = True
        
        if updated:
            return save_json_file(CALLBACKS_FILE, requests)
        return True
    except:
        return False

def update_callback_status(callback_id, new_status, response_details=None):
    """Met à jour le statut d'un rappel"""
    try:
        with open(CALLBACKS_FILE, 'r+', encoding='utf-8') as f:
            callbacks = json.load(f)
            
            for idx, callback in enumerate(callbacks):
                if callback.get('callback_id') == callback_id:
                    callbacks[idx]['status'] = new_status
                    callbacks[idx]['processed_timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    if response_details:
                        callbacks[idx]['response'] = response_details
                    
                    f.seek(0)
                    json.dump(callbacks, f, ensure_ascii=False, indent=4)
                    f.truncate()
                    return True
        return False
    except Exception as e:
        st.error(f"Erreur lors de la mise à jour: {str(e)}")
        return False

class CustomerData(BaseModel):
    """Modèle Pydantic pour validation des données client"""
    gender: Literal['Male', 'Female']
    SeniorCitizen: int
    Partner: Literal['Yes', 'No']
    Dependents: Literal['Yes', 'No']
    tenure: int
    PhoneService: Literal['Yes', 'No']
    MultipleLines: Literal['Yes', 'No', 'No phone service']
    InternetService: Literal['DSL', 'Fiber optic', 'No']
    OnlineSecurity: Literal['Yes', 'No', 'No internet service']
    OnlineBackup: Literal['Yes', 'No', 'No internet service']
    DeviceProtection: Literal['Yes', 'No', 'No internet service']
    TechSupport: Literal['Yes', 'No', 'No internet service']
    StreamingTV: Literal['Yes', 'No', 'No internet service']
    StreamingMovies: Literal['Yes', 'No', 'No internet service']
    Contract: Literal['Month-to-month', 'One year', 'Two year']
    PaperlessBilling: Literal['Yes', 'No']
    PaymentMethod: Literal[
        'Electronic check', 'Mailed check', 'Bank transfer (automatic)', 'Credit card (automatic)'
    ]
    MonthlyCharges: float
    TotalCharges: Optional[float]
    FirstName: Optional[str]
    LastName: Optional[str]

    @field_validator('SeniorCitizen')
    def senior_citizen_must_be_0_or_1(cls, v):
        if v not in [0, 1]:
            raise ValueError('SeniorCitizen must be 0 or 1')
        return v

    @field_validator('tenure')
    def tenure_must_be_positive(cls, v):
        if v < 0:
            raise ValueError('tenure must be non-negative')
        return v

    @field_validator('MonthlyCharges', 'TotalCharges')
    def charges_must_be_positive(cls, v, info):
        if v is not None and v < 0:
            raise ValueError(f'{info.field_name} must be non-negative')
        return v

def predict_churn(customer_data):
    """Prédit le risque de churn"""
    try:
        input_df = pd.DataFrame([customer_data])
        
        if pd.isna(input_df['TotalCharges']).any():
            input_df['TotalCharges'] = input_df['MonthlyCharges'] * input_df['tenure']

        model = joblib.load(MODEL_PATH)
        prediction = model.predict(input_df)
        prediction_proba = model.predict_proba(input_df)

        result = {
            'Churn': 'Yes' if prediction[0] == 1 else 'No',
            'Probability': prediction_proba[0][1]
        }
        
        save_feedback(
            username=customer_data.get('customerID', 'unknown'),
            churn_result=result['Churn'],
            prediction_probability=result['Probability']
        )
        
        return result
    except Exception as e:
        st.error(f"Erreur lors de la prédiction: {str(e)}")
        return {'Churn': 'No', 'Probability': 0.0}

def detect_active_services(customer_data):
    """Détecte les services actifs du client"""
    services = []
    
    if customer_data.get('PhoneService', 'No') == 'Yes':
        services.append("Téléphonie de base")
        if customer_data.get('MultipleLines', 'No') == 'Yes':
            services.append("Lignes multiples")
    
    internet_service = customer_data.get('InternetService', 'No')
    if internet_service != 'No':
        services.append(f"Internet {internet_service}")
        
        additional_services = {
            'OnlineSecurity': 'Sécurité en ligne',
            'OnlineBackup': 'Sauvegarde en ligne',
            'DeviceProtection': 'Protection appareil',
            'TechSupport': 'Support technique',
            'StreamingTV': 'TV en streaming',
            'StreamingMovies': 'Films en streaming'
        }
        
        for field, service_name in additional_services.items():
            if customer_data.get(field, 'No') == 'Yes':
                services.append(service_name)
    
    return services

def generate_service_specific_offers(service):
    """Génère des offres spécifiques par service"""
    offers = {
        "Téléphonie de base": [
            "Forfait illimité +10% de réduction",
            "Passage à la 5G sans surcoût",
        ],
        "Lignes multiples": [
            "3ème ligne gratuite pendant 6 mois",
            "Réduction 20% sur les lignes supplémentaires",
        ],
        "Internet DSL": [
            "Augmentation débit sans changement de prix",
            "Modem dernier cri offert",
        ],
        "Internet Fiber optic": [
            "Débit symétrique pendant 3 mois",
            "Routeur Wi-Fi 6 offert"
        ],
        "Sécurité en ligne": [
            "Protection complète 1 an offerte",
            "Analyse de vulnérabilité gratuite",
        ],
        "TV en streaming": [
            "3 mois d'abonnement premium offerts",
            "Pack chaînes cinéma à -30%",
        ]
    }
    return offers.get(service, [f"Offre spéciale {service}"])

def generate_offer_suggestions(active_services):
    """Génère des suggestions d'offres"""
    base_offers = [
        "Réduction fidélité 15% sur tous services",
        "Engagement 24 mois = 2 mois offerts",
        "Carte cadeau de 50€ pour parrainage"
    ]
    
    service_offers = []
    for service in active_services:
        service_offers.extend(generate_service_specific_offers(service))
    
    # Offres combinées
    if "Internet Fiber optic" in active_services and "TV en streaming" in active_services:
        service_offers.append("Bundle Fibre+TV à prix fixe 2 ans")
    
    if "Téléphonie de base" in active_services and "Internet DSL" in active_services:
        service_offers.append("Pack Convergent -30%")
    
    return base_offers + service_offers

def get_default_offer_details(offer_type, customer_data):
    """Retourne les détails par défaut d'une offre"""
    if "Internet" in offer_type:
        return f"Offre spéciale pour votre abonnement {customer_data.get('InternetService', 'Internet')}"
    elif "Téléphonie" in offer_type:
        return "Promotion sur votre forfait téléphonique"
    elif "Streaming" in offer_type:
        return "Offre exclusive sur vos services de streaming"
    else:
        return "Décrivez ici les termes de l'offre"

def get_rejection_reasons(offer_type):
    """Retourne les raisons de refus contextuelles"""
    reasons = {
        "default": [
            "Prix trop élevé",
            "Services inadaptés à mes besoins",
            "Engagement trop long",
            "Offre similaire disponible ailleurs"
        ],
        "Internet": [
            "Débit insuffisant",
            "Frais d'installation trop élevés",
        ],
        "Téléphonie": [
            "Forfait data insuffisant",
            "Zones d'appel non couvertes",
        ]
    }
    
    if "Internet" in offer_type:
        return reasons["Internet"] + reasons["default"]
    elif "Téléphonie" in offer_type:
        return reasons["Téléphonie"] + reasons["default"]
    else:
        return reasons["default"]

def show_retention_actions(customer):
    """Affiche les actions de rétention recommandées"""
    st.subheader("💡 Actions Recommandées")
    
    recommendations = []
    
    if customer['Contract'] == 'Month-to-month':
        recommendations.append("🔒 Proposer un contrat à engagement (1 an)")
    
    if 'automatic' not in customer['PaymentMethod']:
        recommendations.append("💳 Inciter au paiement automatique (1 mois offert)")
    
    if customer['tenure'] < 6:
        recommendations.append("🎁 Offrir un bonus de bienvenue")
    
    for rec in recommendations:
        st.write(f"- {rec}")

def show_customer_services(customer):
    """Affiche les services du client"""
    st.subheader("📋 Mes Services Actifs")
    
    active_services = detect_active_services(customer)
    
    if not active_services:
        st.info("Vous n'avez actuellement aucun service actif")
        return
    
    for service in active_services:
        st.write(f"- ✅ {service}")
    
    st.write("\n")
    st.write(f"**Type de contrat:** {customer['Contract']}")
    st.write(f"**Méthode de paiement:** {customer['PaymentMethod']}")
    st.write(f"**Frais mensuels:** ${customer['MonthlyCharges']:.2f}")

def show_personalized_offers(username, db):
    """Affiche les offres personnalisées pour un client"""
    customer = db.get_customer_by_username(username)
    if not customer:
        st.error("Profil client non trouvé")
        return

    customer_id = customer['customerID']
    offers = get_customer_offers(customer_id)

    if not offers:
        st.info("Vous n'avez aucune offre personnalisée pour le moment")
        return

    # Section pour les offres en attente
    pending_offers = [o for o in offers if o.get("status") == "pending"]
    if pending_offers:
        st.subheader("📨 Offres en Attente de Votre Réponse")

        for idx, offer in enumerate(pending_offers):
            offer_id = offer.get('id', str(idx))
            with st.expander(f"Offre du {offer.get('timestamp', 'date inconnue')}", expanded=True):
                if offer.get("rejection_based"):
                    st.info("🎯 Offre spécialement adaptée suite à votre précédent refus")

                offer_details = offer.get("offer_details", {})
                st.write(f"**Type:** {offer_details.get('type', 'Type non spécifié')}")
                st.write(f"**Détails:** {offer_details.get('detail', 'Détails non spécifiés')}")

                # Choix de la réponse
                response = st.radio(
                    "Votre réponse :",
                    options=["Accepter", "Refuser", "Encore indécis"],
                    index=2,
                    key=f"response_{offer_id}"
                )

                # Champs conditionnels
                rejection_reason = None
                callback_requested = False
                callback_details = {}

                if response == "Refuser":
                    rejection_options = get_rejection_reasons(offer_details.get('type', ''))
                    rejection_options.append("Autre (précisez)")
                    rejection_reason = st.selectbox(
                        "Raison du refus",
                        options=rejection_options,
                        key=f"reason_{offer_id}"
                    )

                    callback_requested = st.checkbox(
                        "Demander un rappel téléphonique",
                        value=True,
                        key=f"callback_{offer_id}"
                    )
                    
                    if rejection_reason == "Autre (précisez)":
                         custom_reason = st.text_input(
                          "Veuillez préciser votre raison",
                         key=f"custom_reason_{offer_id}"
                           )
                         if custom_reason:
                              rejection_reason = f"Autre: {custom_reason}"

                    if callback_requested:
                        callback_details = {
                            "preferred_time": st.selectbox(
                                "Plage horaire préférée",
                                options=["Matin", "Après-midi", "Soirée"],
                                key=f"time_{offer_id}"
                            ),
                            "comments": st.text_area(
                                "Commentaires supplémentaires",
                                key=f"comments_{offer_id}"
                            )
                        }

                with st.form(key=f"offer_response_form_{offer_id}"):
                    submitted = st.form_submit_button("Confirmer")

                    if submitted:
                        if response == "Accepter":
                            update_offer_status(
                                customer_id,
                                offer['id'],
                                "accepted",
                                db=db
                            )
                            st.success("Merci d'avoir accepté notre offre !")
                            st.rerun()

                        elif response == "Refuser":
                            additional_data = {
                                "callback_requested": callback_requested,
                                **callback_details
                            } if callback_requested else None

                            update_offer_status(
                                customer_id,
                                offer['id'],
                                "rejected",
                                rejection_reason,
                                additional_data,
                                db=db
                            )
                            st.success("Votre réponse a été enregistrée.")
                            st.rerun()

    # Section historique
    processed_offers = [o for o in offers if o.get("status") in ["accepted", "rejected"]]
    if processed_offers:
        st.subheader("📂 Historique de Vos Offres")

        for offer in processed_offers:
            status = offer.get("status")
            status_color = "green" if status == "accepted" else "red"

            with st.expander(f"Offre du {offer.get('timestamp')} - {status.capitalize()}"):
                st.markdown(f"**Statut :** :{status_color}[{status.capitalize()}]")

                offer_details = offer.get("offer_details", {})
                st.write(f"**Type d'offre:** {offer_details.get('type', 'Non spécifié')}")
                st.write(f"**Détails:** {offer_details.get('detail', 'Non spécifiés')}")

                # Section d'évaluation pour les offres acceptées
                if status == "accepted" and not offer.get("evaluation"):
                    with st.form(key=f"evaluation_form_{offer.get('id')}"):
                        st.write("### Évaluez cette offre")
                        
                        evaluation = st.selectbox(
                            "Comment évaluez-vous cette offre ?",
                            options=[
                                ("very_satisfied", "⭐️⭐️⭐️⭐️⭐️ Très satisfait"),
                                ("satisfied", "⭐️⭐️⭐️⭐️ Satisfait"),
                                ("neutral", "⭐️⭐️⭐️ Neutre"),
                                ("disappointed", "⭐️⭐️ Déçu")
                            ],
                            format_func=lambda x: x[1],
                            key=f"eval_select_{offer.get('id')}"
                        )
                        
                        comment = st.text_area(
                            "Commentaire (facultatif)",
                            key=f"comment_{offer.get('id')}"
                        )
                        
                        submitted = st.form_submit_button("Soumettre l'évaluation")
                        
                        if submitted:
                            evaluation_data = {
                                "evaluation": evaluation[0],
                                "comment": comment
                            }
                            
                            if update_offer_evaluation(offer.get('id'), evaluation_data):
                                st.success("Merci pour votre évaluation !")
                                st.rerun()
                            else:
                                st.error("Une erreur est survenue lors de l'enregistrement")

                # Afficher l'évaluation existante
                elif status == "accepted" and offer.get("evaluation"):
                    st.write("### Votre évaluation")
                    
                    evaluation_text = {
                        "very_satisfied": "⭐️⭐️⭐️⭐️⭐️ Très satisfait",
                        "satisfied": "⭐️⭐️⭐️⭐️ Satisfait",
                        "neutral": "⭐️⭐️⭐️ Neutre",
                        "disappointed": "⭐️⭐️ Déçu"
                    }.get(offer["evaluation"], offer["evaluation"])
                    
                    st.write(f"**Note:** {evaluation_text}")
                    
                    if offer.get("evaluation_comment"):
                        st.write(f"**Commentaire:** {offer['evaluation_comment']}")

                # Afficher les détails de refus
                if status == "rejected" and offer.get("rejection_details"):
                    details = offer["rejection_details"]
                    st.write(f"**Raison du refus :** {details.get('reason')}")
                    if details.get("additional_data", {}).get("callback_requested"):
                        st.info("📞 Vous avez demandé un rappel téléphonique")

def show_service_feedback_form(customer):
    """Affiche le formulaire de feedback sur les services"""
    active_services = detect_active_services(customer)
    
    if not active_services:
        st.info("Aucun service actif trouvé pour ce client")
        return
    
    with st.form(key="service_feedback_form"):
        st.subheader("📝 Feedback sur vos services")
        
        selected_service = st.selectbox("Service concerné", active_services)
        
        feedback_type = st.selectbox("Type de feedback", [
            "Problème technique",
            "Suggestion d'amélioration",
            "Demande d'information",
            "Réclamation",
            "Compliment"
        ])
        
        feedback_details = st.text_area("Détails du feedback")
        
        rating = st.slider("Satisfaction (1-5)", 1, 5, 3)
        
        submitted = st.form_submit_button("Envoyer le feedback")
        
        if submitted:
            save_feedback(
                username=st.session_state.username,
                feedback_type="service_feedback",
                rating=rating,
                custom_feedback=feedback_details,
                services=[selected_service]
            )
            st.success("Merci pour votre feedback! Notre équipe en prendra connaissance.")

def show_customer_analysis(customer, db):
    """Affiche l'analyse d'un client"""
    full_name = f"{customer.get('FirstName', '')} {customer.get('LastName', '')}".strip()
    display_name = full_name if full_name else customer['customerID']
    
    with st.expander(f"📋 Fiche Client: {display_name}", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            if full_name:
                st.metric("Nom complet", full_name)
            st.metric("Genre", customer['gender'])
            st.metric("Senior", "Oui" if customer['SeniorCitizen'] else "Non")
            st.metric("Contrat", customer['Contract'])
            
        with col2:
            st.metric("Ancienneté", f"{customer['tenure']} mois")
            st.metric("Paiement", customer['PaymentMethod'])
            st.metric("Charges", f"${customer['MonthlyCharges']:.2f}/mois")
    
    active_services = detect_active_services(customer)
    if active_services:
        st.write("**Services actifs:** " + ", ".join(active_services))
    
    if st.session_state.role == "manager":
        if st.button("🔮 Prédire le risque de churn", type="primary"):
            with st.spinner("Analyse en cours..."):
                try:
                    result = predict_churn(customer)
                    save_prediction(st.session_state.username, customer['customerID'], result)
                    
                    if result['Churn'] == "Yes":
                        st.error(f"🚨 Risque de churn: {result['Probability']*100:.1f}%")
                        show_retention_actions(customer)
                        st.session_state.last_prediction = result
                    else:
                        st.success(f"✅ Client stable ({result['Probability']*100:.1f}% risque)")
                        st.session_state.last_prediction = result
                    
                except Exception as e:
                    st.error(f"Erreur: {str(e)}")

def get_available_customers(db, manager_username):
    """Récupère les clients disponibles pour analyse"""
    all_customers = db.get_all_customers()
    
    if all_customers.empty:
        return []
    
    predicted_customers = [p["customer_id"] for p in get_manager_predictions(manager_username)]
    
    available_customers = all_customers[~all_customers['customerID'].isin(predicted_customers)]
    
    customer_options = []
    for _, row in available_customers.iterrows():
        full_name = f"{row.get('FirstName', '')} {row.get('LastName', '')}".strip()
        display_text = f"{row['customerID']} - {full_name}" if full_name else row['customerID']
        customer_options.append((row['customerID'], display_text))
    
    customer_options.sort(key=lambda x: x[0])
    return customer_options

def admin_page(db):
    """Page administrateur"""
    st.title("Espace Administrateur")
    
    tab1, tab2 = st.tabs(["📊 Statistiques Globales", "📝 Feedback Clients"])
    
    with tab1:
        st.header("📊 Statistiques Globales")
        
        feedbacks = load_feedbacks()
        offers = load_offers()
        predictions = []
        try:
            with open(PREDICTIONS_FILE, "r") as f:
                predictions = json.load(f)
        except:
            predictions = []
        
        total_feedbacks = len(feedbacks)
        service_feedbacks = [f for f in feedbacks if f.get("feedback_type") == "service_feedback"]
        total_service_feedbacks = len(service_feedbacks)
        
        ratings = [f.get('rating', 0) for f in service_feedbacks if f.get('rating') is not None]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Feedback", total_feedbacks)
        with col2:
            st.metric("Feedback Services", total_service_feedbacks)
        with col3:
            st.metric("Note Moyenne", f"{avg_rating:.1f}/5")
        
        if service_feedbacks:
            st.subheader("Répartition des Feedback par Type")
            feedback_types = pd.DataFrame(service_feedbacks)['feedback_type'].value_counts()
            st.bar_chart(feedback_types)
    
    with tab2:
        st.header("📝 Analyse des Feedback Clients")
        
        feedbacks = load_feedbacks()
        service_feedbacks = [f for f in feedbacks if f.get("services") is not None]
        
        if not service_feedbacks:
            st.info("Aucun feedback sur les services pour le moment")
        else:
            st.subheader("Derniers Feedback Reçus")
            
            # Filtres
            col1, col2 = st.columns(2)
            with col1:
                filter_service = st.selectbox(
                    "Filtrer par service",
                    options=["Tous"] + sorted(list(set(
                        s for f in service_feedbacks 
                        for s in f.get("services", [])
                    ))))
            with col2:
                filter_rating = st.selectbox(
                    "Filtrer par note",
                    options=["Toutes", 1, 2, 3, 4, 5]
                )
            
            # Application des filtres
            filtered_feedbacks = service_feedbacks
            if filter_service != "Tous":
                filtered_feedbacks = [
                    f for f in filtered_feedbacks 
                    if filter_service in f.get("services", [])
                ]
            if filter_rating != "Toutes":
                filtered_feedbacks = [
                    f for f in filtered_feedbacks 
                    if f.get("rating") == filter_rating
                ]
            
            if not filtered_feedbacks:
                st.info("Aucun feedback ne correspond aux filtres sélectionnés")
            else:
                for feedback in sorted(
                    filtered_feedbacks, 
                    key=lambda x: x["timestamp"], 
                    reverse=True
                )[:20]:
                    with st.expander(
                        f"Feedback du {feedback['timestamp']} - Note: {feedback.get('rating', 'N/A')}",
                        expanded=False
                    ):
                        st.write(f"**Client:** {feedback['username']}")
                        st.write(f"**Type:** {feedback['feedback_type']}")
                        
                        if feedback.get("services"):
                            st.write(f"**Services concernés:** {', '.join(feedback['services'])}")
                        
                        if feedback.get("rating"):
                            stars = "⭐" * int(feedback["rating"])
                            st.write(f"**Note:** {stars} ({feedback['rating']}/5)")
                        
                        if feedback.get("custom_feedback"):
                            st.write("**Commentaire:**")
                            st.write(feedback["custom_feedback"])

def user_page(db):
    """Page utilisateur selon le rôle"""
    if st.session_state.role == "manager":
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📊 Analyse Clients", 
            "📋 Clients à Risque", 
            "📨 Gestion Offres", 
            "📈 Performance Offres",
            "🔔 Demandes Rappel"
        ])
    else:
        tab1, tab2, tab3 = st.tabs(["📋 Mes Services", "📨 Mes Offres", "📝 Feedback Services"])
    
    customer = db.get_customer_by_username(st.session_state.username)
    
    if st.session_state.role == "manager":
        with tab1:
            st.header("Analyse Client")
            
            customer_options = get_available_customers(db, st.session_state.username)
            
            if not customer_options:
                st.info("Tous les clients ont déjà été analysés")
            else:
                selected_option = st.selectbox(
                    "🔍 Sélectionnez un client à analyser",
                    options=customer_options,
                    format_func=lambda x: x[1],
                    index=0
                )
                
                if selected_option:
                    customer_id = selected_option[0]
                    customer = db.get_customer(customer_id)
                    if customer:
                        show_customer_analysis(customer, db)
                    else:
                        st.error("Client non trouvé")
        
        with tab2:
            st.header("📋 Vos Clients à Risque")
            
            risky_customers = [p for p in get_manager_predictions(st.session_state.username) 
                             if p.get("prediction", {}).get("Churn") == "Yes"]
            
            if not risky_customers:
                st.info("Vous n'avez identifié aucun client à risque pour le moment")
            else:
                st.write("Liste des clients que vous avez prédits comme à risque:")
                
                for idx, pred in enumerate(risky_customers):
                    customer = db.get_customer(pred["customer_id"])
                    if customer:
                        full_name = f"{customer.get('FirstName', '')} {customer.get('LastName', '')}".strip()
                        display_name = f"{full_name} ({pred['customer_id']})" if full_name else pred['customer_id']
                        
                        with st.expander(f"{display_name} - {pred['timestamp']}"):
                            st.write(f"**Probabilité de churn:** {pred['prediction']['Probability']*100:.1f}%")
                            show_retention_actions(customer)
                            
                            with st.form(key=f"offer_form_{idx}", clear_on_submit=True):
                                st.subheader("📝 Créer une offre de rétention")
                                
                                active_services = detect_active_services(customer)
                                offer_suggestions = generate_offer_suggestions(active_services)
                                
                                offer_type = st.selectbox("Type d'offre", offer_suggestions, key=f"offer_type_{idx}")
                                
                                offer_details = get_default_offer_details(offer_type, customer) 
                                
                                custom_message = st.text_area(
                                    "Message personnalisé (optionnel)",
                                    key=f"custom_message_{idx}"
                                )
                                
                                submitted = st.form_submit_button("Envoyer l'offre")
                                
                                if submitted:
                                    offer_data = {
                                        "type": offer_type,
                                        "detail": offer_details,
                                        "message": custom_message,
                                        "churn_prediction": pred['prediction'],
                                        "targeted_services": active_services
                                    }
                                    
                                    if save_offer(pred['customer_id'], offer_data, st.session_state.username):
                                        st.success("Offre envoyée avec succès!")
                                        st.rerun()
                                    else:
                                        st.error("Erreur lors de l'envoi de l'offre")
        
        with tab3:
            st.header("📨 Gestion des Offres")
            
            manager_offers = get_manager_offers(st.session_state.username)
            
            if not manager_offers:
                st.info("Vous n'avez envoyé aucune offre pour le moment")
            else:
                st.subheader("Historique de vos offres")
                
                for offer in manager_offers:
                    customer = db.get_customer(offer["customer_id"])
                    full_name = ""
                    if customer:
                        full_name = f"{customer.get('FirstName', '')} {customer.get('LastName', '')}".strip()
                    
                    status_color = {
                        "pending": "orange",
                        "accepted": "green",
                        "rejected": "red",
                        "scheduled": "blue"
                    }.get(offer.get("status"), "gray")
                    
                    display_name = f"{full_name} ({offer['customer_id']})" if full_name else offer['customer_id']
                    
                    with st.expander(f"Offre à {display_name} - {offer['timestamp']}"):
                        st.markdown(f"**Statut:** :{status_color}[{offer.get('status', 'inconnu')}]")
                        
                        offer_details = offer.get("offer_details", {})
                        st.write(f"**Type:** {offer_details.get('type', 'Type non spécifié')}")
                        st.write(f"**Détails:** {offer_details.get('detail', 'Détails non spécifiés')}")
                        
                        if offer.get('targeted_services'):
                            st.write(f"**Services ciblés:** {', '.join(offer['targeted_services'])}")
                        
                        if offer.get('effectiveness'):
                            effectiveness_text = {
                                "highly_effective": "✅ Très efficace",
                                "effective": "✔️ Efficace",
                                "partially_effective": "➖ Partiellement efficace",
                                "reserved_acceptance": "⚠️ Acceptation réservée"
                            }.get(offer["effectiveness"], offer["effectiveness"])
                            st.write(f"**Efficacité:** {effectiveness_text}")
                        
                        if offer.get('evaluation'):
                            st.write("**Évaluation client:**")
                            evaluation_text = {
                                "very_satisfied": "⭐️⭐️⭐️⭐️⭐️ Très satisfait",
                                "satisfied": "⭐️⭐️⭐️⭐️ Satisfait",
                                "neutral": "⭐️⭐️⭐️ Neutre",
                                "disappointed": "⭐️⭐️ Déçu"
                            }.get(offer["evaluation"], offer["evaluation"])
                            st.write(evaluation_text)
                            
                            if offer.get('evaluation_comment'):
                                st.write(f"**Commentaire client:** {offer['evaluation_comment']}")
        
        with tab4:
            st.header("📈 Performance des Offres")
            
            manager_offers = get_manager_offers(st.session_state.username)
            accepted_offers = [o for o in manager_offers if o.get("status") == "accepted"]
            
            if not accepted_offers:
                st.info("Aucune offre acceptée à analyser")
            else:
                st.subheader("Statistiques Globales")
                col1, col2, col3 = st.columns(3)
                col1.metric("Offres acceptées", len(accepted_offers))
                
                effective_offers = [o for o in accepted_offers 
                                  if o.get("evaluation") in ["very_satisfied", "satisfied"]]
                col2.metric("Offres efficaces", len(effective_offers), 
                           f"{len(effective_offers)/len(accepted_offers)*100:.1f}%")
                
                evaluated_offers = [o for o in accepted_offers if o.get("evaluation")]
                col3.metric("Offres évaluées", len(evaluated_offers), 
                           f"{len(evaluated_offers)/len(accepted_offers)*100:.1f}%")
        
        with tab5:
            st.header("🔔 Demandes de Rappel Clients")
            
            mark_notifications_as_read(st.session_state.username)
            
            pending_tab, processed_tab = st.tabs(["📭 En Attente", "📬 Traitées"])
            
            with pending_tab:
                pending_callbacks = get_pending_callbacks(st.session_state.username)
                
                if not pending_callbacks:
                    st.info("Aucune demande de rappel en attente")
                else:
                    for callback in pending_callbacks:
                        customer = db.get_customer(callback["customer_id"])
                        customer_name = f"{customer.get('FirstName', '')} {customer.get('LastName', '')}".strip() if customer else callback["customer_id"]
                        
                        if callback.get("priority") == "vip":
                            st.markdown(f"""
                            <div style="border-left: 4px solid #FFD700; padding-left: 10px; margin-bottom: 15px;">
                                <div style="color: #FFD700; font-weight: bold; margin-bottom: 5px;">⭐ CLIENT VIP - CODE: {callback.get('vip_code', 'N/A')}</div>
                                <p><strong>Client:</strong> {customer_name}</p>
                                <p><strong>Date:</strong> {callback.get('timestamp', 'Date inconnue')}</p>
                                <p><strong>Détails:</strong> {callback.get('details', '')}</p>
                                <p><strong>Priorité:</strong> {callback.get('priority', 'medium').upper()}</p>
                                {f"<p><strong>Plage horaire préférée:</strong> {callback.get('callback_time', 'Non spécifié')}</p>" if callback.get('callback_time') else ""}
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            with st.expander(f"{customer_name} - {callback.get('timestamp', 'Date inconnue')}"):
                                st.write(f"**Détails:** {callback.get('details', '')}")
                                st.write(f"**Priorité:** {callback.get('priority', 'medium').capitalize()}")
                                if callback.get('callback_time'):
                                    st.write(f"**Plage horaire préférée:** {callback['callback_time']}")
                                
                                with st.form(key=f"callback_form_{callback.get('callback_id', '')}"):
                                    response = st.text_area("Notes ou réponse")
                                    completed = st.form_submit_button("Marquer comme traité")
                                    
                                    if completed:
                                        if update_callback_status(
                                            callback.get('callback_id'), 
                                            "completed", 
                                            response
                                        ):
                                            st.success("Demande traitée avec succès!")
                                            time.sleep(1)
                                            st.rerun()
                                        else:
                                            st.error("Erreur lors de la mise à jour")
            
            with processed_tab:
                processed_callbacks = get_processed_callbacks(st.session_state.username)
                
                if not processed_callbacks:
                    st.info("Aucune demande de rappel traitée")
                else:
                    for callback in processed_callbacks[-10:]:
                        customer = db.get_customer(callback["customer_id"])
                        customer_name = f"{customer.get('FirstName', '')} {customer.get('LastName', '')}".strip() if customer else callback["customer_id"]
                        
                        with st.expander(f"{customer_name} - {callback.get('timestamp', 'Date inconnue')}"):
                            st.write(f"**Traité par:** {callback.get('manager', 'N/A')}")
                            st.write(f"**Traité le:** {callback.get('processed_timestamp', 'Date inconnue')}")
                            st.write(f"**Détails initiaux:** {callback.get('details', '')}")
                            st.write(f"**Réponse:** {callback.get('response', 'Aucune réponse enregistrée')}")
    
    else:  # Client normal
        with tab1:
            if customer:
                show_customer_services(customer)
            else:
                st.error("Profil client non trouvé")

        with tab2:
            st.header("Mes Offres Personnalisées")
            show_personalized_offers(st.session_state.username, db)

        with tab3:
            st.header("Feedback sur les Services")
            if customer:
                show_service_feedback_form(customer)
            else:
                st.error("Profil client non trouvé")

def show():
    """Fonction principale de l'application"""
    st.markdown("""
    <style>
        .notification-badge {
            background-color: #ff4b4b;
            color: white;
            border-radius: 50%;
            width: 24px;
            height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 10px;
        }
    </style>
    """, unsafe_allow_html=True)
    
    init_data_files()
    
    if 'session_initialized' not in st.session_state:
        st.session_state.session_initialized = True
        st.session_state.authenticated = getattr(st.session_state, 'authenticated', False)
        st.session_state.username = getattr(st.session_state, 'username', None)
        st.session_state.role = getattr(st.session_state, 'role', None)
        st.session_state.last_offer_check = datetime.now()

    # Vérification périodique des offres planifiées
    current_time = datetime.now()
    if (current_time - st.session_state.last_offer_check).total_seconds() > 30:
        load_offers()
        st.session_state.last_offer_check = current_time
        st.rerun()

    if not st.session_state.authenticated:
        st.error("❌ Accès refusé. Veuillez vous connecter.")
        st.stop()

    db = CustomerDatabase(DATA_PATH)

    st.sidebar.title(f"👤 {st.session_state.username}")
    
    if st.session_state.role == "manager":
        unread_count = get_unread_notifications_count(st.session_state.username)
        if unread_count > 0:
            st.sidebar.markdown(f"""
            <div style="display: flex; align-items: center; margin-bottom: 15px;">
                <div class="notification-badge">
                    {unread_count}
                </div>
                <span style="font-weight: bold;">Nouvelles notifications</span>
            </div>
            """, unsafe_allow_html=True)
    
    if st.sidebar.button("🚪 Déconnexion"):
        st.session_state.clear()
        st.rerun()

    if st.session_state.role == "admin":
        st.sidebar.markdown("**Options Admin**")
    elif st.session_state.role == "manager":
        st.sidebar.markdown("**Options Manager**")
    else:
        st.sidebar.info("Espace Client")

    if st.session_state.role == "admin":
        admin_page(db)
    elif st.session_state.role == "manager":
        user_page(db)
    else:
        user_page(db)

if __name__ == "__main__":
    show()