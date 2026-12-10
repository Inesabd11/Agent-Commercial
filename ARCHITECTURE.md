# DE.M.CO — Architecture Technique & Spécifications de la Passerelle Win DEMCO Multi-Donneurs d'Ordres

> **Document de Référence Technique & DSI**
> Complément technique et structurel du manuel opérationnel [README.md](file:///c:/Users/GIGABYTE/projects/DEMCO/README.md).

---

## 1. Vue d'Ensemble des Flux & Composants Système Multi-Clients

```mermaid
flowchart LR
    %% Modern Industrial Palette (Theme-Safe & High Contrast)
    classDef client fill:#EFF6FF,stroke:#2563EB,stroke-width:2px,color:#1E3A8A,rx:6px
    classDef ai fill:#F5F3FF,stroke:#7C3AED,stroke-width:2px,color:#4C1D95,rx:6px
    classDef core fill:#ECFDF5,stroke:#059669,stroke-width:2px,color:#064E3B,rx:6px
    classDef ui fill:#FFFBEB,stroke:#D97706,stroke-width:2px,color:#78350F,rx:6px
    classDef db fill:#F8FAFC,stroke:#475569,stroke-width:2px,color:#0F172A,rx:6px
    classDef export fill:#F0FDF4,stroke:#16A34A,stroke-width:2px,color:#14532D,rx:6px

    subgraph S1 ["1. Donneurs d'Ordres Export"]
        C1["Alberto GmbH<br/>(SAP PDF + Matrice WxL)"]:::client
        C2["Levi Strauss & Co.<br/>(Centric PLM + Cutting Ticket)"]:::client
        C3["Inditex / Zara Man<br/>(Fast Fashion Matrix 10J)"]:::client
    end

    subgraph S2 ["2. Ingestion & Vision Multimodale"]
        PyMuPDF["PyMuPDF (fitz)<br/>Rendu Vectoriel & Boxes"]:::ai
        Gemini["Gemini 3.8 Flash<br/>Extraction Multimodale"]:::ai
        MatrixParser["Extracteur Matriciel Dynamique<br/>Tailles & Longueurs (W x L)"]:::ai
    end

    subgraph S3 ["3. Noyau Métier DE.M.CO (Bounded Agent)"]
        Memory["Étage 0 : Mémoire Active<br/>Règles Apprises par HITL"]:::core
        EntityResolver["Résolution 4 Étages & LTR<br/>Typo Tolerance & Ranking"]:::core
        DiffEngine["SCM Diff Engine<br/>Cas 1 / 2 / 3 / 4 / 5 / 6"]:::core
        StockCalculator["Calculateur SCM<br/>Besoins Bruts & Marges de Perte"]:::core
        SQLite[("demco_inventory.db<br/>30 000 SKU, Clients & Mémoire")]:::db
    end

    subgraph S4 ["4. Console Opérateur Streamlit (app.py)"]
        Viewer["Lecteur PDF Interactif<br/>Zoom +/-, Pan & Scrolls"]:::ui
        LayoutBar["Agencement Écran 5 Modes<br/>50/50, Focus PDF, Focus ERP"]:::ui
        Tabs["Console HITL 6 Onglets<br/>Ingestion, BOM, SCM, Vision DSI"]:::ui
    end

    subgraph S5 ["5. Passerelle Win DEMCO ERP"]
        CSV["WIN_DEMCO_IMPORT.csv<br/>Fichier Plat 17 Colonnes Normalisé"]:::export
        Excel["RAPPORT_SCM.xlsx<br/>Classeur Exécutif Multi-Onglets Formaté"]:::export
    end

    C1 & C2 & C3 --> PyMuPDF & Gemini & MatrixParser
    PyMuPDF -. Synchronisation .-> Viewer
    Gemini --> EntityResolver
    MatrixParser --> DiffEngine

    EntityResolver <--> Memory
    Memory <--> SQLite
    EntityResolver <--> SQLite
    DiffEngine <--> SQLite
    EntityResolver --> StockCalculator
    StockCalculator <--> SQLite

    DiffEngine --> Tabs
    EntityResolver --> Tabs
    StockCalculator --> Tabs
    Tabs -. Focus Ligne .-> Viewer

    Tabs ==> CSV & Excel
```

---

## 2. Les 4 Piliers Industriels & Vision DSI

| Pilier Stratégique | Implémentation Prototype DE.M.CO | Bénéfice pour la Direction |
| :--- | :--- | :--- |
| **1. Orchestration Agentique Bornée (*Bounded Agent*)** | L'IA interprète les documents hétérogènes (VLM) mais les règles de gestion (pertes, sourcing, validation) et l'injection ERP restent strictement déterministes. | Aucun risque d'hallucination financière ou d'écriture sauvage dans la base de production Win DEMCO. |
| **2. Passerelle Multi-Clients Modulaire** | Prise en charge native d'**Alberto GmbH** (SAP), **Levi Strauss & Co.** (Centric PLM) et **Inditex / Zara Man** (Fast Fashion). | Unification du pôle commercial : un seul outil pour toutes les marques sans silos logiciels. |
| **3. Mémoire Active d'Entreprise (*HITL Learning*)** | Table `DEMCO_LEARNED_MAPPINGS` : tout arbitrage humain (correction de faute de frappe, alias matière) est mémorisé avec horodatage et auteur. | L'outil devient plus intelligent à chaque PO traité sans nécessiter de ré-entraînement lourd de modèle. |
| **4. Fondations *Learning-to-Rank* (LTR)** | Calcul temps réel d'un vecteur de caractéristiques à 5 dimensions ($f_1 \dots f_5$) pour classer les candidats magasin. | Préparation rigoureuse des données pour un modèle LambdaMART/XGBoost lorsque le volume de labels sera suffisant. |

---

## 3. Cascade de Résolution Sémantique à 4 Étages

```mermaid
flowchart TD
    Q["Libellé Fourniture Client<br/>(ex: 'Bundvliss soft 30m waisband')"] --> BClient{Fourniture Client ?<br/>Contrib = 0}
    
    BClient -- Oui --> RClient["Flux Dédié : Fourniture Client Directe<br/>(Transit Douane, Confiance 100%, Stock = 0)"]
    
    BClient -- Non --> E0{Étage 0 : Mémoire Active ?<br/>Arbitrage Opérateur Précédent}
    E0 -- Match --> R0["🟢 Étage 0 : Règle Apprise Mémorisée<br/>(Confiance 100%, Validé par le Pôle Commercial)"]
    
    E0 -- Non --> E1{Étage 1 : Code SAP Exact ?<br/>Réf Matière dans SKU ou Alias}
    E1 -- Match --> R1["🟢 Étage 1 : Match Référence Directe<br/>(Confiance 99%, SKU Identifié)"]
    
    E1 -- Non --> E2{Étage 2 : Dictionnaire Multilingue ?<br/>Lexique DE / EN / ES / FR}
    E2 -- Match --> R2["🟢 Étage 2 : Traduction Synonyme Technique<br/>(Confiance 96%, Normalisation)"]
    
    E2 -- Non --> E3{Étage 3 : IA Sémantique & Typos ?<br/>Levenshtein + Recouvrement Tokens}
    E3 -- Score >= 0.25 --> R3["🟡 Étage 3 : Rapprochement Sémantique Probabiliste<br/>(Confiance 84-94%, Arbitrage HITL Conseillé)"]
    
    E3 -- Échec --> RFallback["🔴 Non Référencé (Création Article Requise)<br/>(Alerte Bureau des Méthodes)"]
```

---

## 4. Formulation Mathématique du *Learning-to-Rank* (LTR)

Pour chaque candidat $c$ extrait du magasin central pour une classe d'articles donnée, le système calcule le vecteur de caractéristiques $\mathbf{f}(q, c)$ :

$$S_{\text{rank}}(q, c) = w_1 f_{\text{text}}(q, c) + w_2 f_{\text{dim}}(q, c) + w_3 f_{\text{cat}}(q, c) + w_4 f_{\text{col}}(q, c) + w_5 f_{\text{freq}}(c)$$

Avec les pondérations heuristiques calibrées pour la confection textile :
* $w_1 = 0.35$ : Similarité textuelle normalisée de Levenshtein entre le libellé client et la désignation magasin $\in [0, 1]$.
* $w_2 = 0.25$ : Concordance dimensionnelle ($1.0$ si les dimensions coïncident ou si l'article est adimensionnel, sinon $0.0$).
* $w_3 = 0.20$ : Concordance de la famille fonctionnelle KL ($1.0$ si même famille textile).
* $w_4 = 0.10$ : Concordance de la nuance ou code couleur client ($0.85$ à $1.0$).
* $w_5 = 0.10$ : Fréquence d'utilisation historique issue de la table de mémoire active $\min(1.0, 0.2 \times N_{\text{validations}})$.

> [!NOTE]
> **Pourquoi ne pas entraîner un modèle XGBoost / LambdaMART immédiatement ?**
> Un modèle de ranking machine learning supervisé nécessite des milliers d'exemples négatifs et positifs représentatifs. Entraîner prématurément un modèle sur 20 lignes produirait du surapprentissage néfaste. Le prototype collecte et structure ces vecteurs à chaque clic de l'opérateur pour bâtir le jeu de données d'entraînement certifié.

---

## 5. Matrice des 6 Jeux de Données d'Essais Industriels

Le répertoire `Prototype/data/dossiers/` intègre 6 dossiers complets scellés (PDF vectoriel, JSON multimodal, Bordereau Excel $W \times L$, manifeste d'intégrité) :

| Identifiant Dossier | Donneur d'Ordre | Modèle / Fit | Cas d'Usage Métier | Particularités Techniques Testées |
| :--- | :--- | :--- | :--- | :--- |
| `S273_PO14100` | Alberto GmbH | 9250 · CHINO RELAX | **Cas 1 : Nouveau Modèle Inédit** | Toile chino gabardine inédite, résolution faute de frappe (*Bundvliss soft 30m* $\rightarrow$ `THERM-30MM-STD`). |
| `S272_PO13800` | Alberto GmbH | 7210 · IAN | **Cas 2 : Répétition Stricte 100%** | Concordance totale avec la saison 271, bypass complet de saisie, raccordement PO immédiat. |
| `S272_PO13546` | Alberto GmbH | 8457 · BILL | **Cas 3 : Variante Modifiée** | Changement de zip (12cm $\rightarrow$ 14cm), alerte rupture de stock magasin sur fil KUMA (14 spools dispos). |
| `S272_PO13690` | Alberto GmbH | 6100 · ROB SLIM | **Cas 4 : Contribution Ambiguë** | Zip sous-patte avec contribution SAP laissée vide (arbitrage 1-clic), bouton tige/rivets à 50% partagé. |
| `LEVIS_PO88210` | Levi Strauss & Co. | 501 · ORIGINAL FIT | **Cas 5 : Multi-Clients Centric PLM** | Spécification technique en anglais, Denim Selvedge Cone Mills, rivets cuivre 6-prong, fil arcuate gold, jacron cuir officiel. |
| `INDITEX_PO55401` | Inditex / Zara Man | ZARA · SLIM RAW | **Cas 6 : Fast Fashion Express 10J** | Matrice de coupe rapide (8 000 pcs), traçabilité chimique ZDHC avec étiquette QR-Code, boutons Zamak noir mat. |

---

## 6. Schéma Relationnel SQLite (`demco_inventory.db`)

```mermaid
erDiagram
    DEMCO_CLIENTS ||--o{ DEMCO_STYLES_HISTORY : "détient"
    DEMCO_CLIENTS ||--o{ DEMCO_LEARNED_MAPPINGS : "enregistre"
    DEMCO_INVENTORY ||--o{ DEMCO_LEARNED_MAPPINGS : "cible"

    DEMCO_CLIENTS {
        string CLIENT_ID PK "ALBERTO, LEVIS, INDITEX"
        string CLIENT_NAME "Nom de l'entreprise"
        string COUNTRY "Pays donneur d'ordre"
        string FORMAT_TECHPACK "Format de spécification (SAP, Centric...)"
        real DEFAULT_LOSS_MARGIN "Taux de déchet standard (1.5% - 3%)"
        int LEAD_TIME_DAYS "Délai de livraison standard"
        int ACTIVE "1 = Actif"
    }

    DEMCO_INVENTORY {
        string SKU PK "Code article interne magasin"
        string KL_CODE "Classe fonctionnelle (03 à 70)"
        string CATEGORIE_FR "Libellé de famille en français"
        string DESIGNATION_FR "Désignation normalisée magasin"
        string SYNONYMS_EN_DE "Mots-clés multilingues (DE/EN/ES)"
        real DIMENSION "Dimension technique (mm ou cm)"
        string COULEUR_CODE "Code nuance usine"
        string UNITE "Mtr, YD, PC, Spool"
        real STOCK_DISPONIBLE "Quantité réelle en magasin Moknine"
        real PRIX_UNITAIRE_DT "Prix unitaire en Dinars Tunisiens"
    }

    DEMCO_STYLES_HISTORY {
        string STYLE_CODE PK "Code modèle client"
        string CLIENT_ID FK "Clé client"
        string STYLE_NAME "Nom commercial du fit"
        string HISTORIC_SEASON "Saison de référence archivée"
        string HISTORIC_BOM_JSON "Nomenclature technique scellée"
    }

    DEMCO_LEARNED_MAPPINGS {
        int ID PK "Auto-incrément"
        string CLIENT_ID FK "Clé client"
        string RAW_TERM "Libellé brut ou faute de frappe"
        string MAPPED_SKU FK "Référence DEMCO associée"
        string VALIDATED_BY "Identité de l'opérateur (Pôle Commercial)"
        string VALIDATION_TIMESTAMP "Date et heure de l'arbitrage"
        int USE_COUNT "Nombre de réutilisations automatiques"
        string NOTES "Commentaire métier"
    }
```

---

## 7. Conformité & Gouvernance de Déploiement

1. **Isolation des Clés et Secrets :** Les clés privées (`api.txt`, `openrouterapi.txt`) et environnements virtuels (`.venv/`) sont strictement exclus du contrôle de version via `.gitignore`.
2. **Scellage Physique Disque :** Chaque dossier de commande est scellé dans `data/dossiers/{DOSSIER_ID}/` avec une séparation physique étanche entre `inputs/` (actifs originaux verrouillés en lecture seule) et `outputs/` (exports certifiés générés avec horodatage).
3. **Traçabilité SCM :** Aucune écriture n'est exécutée directement dans la base de production Win DEMCO sans validation humaine explicite (HITL), garantissant une immunité totale contre les réclamations clients ou blocages de coupe.
