# customer_operations.py
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
import logging

# Configuration sécurisée
DATA_DIR = os.getenv("DATA_DIR", "data")
OFFERS_FILE = os.path.join(DATA_DIR, "offers.json")
CALLBACKS_FILE = os.path.join(DATA_DIR, "callbacks.json")

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SecureFileManager:
    """Gestionnaire sécurisé des fichiers"""
    
    @staticmethod
    def ensure_data_dir():
        """Crée le dossier data s'il n'existe pas"""
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Erreur création dossier {DATA_DIR}: {str(e)}")
            return False
    
    @staticmethod
    def read_json_file(file_path: str) -> List[Dict]:
        """Lecture sécurisée d'un fichier JSON"""
        try:
            SecureFileManager.ensure_data_dir()
            
            if not os.path.exists(file_path):
                return []
                
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if not isinstance(data, list):
                    logger.warning(f"Format invalide dans {file_path}, retour liste vide")
                    return []
                return data
                
        except json.JSONDecodeError as e:
            logger.error(f"JSON corrompu dans {file_path}: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Erreur lecture {file_path}: {str(e)}")
            return []
    
    @staticmethod
    def write_json_file(file_path: str, data: List[Dict]) -> bool:
        """Écriture sécurisée d'un fichier JSON"""
        try:
            SecureFileManager.ensure_data_dir()
            
            # Validation basique des données
            if not isinstance(data, list):
                logger.error("Données invalides: doit être une liste")
                return False
                
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            return True
            
        except Exception as e:
            logger.error(f"Erreur écriture {file_path}: {str(e)}")
            return False

class OfferManager:
    """Gestionnaire sécurisé des offres"""
    
    @staticmethod
    def load_offers() -> List[Dict]:
        """Charge les offres de manière sécurisée"""
        return SecureFileManager.read_json_file(OFFERS_FILE)
    
    @staticmethod
    def validate_offer(offer: Dict) -> bool:
        """Valide la structure d'une offre"""
        required_fields = ['id', 'customer_id', 'status', 'created_at']
        return all(field in offer for field in required_fields)
    
    @staticmethod
    def save_offer(offer: Dict) -> bool:
        """Sauvegarde sécurisée d'une offre"""
        try:
            # Validation de l'offre
            if not OfferManager.validate_offer(offer):
                logger.error("Structure d'offre invalide")
                return False
            
            # Chargement existant
            offers = OfferManager.load_offers()
            
            # Vérification des doublons
            existing_ids = {o.get('id') for o in offers}
            if offer.get('id') in existing_ids:
                logger.warning("ID d'offre déjà existant")
                return False
            
            # Ajout et sauvegarde
            offers.append(offer)
            return SecureFileManager.write_json_file(OFFERS_FILE, offers)
            
        except Exception as e:
            logger.error(f"Erreur sauvegarde offre: {str(e)}")
            return False
    
    @staticmethod
    def update_offer_status(offer_id: str, new_status: str, rejection_reason: Optional[str] = None) -> bool:
        """Met à jour le statut d'une offre de manière sécurisée"""
        try:
            # Validation des entrées
            if not offer_id or not new_status:
                logger.error("ID offre ou statut manquant")
                return False
                
            valid_statuses = ['pending', 'accepted', 'rejected', 'expired']
            if new_status not in valid_statuses:
                logger.error(f"Statut invalide: {new_status}")
                return False
            
            offers = OfferManager.load_offers()
            updated = False
            
            for offer in offers:
                if offer.get('id') == offer_id:
                    # Mise à jour sécurisée
                    offer['status'] = new_status
                    offer['response_date'] = datetime.now().isoformat()
                    
                    if new_status == 'rejected':
                        offer['rejection_reason'] = rejection_reason
                        offer['attempt'] = offer.get('attempt', 0) + 1
                        
                        # Gestion du double refus
                        if offer.get('attempt', 0) >= 2:
                            CallbackManager.create_callback(
                                customer_id=offer['customer_id'],
                                reason=f"Double refus - {rejection_reason}"
                            )
                    
                    updated = True
                    break
            
            if updated:
                return SecureFileManager.write_json_file(OFFERS_FILE, offers)
            else:
                logger.warning(f"Offre non trouvée: {offer_id}")
                return False
                
        except Exception as e:
            logger.error(f"Erreur mise à jour offre {offer_id}: {str(e)}")
            return False

class CallbackManager:
    """Gestionnaire sécurisé des rappels"""
    
    @staticmethod
    def load_callbacks() -> List[Dict]:
        """Charge les rappels de manière sécurisée"""
        return SecureFileManager.read_json_file(CALLBACKS_FILE)
    
    @staticmethod
    def validate_callback(callback: Dict) -> bool:
        """Valide la structure d'un rappel"""
        required_fields = ['id', 'customer_id', 'reason', 'created_at', 'status']
        return all(field in callback for field in required_fields)
    
    @staticmethod
    def create_callback(customer_id: str, reason: str) -> bool:
        """Crée un rappel de manière sécurisée"""
        try:
            # Validation des entrées
            if not customer_id or not reason:
                logger.error("Customer ID ou raison manquant")
                return False
            
            # Nettoyage de la raison
            cleaned_reason = reason.strip()[:500]  # Limite la longueur
            
            callback = {
                'id': f"cb_{datetime.now().timestamp()}_{os.urandom(4).hex()}",
                'customer_id': customer_id,
                'reason': cleaned_reason,
                'created_at': datetime.now().isoformat(),
                'status': 'pending'
            }
            
            # Validation
            if not CallbackManager.validate_callback(callback):
                logger.error("Structure de rappel invalide")
                return False
            
            # Sauvegarde
            callbacks = CallbackManager.load_callbacks()
            callbacks.append(callback)
            return SecureFileManager.write_json_file(CALLBACKS_FILE, callbacks)
            
        except Exception as e:
            logger.error(f"Erreur création rappel: {str(e)}")
            return False
    
    @staticmethod
    def update_callback(callback_id: str, new_status: str) -> bool:
        """Met à jour le statut d'un rappel de manière sécurisée"""
        try:
            # Validation des entrées
            if not callback_id or not new_status:
                logger.error("ID rappel ou statut manquant")
                return False
                
            valid_statuses = ['pending', 'completed', 'cancelled']
            if new_status not in valid_statuses:
                logger.error(f"Statut rappel invalide: {new_status}")
                return False
            
            callbacks = CallbackManager.load_callbacks()
            updated = False
            
            for cb in callbacks:
                if cb.get('id') == callback_id:
                    cb['status'] = new_status
                    cb['processed_at'] = datetime.now().isoformat()
                    updated = True
                    break
            
            if updated:
                return SecureFileManager.write_json_file(CALLBACKS_FILE, callbacks)
            else:
                logger.warning(f"Rappel non trouvé: {callback_id}")
                return False
                
        except Exception as e:
            logger.error(f"Erreur mise à jour rappel {callback_id}: {str(e)}")
            return False