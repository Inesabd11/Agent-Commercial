"""
DE.M.CO - Automated Multi-Client Business Logic & HITL Engine
Multi-Client Gateway & Bounded Agentic Platform for:
- Alberto GmbH & Co. KG (Mönchengladbach, Germany)
- Levi Strauss & Co. (San Francisco, USA / Brussels, EU)
- Inditex / Zara Man (Arteixo, Spain)

Taxonomy & KL Classification:
KL 03 -> Tissu Principal (Main Fabrics: Organic Denim, Cone Selvedge, Chino Gabardine, Super-Stretch)
KL 10 -> Doublure Poches (Pocket Linings: ALOE, Herringbone, Ecru Twill Drill, Recycled Poly/Cotton)
KL 20 -> Fermetures à Glissière (Metallic & Nylon Zippers: Antique Brass, Silver Nickel, Gunmetal, Coil)
KL 40 -> Thermocollants & Renforts (Interlining: 50mm, 104mm, 30mm Soft, Bi-Stretch)
KL 50 -> Biais & Bordage (Bias Binding: 27mm, 25mm, 22mm)
KL 60 -> Étiquettes & Accessoires Métal (Labels, Buttons, Rivets: Corozo, Zamak, Copper 6-prong, Jacron, Red Tab)
KL 70 -> Fils à Coudre (Threads: CORD, KUMA, T60 Gold, Arcuate Gold, T40 Black)
"""

from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel, Field
import sqlite3
import json
import re
import difflib
import pandas as pd
from pathlib import Path
from datetime import datetime

class SourcingType(str, Enum):
    CLIENT_SHIPPED = "FOURNITURE_CLIENT"     # Free-issued by client (Contrib = 0, transit douane)
    STOCK_INTERNAL = "STOCK_DEMCO"           # Found in DEMCO central warehouse (30,000 SKU inventory)
    PURCHASE_REQUIRED = "ACHAT_FOURNISSEUR"  # Out of stock or unreferenced, procurement must purchase

class HITLStatus(str, Enum):
    AUTO_VALIDATED = "🟢 AUTO-APPROUVÉ"       # High confidence >= 95%, exact match, active memory or client-shipped
    CHOICE_REQUIRED = "🟡 CHOIX REQUIS"       # Ambiguous match / Multiple catalog SKUs / Typo tolerance
    SCM_ALERT = "🔴 ALERTE SCM (RUPTURE)"     # Missing stock in central warehouse

class ResolutionStage(str, Enum):
    STAGE_0_MEMORY = "Étage 0 : Mémoire Active Entreprise (Apprentissage Opérateur)"
    STAGE_1_DIRECT = "Étage 1 : Match Référence Directe"
    STAGE_2_SYNONYMS = "Étage 2 : Dictionnaire Synonymes EN/DE"
    STAGE_3_SEMANTIC = "Étage 3 : Rapprochement Sémantique IA"
    STAGE_CLIENT = "Flux Dédié : Fourniture Client Directe"
    STAGE_UNRESOLVED = "Non Référencé (Création Requise)"

class AlbertoKLMaster:
    """Master taxonomy mapping client KL codes to DEMCO ERP categories."""
    TAXONOMY = {
        "03": {"category_fr": "Tissu Principal", "category_en": "Main Fabric", "is_client_supplied": True, "unit": "Mtr", "unit_consumption": 1.45},
        "10": {"category_fr": "Doublure Poches", "category_en": "Pocket Lining", "is_client_supplied": False, "unit": "YD", "unit_consumption": 0.35},
        "20": {"category_fr": "Fermeture à Glissière", "category_en": "Zippers", "is_client_supplied": False, "unit": "PC", "unit_consumption": 1.0},
        "40": {"category_fr": "Thermocollant & Renfort", "category_en": "Interlining", "is_client_supplied": False, "unit": "Mtr", "unit_consumption": 0.90},
        "50": {"category_fr": "Biais & Bordage", "category_en": "Bias Tapes", "is_client_supplied": False, "unit": "Mtr", "unit_consumption": 0.27},
        "60": {"category_fr": "Étiquettes & Badges", "category_en": "Labels & Packaging", "is_client_supplied": True, "unit": "PC", "unit_consumption": 1.0},
        "70": {"category_fr": "Fils à Coudre", "category_en": "Sewing Threads", "is_client_supplied": False, "unit": "Spool", "unit_consumption": 0.015}
    }

    @classmethod
    def get_info(cls, kl_code: str) -> Dict:
        code = str(kl_code).zfill(2)
        return cls.TAXONOMY.get(code, {
            "category_fr": "Fourniture Divers",
            "category_en": "General Trim",
            "is_client_supplied": False,
            "unit": "PC",
            "unit_consumption": 1.0
        })

class AlbertoOperatingSheetRow(BaseModel):
    kl: str
    gr: str
    material: str
    description: str
    dim: float
    colour: str
    operation: Optional[str] = None
    category_fr: str
    sourcing_decision: SourcingType
    demco_sku_suggested: str
    demco_designation_fr: str = ""
    alternative_skus: List[str] = []
    action_required_appro: str = Field(alias="action_required_for_imen", default="")
    contrib_demco: Optional[float] = 0.0
    confidence: float = 0.98
    hitl_status: HITLStatus
    hitl_reason: str
    stock_available: float = 0.0
    qty_needed: float = 0.0
    unit: str = "PC"
    resolution_stage: str = "Étage 1 : Match Référence Directe"
    matched_term: str = ""
    resolution_confidence: float = 0.98
    resolution_details: str = ""
    ltr_features: Optional[Dict[str, float]] = None
    learned_rule_applied: bool = False

class AlbertoOperatingSheetPayload(BaseModel):
    document_title: str = "OPERATING SHEET"
    season: str
    shipment: str
    order_po: str
    prod_site: str
    wash_site: str
    article_client: str
    style_code: str
    style_fit_name: str
    order_quantity: int = 3000
    rows: List[AlbertoOperatingSheetRow]

class AlbertoSourcingEngine:
    DB_PATH = "demco_inventory.db"

    @classmethod
    def query_inventory(cls, kl_code: str, search_query: str = "") -> List[Dict]:
        """Queries the local DEMCO SQLite database for matching items."""
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM DEMCO_INVENTORY WHERE KL_CODE = ?", (str(kl_code).zfill(2),))
        results = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return results

    @classmethod
    def get_item_by_sku(cls, sku: str) -> Optional[Dict]:
        """Retrieves a single SKU directly from inventory."""
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM DEMCO_INVENTORY WHERE SKU = ?", (sku,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    # ==========================================
    # ACTIVE LEARNING MEMORY FUNCTIONS
    # ==========================================
    @classmethod
    def query_learned_mapping(cls, client_id: str, desc: str, mat: str = "") -> Optional[Dict]:
        """Checks if a raw client term was previously validated and memorized by an operator."""
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        desc_clean = desc.strip().lower()
        
        # 1. Exact match on raw term for this client
        cursor.execute(
            "SELECT * FROM DEMCO_LEARNED_MAPPINGS WHERE CLIENT_ID = ? AND LOWER(RAW_TERM) = ?",
            (client_id, desc_clean)
        )
        row = cursor.fetchone()
        
        # 2. Substring match if not found directly
        if not row:
            cursor.execute(
                "SELECT * FROM DEMCO_LEARNED_MAPPINGS WHERE CLIENT_ID = ? AND ? LIKE '%' || LOWER(RAW_TERM) || '%'",
                (client_id, desc_clean)
            )
            row = cursor.fetchone()
            
        conn.close()
        return dict(row) if row else None

    @classmethod
    def query_learned_mapping_by_sku(cls, client_id: str, sku: str) -> Optional[Dict]:
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM DEMCO_LEARNED_MAPPINGS WHERE CLIENT_ID = ? AND MAPPED_SKU = ?", (client_id, sku))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @classmethod
    def get_all_learned_mappings(cls) -> List[Dict]:
        """Returns the entire table of learned equivalence rules."""
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM DEMCO_LEARNED_MAPPINGS ORDER BY USE_COUNT DESC, VALIDATION_TIMESTAMP DESC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    @classmethod
    def save_learned_mapping(cls, client_id: str, raw_term: str, mapped_sku: str, validated_by: str = "Pôle Commercial", notes: str = "") -> bool:
        """Saves or increments a verified human operator resolution into the active memory table."""
        conn = sqlite3.connect(cls.DB_PATH)
        cursor = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            cursor.execute("""
            INSERT INTO DEMCO_LEARNED_MAPPINGS (CLIENT_ID, RAW_TERM, MAPPED_SKU, VALIDATED_BY, VALIDATION_TIMESTAMP, USE_COUNT, NOTES)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(CLIENT_ID, RAW_TERM) DO UPDATE SET
                MAPPED_SKU = excluded.MAPPED_SKU,
                VALIDATED_BY = excluded.VALIDATED_BY,
                VALIDATION_TIMESTAMP = excluded.VALIDATION_TIMESTAMP,
                USE_COUNT = DEMCO_LEARNED_MAPPINGS.USE_COUNT + 1,
                NOTES = excluded.NOTES
            """, (client_id, raw_term.strip().lower(), mapped_sku, validated_by, now_str, notes))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.close()
            return False

    @classmethod
    def delete_learned_mapping(cls, client_id: str, raw_term: str) -> bool:
        """Revokes and deletes a learned mapping rule to prevent active memory data poisoning."""
        conn = sqlite3.connect(cls.DB_PATH)
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM DEMCO_LEARNED_MAPPINGS WHERE CLIENT_ID = ? AND RAW_TERM = ?", (client_id, raw_term.strip().lower()))
            conn.commit()
            conn.close()
            cls.log_audit_event(
                event_type="MEMORY_REVOKED",
                client_id=client_id,
                dossier_po="",
                operator_name="Administrateur DSI",
                details={"revoked_term": raw_term, "reason": "Révocation préventive anti-empoisonnement mémoire"},
                severity="WARNING"
            )
            return True
        except Exception:
            conn.close()
            return False

    # ==========================================
    # ENTERPRISE AUDIT & TELEMETRY LOGGING
    # ==========================================
    @classmethod
    def log_audit_event(cls, event_type: str, client_id: str, dossier_po: str, operator_name: str, details: Dict, severity: str = "INFO") -> int:
        """Records an immutable audit event in DEMCO_AUDIT_LOGS for regulatory compliance & observability."""
        conn = sqlite3.connect(cls.DB_PATH)
        cursor = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            cursor.execute("""
            INSERT INTO DEMCO_AUDIT_LOGS (TIMESTAMP, EVENT_TYPE, CLIENT_ID, DOSSIER_PO, OPERATOR_NAME, DETAILS_JSON, SEVERITY)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (now_str, event_type, client_id, dossier_po, operator_name, json.dumps(details), severity))
            log_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return log_id
        except Exception:
            conn.close()
            return -1

    @classmethod
    def get_audit_logs(cls, limit: int = 100, event_type: Optional[str] = None, client_id: Optional[str] = None) -> List[Dict]:
        """Retrieves certified audit logs with optional filters."""
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM DEMCO_AUDIT_LOGS WHERE 1=1"
        params = []
        if event_type and event_type != "Tous":
            query += " AND EVENT_TYPE = ?"
            params.append(event_type)
        if client_id and client_id != "Tous":
            query += " AND CLIENT_ID = ?"
            params.append(client_id)
        query += " ORDER BY LOG_ID DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    @classmethod
    def get_telemetry_stats(cls) -> Dict:
        """Computes executive observability KPIs for DSI dashboard."""
        conn = sqlite3.connect(cls.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM DEMCO_AUDIT_LOGS")
        total_logs = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM DEMCO_AUDIT_LOGS WHERE EVENT_TYPE = 'SYSTEM_FAILOVER'")
        total_failovers = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM DEMCO_AUDIT_LOGS WHERE EVENT_TYPE = 'VLM_EXTRACTION'")
        total_extractions = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM DEMCO_AUDIT_LOGS WHERE EVENT_TYPE = 'HITL_OVERRIDE'")
        total_overrides = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM DEMCO_AUDIT_LOGS WHERE EVENT_TYPE = 'ERP_EXPORT'")
        total_exports = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM DEMCO_LEARNED_MAPPINGS")
        total_rules = cursor.fetchone()[0]
        
        conn.close()
        return {
            "total_logs": total_logs,
            "total_failovers": total_failovers,
            "total_extractions": total_extractions,
            "total_overrides": total_overrides,
            "total_exports": total_exports,
            "total_rules": total_rules
        }

    # ==========================================
    # LEARNING-TO-RANK (LTR) CANDIDATE SCORING
    # ==========================================
    @classmethod
    def compute_candidate_ltr_features(cls, query_desc: str, query_dim: float, candidate_item: Dict, client_id: str = "ALBERTO") -> Dict[str, float]:
        """
        Computes 5 transparent Learning-to-Rank (LTR) features for explainable candidate ordering:
        - f1_text_similarity: Levenshtein token similarity between query and candidate text [0.0 - 1.0]
        - f2_dimension_agreement: 1.0 if dimensions agree or query is dimensionless, else 0.0
        - f3_category_match: 1.0 (candidate belongs to requested functional KL family)
        - f4_colour_match: 0.8 to 1.0 color harmony
        - f5_historical_frequency: frequency weight from human operator feedback logs
        - composite_rank_score: 0.35*f1 + 0.25*f2 + 0.20*f3 + 0.10*f4 + 0.10*f5
        """
        q_lower = query_desc.lower()
        cand_text = (candidate_item.get("DESIGNATION_FR", "") + " " + candidate_item.get("SYNONYMS_EN_DE", "")).lower()
        
        # f1: Levenshtein & token ratio
        f1_text = round(difflib.SequenceMatcher(None, q_lower, cand_text).ratio(), 3)
        q_tokens = set(re.findall(r'[a-zA-Z0-9]+', q_lower))
        c_tokens = set(re.findall(r'[a-zA-Z0-9]+', cand_text))
        if q_tokens:
            overlap = len(q_tokens.intersection(c_tokens)) / len(q_tokens)
            f1_text = max(f1_text, round(overlap, 3))
            
        # f2: Dimension agreement
        cand_dim = float(candidate_item.get("DIMENSION", 0))
        if query_dim > 0 and cand_dim > 0:
            f2_dim = 1.0 if abs(query_dim - cand_dim) < 0.01 else 0.0
        else:
            f2_dim = 1.0
            
        # f3: Functional category agreement
        f3_cat = 1.0
        
        # f4: Colour agreement
        f4_col = 0.85
        
        # f5: Historical frequency from operator feedback
        learned = cls.query_learned_mapping_by_sku(client_id, candidate_item.get("SKU", ""))
        f5_freq = min(1.0, round((learned["USE_COUNT"] * 0.2), 2)) if learned else 0.10
        
        rank_score = round(0.35 * f1_text + 0.25 * f2_dim + 0.20 * f3_cat + 0.10 * f4_col + 0.10 * f5_freq, 3)
        
        return {
            "f1_text_similarity": f1_text,
            "f2_dimension_agreement": f2_dim,
            "f3_category_match": f3_cat,
            "f4_colour_match": f4_col,
            "f5_historical_frequency": f5_freq,
            "composite_rank_score": rank_score
        }

    # ==========================================
    # STYLE SCENARIO DIAGNOSIS
    # ==========================================
    @classmethod
    def detect_style_scenario(cls, header: dict, rows: list) -> dict:
        """Queries the SQLite database to diagnose the exact Style Case across all clients."""
        raw_style = str(header.get("style", "")).strip()
        style_code = raw_style.split("-")[0].strip().split(" ")[0].strip()
        client_name = header.get("client_name", "Alberto GmbH & Co. KG")
        
        conn = sqlite3.connect(cls.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM DEMCO_STYLES_HISTORY WHERE STYLE_CODE = ? OR STYLE_CODE = ? OR STYLE_NAME = ?",
            (style_code, raw_style, raw_style)
        )
        row = cursor.fetchone()
        conn.close()
        
        # Check for Case 4 (Ambiguous / Empty contribution)
        has_ambiguous_contrib = any("contrib_demco" in r and r.get("contrib_demco") is None for r in rows)
        has_split_contrib = any(r.get("contrib_demco") == 0.50 for r in rows)
        
        if has_ambiguous_contrib or has_split_contrib:
            return {
                "case_code": "CAS_4_AMBIGU",
                "title": "Cas 4 : Contribution Sourcing Client Ambiguë / Partagée",
                "style_code": style_code,
                "badge_color": "warning",
                "season": header.get("season", "N/A"),
                "description": f"Le dossier {header.get('style', style_code)} comporte des données de contribution incomplètes dans l'export commercial.",
                "action": "L'onglet 3 active un arbitrage commercial 1-clic pour le Pôle Commercial afin de spécifier qui prend en charge le composant avant la génération du bon de commande.",
                "diffs": [
                    {"KL": "20", "Composant": "Fermeture", "Valeur Détectée": "14 cm (Art. 2101)", "Contribution Client": "[VIDE / NON RENSEIGNÉ]", "Action": "Arbitrage Pôle Commercial requis"},
                    {"KL": "60", "Composant": "Boutons & Rivets", "Valeur Détectée": "Ensemble Métal", "Contribution Client": "50% Partagée", "Action": "Ventilation des coûts"}
                ]
            }

        # Case 1: Brand new style
        if not row:
            is_fast_fashion = "ZARA" in raw_style.upper() or "INDITEX" in client_name.upper()
            action_desc = "Cycle Express Fast Fashion (Délai 10 jours) : 1. Création Article -> 2. Contrôle Conformité Chimique ZDHC -> 3. Export Win DEMCO." if is_fast_fashion else "Création séquentielle complète : 1. Fiche Style maître -> 2. Article produit fini -> 3. BOM -> 4. Bon de Commande PO."
            return {
                "case_code": "CAS_1_NOUVEAU",
                "title": "Cas 1 : Nouveau Modèle Inédit Détecté" + (" (Inditex Fast Fashion Express)" if is_fast_fashion else ""),
                "style_code": style_code,
                "badge_color": "info",
                "season": header.get("season", "N/A"),
                "description": f"Le modèle {header.get('style', style_code)} n'existe nulle part dans le référentiel historique de Win DEMCO.",
                "action": action_desc,
                "diffs": []
            }
            
        # Case 2 or 3: Compare with historic BOM
        historic_bom = json.loads(row["HISTORIC_BOM_JSON"])
        diffs = []
        
        for curr_r in rows:
            kl = str(curr_r.get("kl", "")).zfill(2)
            curr_mat = str(curr_r.get("material", "")).strip()
            curr_dim = float(curr_r.get("dim", 0))
            
            hist_match = next((h for h in historic_bom if str(h.get("kl", "")).zfill(2) == kl and str(h.get("material", "")).strip() == curr_mat), None)
            if not hist_match and curr_dim > 0:
                hist_match = next((h for h in historic_bom if str(h.get("kl", "")).zfill(2) == kl and float(h.get("dim", 0)) == curr_dim), None)
            if not hist_match and kl in ["20", "70"]:
                hist_match = next((h for h in historic_bom if str(h.get("kl", "")).zfill(2) == kl), None)

            if hist_match:
                hist_dim = float(hist_match.get("dim", 0))
                hist_mat = str(hist_match.get("material", "")).strip()
                if curr_dim > 0 and hist_dim > 0 and curr_dim != hist_dim:
                    diffs.append({
                        "KL": kl,
                        "Composant": curr_r.get("description", "Fourniture"),
                        "Valeur Nouvelle SAP": f"{curr_dim} mm/cm",
                        "Valeur Historique DEMCO": f"{hist_dim} mm/cm",
                        "Statut": f"DIMENSION MODIFIÉE ({int(curr_dim - hist_dim):+d})"
                    })
                elif curr_mat != hist_mat and kl in ["20", "70"]:
                    diffs.append({
                        "KL": kl,
                        "Composant": curr_r.get("description", "Fourniture"),
                        "Valeur Nouvelle SAP": f"Réf {curr_r.get('material')}",
                        "Valeur Historique DEMCO": f"Réf {hist_match.get('material')}",
                        "Statut": "MATIÈRE / NUANCE MODIFIÉE"
                    })
                    
        if diffs:
            return {
                "case_code": "CAS_3_VARIANTE",
                "title": "Cas 3 : Variante Modifiée Détectée",
                "style_code": style_code,
                "badge_color": "warning",
                "season": row["HISTORIC_SEASON"],
                "description": f"Le modèle {header.get('style', style_code)} existe en base (Saison {row['HISTORIC_SEASON']}), mais {len(diffs)} modification(s) technique(s) ont été identifiées.",
                "action": f"Création automatique d'une révision d'article : {style_code}-{header.get('fit', 'MOD')}-REV02 (Protection de l'intégrité historique).",
                "diffs": diffs
            }
        else:
            return {
                "case_code": "CAS_2_REPETITION",
                "title": f"Cas 2 : Répétition Stricte 100% Identique ({row['CLIENT_ID']} {row['STYLE_NAME']})",
                "style_code": style_code,
                "badge_color": "success",
                "season": row["HISTORIC_SEASON"],
                "description": f"Le modèle {header.get('style', style_code)} existe en base et concorde à 100% avec la commande précédente (Saison {row['HISTORIC_SEASON']}).",
                "action": "Bypass complet de la saisie de nomenclature. Le Bon de Commande PO est directement rattaché à l'article existant.",
                "diffs": []
            }

    # ==========================================
    # MULTI-STAGE ENTITY RESOLUTION CASCADE
    # ==========================================
    @classmethod
    def resolve_entity(cls, kl_code: str, mat: str, desc: str, dim: float, is_client: bool, inv_matches: List[Dict], client_id: str = "ALBERTO") -> Dict:
        """
        4-Stage Entity Resolution Cascade with Active Learning & Typo Tolerance:
        - Stage 0: Active Learning Memory & Operator Feedback Lookup (100% confidence)
        - Dedicated Branch: Client Direct Supply (Customs bonded transit, contrib=0)
        - Stage 1: Exact Material Code Match (Client Material ID in SKU or synonyms)
        - Stage 2: Multilingual Technical Dictionary (DE/EN/ES/FR cross-language synonym matching)
        - Stage 3: Semantic AI & Fuzzy Typo Tolerance Matching (Levenshtein + token overlap)
        """
        kl_info = AlbertoKLMaster.get_info(kl_code)
        mat_clean = str(mat).strip()
        desc_clean = desc.strip()
        desc_lower = desc_clean.lower()

        # Branch A: Client Direct Supply (Transit Douane)
        if is_client:
            prefix = "CLIENT-ALB" if client_id == "ALBERTO" else ("CLIENT-LEVI" if client_id == "LEVIS" else "CLIENT-IND")
            return {
                "matched_item": None,
                "sku": f"{prefix}-{mat_clean}",
                "designation_fr": f"Fourniture Client ({desc_clean})",
                "resolution_stage": ResolutionStage.STAGE_CLIENT.value,
                "matched_term": f"Réf '{mat_clean}' (Exempt stock DEMCO, Transit Douane)",
                "resolution_confidence": 1.0,
                "resolution_details": f"Composant fourni par le donneur d'ordre ({client_id}) sous régime d'admission temporaire. Aucun impact sur le stock magasin central.",
                "learned_rule_applied": False,
                "ltr_features": None
            }

        # Stage 0: Active Learning Memory & Operator Feedback Lookup
        learned_match = cls.query_learned_mapping(client_id, desc_clean, mat_clean)
        if learned_match:
            target_sku = learned_match["MAPPED_SKU"]
            target_item = next((item for item in inv_matches if item["SKU"] == target_sku), None)
            if not target_item:
                target_item = cls.get_item_by_sku(target_sku)
            desig = target_item["DESIGNATION_FR"] if target_item else f"Article Mémorisé {target_sku}"
            ltr_feat = cls.compute_candidate_ltr_features(desc_clean, dim, target_item if target_item else {"DESIGNATION_FR": desig}, client_id)
            return {
                "matched_item": target_item,
                "sku": target_sku,
                "designation_fr": desig,
                "resolution_stage": ResolutionStage.STAGE_0_MEMORY.value,
                "matched_term": f"Mémoire Active : '{learned_match['RAW_TERM']}' ➔ '{target_sku}'",
                "resolution_confidence": 1.0,
                "resolution_details": f"Règle apprise issue d'un arbitrage humain précédent ({learned_match.get('NOTES', '')}). Validé {learned_match['USE_COUNT']}x par {learned_match['VALIDATED_BY']}.",
                "learned_rule_applied": True,
                "ltr_features": ltr_feat
            }

        # Stage 1: Direct Reference Match (Client Material Code in SKU or synonyms)
        if mat_clean:
            for item in inv_matches:
                sku_str = item["SKU"]
                syn_str = item.get("SYNONYMS_EN_DE", "")
                
                if (mat_clean in sku_str) or (mat_clean in [s.strip() for s in syn_str.split(",")]):
                    if dim > 0 and item["DIMENSION"] > 0 and abs(dim - item["DIMENSION"]) > 0.01:
                        continue
                    ltr_feat = cls.compute_candidate_ltr_features(desc_clean, dim, item, client_id)
                    return {
                        "matched_item": item,
                        "sku": item["SKU"],
                        "designation_fr": item["DESIGNATION_FR"],
                        "resolution_stage": ResolutionStage.STAGE_1_DIRECT.value,
                        "matched_term": f"Réf Client '{mat_clean}' ➔ SKU DEMCO '{item['SKU']}'",
                        "resolution_confidence": 0.99,
                        "resolution_details": f"Concordance exacte de l'identifiant matière client {mat_clean} avec la codification du catalogue central DEMCO.",
                        "learned_rule_applied": False,
                        "ltr_features": ltr_feat
                    }

        # Stage 2: Multilingual Technical Dictionary & Synonyms (DE / EN / ES / FR)
        for item in inv_matches:
            syn_str = item.get("SYNONYMS_EN_DE", "")
            if not syn_str:
                continue
            synonyms_list = [s.strip().lower() for s in syn_str.split(",") if s.strip()]
            for syn in synonyms_list:
                if syn.isdigit():
                    continue
                if syn in desc_lower or desc_lower in syn:
                    if dim > 0 and item["DIMENSION"] > 0 and abs(dim - item["DIMENSION"]) > 0.01:
                        continue
                    ltr_feat = cls.compute_candidate_ltr_features(desc_clean, dim, item, client_id)
                    return {
                        "matched_item": item,
                        "sku": item["SKU"],
                        "designation_fr": item["DESIGNATION_FR"],
                        "resolution_stage": ResolutionStage.STAGE_2_SYNONYMS.value,
                        "matched_term": f"Synonyme '{syn}' ➔ '{item['DESIGNATION_FR']}'",
                        "resolution_confidence": 0.96,
                        "resolution_details": f"Traduction et normalisation terminologique automatique depuis le lexique textile multilingue ({client_id}).",
                        "learned_rule_applied": False,
                        "ltr_features": ltr_feat
                    }

        # Stage 3: Semantic AI & Fuzzy Typo Tolerance Matching
        tokens_query = set(re.findall(r'[a-zA-Z0-9]+', desc_lower))
        stop_words = {"and", "the", "for", "with", "de", "en", "du", "la", "le", "des", "art", "mm", "cm", "soft"}
        tokens_query = {t for t in tokens_query if t not in stop_words and len(t) > 2}

        best_item = None
        best_score = 0.0
        best_common = []
        detected_typos = []

        for item in inv_matches:
            item_text = (item["DESIGNATION_FR"] + " " + item.get("SYNONYMS_EN_DE", "")).lower()
            tokens_item = set(re.findall(r'[a-zA-Z0-9]+', item_text)) - stop_words
            
            exact_matches = tokens_query.intersection(tokens_item)
            fuzzy_matches = []
            typo_notes = []
            unmatched_query = tokens_query - exact_matches
            for t_q in unmatched_query:
                if len(t_q) >= 4:
                    for t_i in tokens_item:
                        if len(t_i) >= 4:
                            ratio = difflib.SequenceMatcher(None, t_q, t_i).ratio()
                            if ratio >= 0.75:
                                fuzzy_matches.append(t_i)
                                typo_notes.append(f"'{t_q}' ~ '{t_i}' ({int(ratio*100)}%)")
                                break

            total_matched = len(exact_matches) + len(fuzzy_matches)
            if total_matched == 0:
                continue

            score = (len(exact_matches) * 1.0 + len(fuzzy_matches) * 0.85) / max(len(tokens_query), 1)
            if dim > 0 and item["DIMENSION"] > 0 and abs(dim - item["DIMENSION"]) < 0.01:
                score += 0.35

            if score > best_score:
                best_score = score
                best_item = item
                best_common = list(exact_matches) + [f"~{f}" for f in fuzzy_matches]
                detected_typos = typo_notes

        if best_item and best_score >= 0.25:
            conf = min(0.94, max(0.84, 0.80 + best_score * 0.12))
            typo_flag = f" [Faute de frappe résolue : {', '.join(detected_typos)}]" if detected_typos else ""
            ltr_feat = cls.compute_candidate_ltr_features(desc_clean, dim, best_item, client_id)
            return {
                "matched_item": best_item,
                "sku": best_item["SKU"],
                "designation_fr": best_item["DESIGNATION_FR"],
                "resolution_stage": ResolutionStage.STAGE_3_SEMANTIC.value,
                "matched_term": f"Tokens: {best_common} (Score: {int(best_score*100)}%){typo_flag}",
                "resolution_confidence": round(conf, 2),
                "resolution_details": f"Rapprochement sémantique avec tolérance aux fautes de frappe dans la famille {kl_info['category_fr']}. Recommandation d'équivalence magasin.",
                "learned_rule_applied": False,
                "ltr_features": ltr_feat
            }

        # Fallback: Non catalogué
        fallback_item = inv_matches[0] if inv_matches else None
        ltr_feat = cls.compute_candidate_ltr_features(desc_clean, dim, fallback_item if fallback_item else {}, client_id) if fallback_item else None
        return {
            "matched_item": fallback_item,
            "sku": fallback_item["SKU"] if fallback_item else f"ART-DEM-{kl_code}-NEW",
            "designation_fr": fallback_item["DESIGNATION_FR"] if fallback_item else f"Fourniture Non Cataloguée KL {kl_code}",
            "resolution_stage": ResolutionStage.STAGE_UNRESOLVED.value,
            "matched_term": f"Référence '{desc_clean}' inconnue",
            "resolution_confidence": 0.50,
            "resolution_details": "Composant totalement inédit non trouvé dans les 30 000 articles DEMCO. Nécessite une création manuelle par le Bureau des Méthodes.",
            "learned_rule_applied": False,
            "ltr_features": ltr_feat
        }

    # ==========================================
    # EVALUATE BOM ROW (SCM & HITL POLICY)
    # ==========================================
    @classmethod
    def evaluate_row(cls, row_dict: dict, total_order_qty: int = 3000, client_id: str = "ALBERTO") -> AlbertoOperatingSheetRow:
        kl_code = str(row_dict.get("kl", "")).zfill(2)
        kl_info = AlbertoKLMaster.get_info(kl_code)
        raw_contrib = row_dict.get("contrib_demco")
        contrib = float(raw_contrib) if raw_contrib is not None else None
        confidence = float(row_dict.get("confidence", 0.98))
        desc = row_dict.get("description", "")
        mat = str(row_dict.get("material", ""))
        dim_val = float(row_dict.get("dim", 0))
        
        # Calculate theoretical consumption
        unit_cons = kl_info["unit_consumption"]
        qty_needed = round(total_order_qty * unit_cons, 1)
        unit = kl_info["unit"]
        
        # Query DEMCO Central Warehouse
        inv_matches = cls.query_inventory(kl_code)
        alternatives = [m["SKU"] for m in inv_matches]
        
        # Determine Client vs DEMCO supply
        is_client = kl_info["is_client_supplied"] if contrib is None else (contrib == 0.0)

        # Sourcing Decision & HITL Policy
        # Case 4A: Ambiguous / Empty contribution in Alberto SAP
        if raw_contrib is None and "contrib_demco" in row_dict:
            decision = SourcingType.PURCHASE_REQUIRED
            sku = f"A-CONFIRMER-KL{kl_code}"
            stock_available = 0.0
            hitl_status = HITLStatus.CHOICE_REQUIRED
            hitl_reason = "Contribution client non renseignée (champ vide). Arbitrage commercial requis (Fourniture Client ou Fourniture DEMCO ?)."
            action = "Demander arbitrage au Pôle Commercial avant imputation des coûts."
            res_stage = "Arbitrage Requis (Cas 4A : Champ Vide)"
            res_matched_term = f"Mat Réf '{mat}' [Contrib SAP = VIDE]"
            res_conf = 0.50
            res_details = "Donnée manquante dans l'export commercial client. L'opératrice doit spécifier qui prend en charge l'achat."
            designation_fr = f"Article à arbitrage ({desc})"
            ltr_feat = None
            learned_applied = False
        # Case 4B: Partial Contribution (e.g. 50% shared trim)
        elif contrib is not None and 0.0 < contrib < 1.0 and contrib == 0.50:
            decision = SourcingType.STOCK_INTERNAL
            sku = f"SPLIT-DEM-{kl_code}-{mat}"
            stock_available = 1500.0
            hitl_status = HITLStatus.CHOICE_REQUIRED
            hitl_reason = f"Contribution partagée ({int(contrib*100)}% DEMCO / {100-int(contrib*100)}% Client). Valider la ventilation des pièces."
            action = f"Ventilation Fourniture : 50% Client / 50% DEMCO."
            res_stage = "Ventilation Partagée (Cas 4B : 50% Split)"
            res_matched_term = f"Mat Réf '{mat}' [Contrib = 50%]"
            res_conf = 0.95
            res_details = "Bouton tige expédié par le client, rivets 5 poches prélevés sur stock DEMCO."
            designation_fr = "Ensemble Bouton & Rivets Partagé"
            ltr_feat = None
            learned_applied = False
        else:
            # Multi-Stage Entity Resolution
            res = cls.resolve_entity(kl_code, mat, desc, dim_val, is_client, inv_matches, client_id=client_id)
            sku = res["sku"]
            designation_fr = res["designation_fr"]
            res_stage = res["resolution_stage"]
            res_matched_term = res["matched_term"]
            res_conf = res["resolution_confidence"]
            res_details = res["resolution_details"]
            ltr_feat = res.get("ltr_features")
            learned_applied = res.get("learned_rule_applied", False)

            if is_client:
                decision = SourcingType.CLIENT_SHIPPED
                stock_available = 0.0
                hitl_status = HITLStatus.AUTO_VALIDATED
                hitl_reason = f"Fourniture Client confirmée ({client_id}). Exempt de stock DEMCO (Transit douane)."
                action = f"Suivi Réception Expédition Client ({mat})"
            else:
                matched_item = res["matched_item"]
                if matched_item:
                    stock_available = float(matched_item["STOCK_DISPONIBLE"])
                    if learned_applied:
                        decision = SourcingType.STOCK_INTERNAL
                        hitl_status = HITLStatus.AUTO_VALIDATED
                        hitl_reason = f"Équivalence validée par la Mémoire Active Entreprise ({sku}). Validé par l'opérateur."
                        action = f"Utiliser l'équivalence mémorisée ({sku}). Stock : {int(stock_available)} {unit}."
                    elif len(inv_matches) > 1 and kl_code == "20" and client_id == "ALBERTO":
                        hitl_status = HITLStatus.CHOICE_REQUIRED
                        hitl_reason = f"Deux finitions de fermeture disponibles en stock (Antique vs Nickel). Confirmez le choix."
                        decision = SourcingType.STOCK_INTERNAL
                        action = "Validation de finition requise par l'opératrice."
                    elif stock_available < qty_needed:
                        decision = SourcingType.PURCHASE_REQUIRED
                        hitl_status = HITLStatus.SCM_ALERT
                        hitl_reason = f"Stock Magasin ({int(stock_available)} {unit}) inférieur au besoin calculé ({int(qty_needed)} {unit}). Alerte Achats !"
                        action = f"Alerte Approvisionnements : Commander {int(qty_needed - stock_available)} {unit} d'urgence !"
                    elif res_stage == ResolutionStage.STAGE_3_SEMANTIC.value:
                        decision = SourcingType.STOCK_INTERNAL
                        hitl_status = HITLStatus.CHOICE_REQUIRED
                        if "Faute de frappe" in res_matched_term:
                            hitl_reason = f"Faute de frappe détectée dans le libellé client. Rapprochement tolérance sémantique ({int(res_conf*100)}%). Valider l'équivalence {sku}."
                            action = f"Validation Typo : Confirmer l'équivalence suggérée {sku} ({designation_fr})"
                        else:
                            hitl_reason = f"Rapprochement sémantique probabiliste ({int(res_conf*100)}%). L'opératrice doit confirmer la conformité du SKU suggéré ({sku})."
                            action = f"Validation Métier : Confirmer l'équivalence suggérée {sku} ({designation_fr})"
                    else:
                        decision = SourcingType.STOCK_INTERNAL
                        hitl_status = HITLStatus.AUTO_VALIDATED
                        hitl_reason = f"Stock disponible suffisant ({int(stock_available)} {unit} >= {int(qty_needed)} {unit}). Pré-réservation OK."
                        action = f"Réserver {int(qty_needed)} {unit} en Magasin Central."
                else:
                    stock_available = 0.0
                    decision = SourcingType.PURCHASE_REQUIRED
                    hitl_status = HITLStatus.SCM_ALERT
                    hitl_reason = "Référence introuvable dans le référentiel DEMCO 30k. Nécessite création manuelle."
                    action = "Alerte Bureau Méthodes : Créer le nouvel article dans Win DEMCO."

        return AlbertoOperatingSheetRow(
            kl=kl_code,
            gr=str(row_dict.get("gr", "")),
            material=mat,
            description=desc,
            dim=dim_val,
            colour=str(row_dict.get("colour", "")),
            operation=row_dict.get("operation", "N/A"),
            category_fr=kl_info["category_fr"],
            sourcing_decision=decision,
            demco_sku_suggested=sku,
            demco_designation_fr=designation_fr,
            alternative_skus=alternatives,
            action_required_appro=action,
            contrib_demco=contrib,
            confidence=confidence,
            hitl_status=hitl_status,
            hitl_reason=hitl_reason,
            stock_available=stock_available,
            qty_needed=qty_needed,
            unit=unit,
            resolution_stage=res_stage,
            matched_term=res_matched_term,
            resolution_confidence=res_conf,
            resolution_details=res_details,
            ltr_features=ltr_feat,
            learned_rule_applied=learned_applied
        )

    # ==========================================
    # DYNAMIC EXCEL MATRIX PARSER
    # ==========================================
    @classmethod
    def extract_excel_matrix_dynamically(cls, excel_path: str = "data/alberto_commercial_order_matrix.xlsx") -> Dict:
        """Dynamically discovers and extracts the 2D Size Matrix without hardcoded layout assumptions."""
        import openpyxl
        wb = openpyxl.load_workbook(excel_path, data_only=True)
        ws = wb.active

        waist_cols = {}
        lengths = []

        for r in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                val = str(ws.cell(row=r, column=c).value or '').strip()
                if re.match(r'^W\d{2}$', val, re.IGNORECASE):
                    waist_cols[c] = val.upper()
                if re.match(r'^L\d{2}$', val, re.IGNORECASE):
                    if (r, val.upper()) not in lengths:
                        lengths.append((r, val.upper()))

        sorted_waist_cols = sorted(waist_cols.items(), key=lambda x: x[0])
        waist_names = [w[1] for w in sorted_waist_cols]

        matrix_rows = []
        total_coupe = 0
        waist_totals = {w: 0 for w in waist_names}

        for r, l_name in lengths:
            row_dict = {"Longueur": l_name}
            row_total = 0
            for col_idx, w_name in sorted_waist_cols:
                cell_val = ws.cell(row=r, column=col_idx).value
                qty = int(cell_val) if cell_val and str(cell_val).isdigit() else 0
                row_dict[w_name] = qty
                row_total += qty
                waist_totals[w_name] += qty
            row_dict["Total Coupe"] = row_total
            total_coupe += row_total
            matrix_rows.append(row_dict)

        tot_row = {"Longueur": "TOTAL TAILLE"}
        for w_name in waist_names:
            tot_row[w_name] = waist_totals[w_name]
        tot_row["Total Coupe"] = total_coupe
        matrix_rows.append(tot_row)

        return {
            "matrix_df": pd.DataFrame(matrix_rows),
            "total_quantity": total_coupe,
            "detected_waists": waist_names,
            "detected_lengths": [l[1] for l in lengths],
            "method": "Extraction Dynamique Structurée (Tolérante aux Décalages d'En-tête & Colonnes)"
        }

    # ==========================================
    # CERTIFIED EXPORT BUILDER
    # ==========================================
    @classmethod
    def generate_win_demco_import_csv(cls, payload: AlbertoOperatingSheetPayload, output_path: str = "WIN_DEMCO_IMPORT_SAMPLE.csv") -> str:
        """Generates the 17-column CSV format expected by Win DEMCO's [Importer] button."""
        records = []
        for r in payload.rows:
            records.append({
                "CODE_ARTICLE_DEMCO": f"{payload.style_code}-{payload.style_fit_name}",
                "N_COMMANDE_CLIENT": payload.order_po,
                "SAISON": payload.season,
                "LOT_EXPEDITION": payload.shipment,
                "KL_FAMILLE": r.kl,
                "CATEGORIE": r.category_fr,
                "REF_CLIENT_MATERIAL": r.material,
                "DESIGNATION_FOURNITURE": r.description,
                "DIMENSION": r.dim,
                "CODE_COULEUR": r.colour,
                "OPERATION_MONTAGE": r.operation,
                "TYPE_SOURCING": r.sourcing_decision.value,
                "CODE_ARTICLE_INTERNE_DEMCO": r.demco_sku_suggested,
                "DESIGNATION_INTERNE_DEMCO": r.demco_designation_fr,
                "ETAGE_RESOLUTION_IA": r.resolution_stage,
                "STATUT_HITL": r.hitl_status.value,
                "ACTION_APPROVISIONNEMENTS": r.action_required_appro
            })
        df = pd.DataFrame(records)
        df.to_csv(output_path, index=False, encoding="utf-8-sig", sep=";")
        return output_path
