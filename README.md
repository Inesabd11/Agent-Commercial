# Agent-Commercial 👖🤖

> **Passerelle Commerciale Multi-Donneurs d'Ordres & Orchestrateur Agentique Borné pour l'Export Textile : Décodage Multimodal des Spécifications SAP / Centric PLM (Alberto GmbH, Levi Strauss & Co., Inditex), Résolution Sémantique à 4 Étages avec Mémoire Active d'Entreprise, Tolérance aux Fautes de Frappe & Contrôle SCM pour Win DEMCO ERP.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Streamlit 1.40+](https://img.shields.io/badge/streamlit-1.40%2B-FF4B4B.svg)](https://streamlit.io/)
[![Google Gemini VLM](<https://img.shields.io/badge/AI-Gemini%203.8%20Flash%20Multimodal-orange.svg>)](https://ai.google.dev/)
[![OpenRouter Qwen Failover](<https://img.shields.io/badge/Failover-Qwen%202.5%20VL%2072B-blue.svg>)](https://openrouter.ai/)
[![Tests Passing](<https://img.shields.io/badge/tests-166%20%2F%20166%20passed-brightgreen.svg>)](Prototype/test_app_comprehensive.py)
[![ERP Ready](<https://img.shields.io/badge/ERP-Win%20DEMCO%20SQL-blueviolet.svg>)](Prototype/alberto_engine.py)

> 🤝 **Handover Note for Collaborators**: Taking over or collaborating on this project? Read the dedicated [HANDOVER.md](HANDOVER.md) engineering and onboarding guide for a full breakdown of the AI components, business domain, and 3-minute quickstart.

---

## 📌 Sommaire

0. [Guide de Passation Collaboreur (Handover Guide)](HANDOVER.md)
1. [Contexte Industriel &amp; Mission Multi-Clients](#1-contexte-industriel--mission-multi-clients)
2. [Structure du Répertoire](#2-structure-du-répertoire)
3. [Architecture Système &amp; Pipeline](#3-architecture-système--pipeline)
4. [Les 4 Piliers Stratégiques pour la DSI](#4-les-4-piliers-stratégiques-pour-la-dsi)
5. [Cascade de Résolution Sémantique à 4 Étages &amp; Mémoire Active](#5-cascade-de-résolution-sémantique-à-4-étages--mémoire-active)
6. [Learning-to-Rank (LTR) &amp; Scoring des Candidats](#6-learning-to-rank-ltr--scoring-des-candidats)
7. [Matrice des 6 Jeux de Données d&#39;Essais Industriels](#7-matrice-des-6-jeux-de-données-dessais-industriels)
8. [Guide de Démarrage Rapide](#8-guide-de-démarrage-rapide)
9. [Suite de Tests Automatisés (166 Tests)](#9-suite-de-tests-automatisés-166-tests)

---

## 1. Contexte Industriel & Mission Multi-Clients

### Le Pôle Export DE.M.CO

**DE.M.CO** (Moknine / Monastir, Tunisie) est un leader euro-méditerranéen de la confection et du délavage denim (+4 000 collaborateurs). L'entreprise opère pour les plus grands donneurs d'ordres mondiaux :

* **Alberto GmbH & Co. KG** (Allemagne) : Spécifications SAP Operating Sheet (PDF en allemand technique) et bordereaux matriciels $W \times L$.
* **Levi Strauss & Co.** (USA / UE) : Fiches Centric PLM, toiles rigides Cone Mills Selvedge, rivets cuivre vintage, broderies Arcuate Gold.
* **Inditex / Zara Man** (Espagne) : Modèle Fast Fashion express (cycle de 10 jours), denim super-stretch, conformité chimique ZDHC avec QR Code.

### La Rupture Opérationnelle Résolue

* **Avant :** L'opératrice commerciale passait **4 à 5 heures par dossier** à décoder le document technique, rechercher manuellement les correspondances parmi les **30 000 références du magasin DEMCO**, et recalculer les consommations brutes avec perte atelier.
* **Après :** Ingestion complète ramenée à **moins de 2 minutes**, auto-validation à **> 90%**, et arbitrage guidé par exception (*Human-in-the-Loop*) sur les seules ambiguïtés critiques.

---

## 2. Structure du Répertoire

```
Agent-Commercial/
├── .github/                           # Configurations GitHub & consignes d'ingénierie
│   ├── copilot-instructions.md
│   └── instructions/
│       └── mermaid.instructions.md
├── Prototype/                         # Prototype Industriel Opérationnel Streamlit
│   ├── app.py                         # Application Web Opérateur (5 modes écran, PDF interactif & Onglet DSI)
│   ├── alberto_engine.py              # Moteur métier multi-clients, cascade 4 étages, mémoire active & LTR
│   ├── generate_excel_report.py       # Générateur du classeur Excel exécutif multi-onglets formaté
│   ├── extractor.py                   # Helper d'extraction multimodale VLM (Gemini / PyMuPDF)
│   ├── demco_inventory.db             # Base SQLite magasin central (30 000 SKU, clients & mémoire active)
│   ├── setup_mock_db.py               # Générateur et semeur de la base SQLite
│   ├── generate_all_mock_dossiers.py  # Générateur des 6 dossiers scellés multi-clients
│   ├── test_app_comprehensive.py      # Suite de tests automatisés (166 tests - 100% succès)
│   ├── data/                          # Dossiers physiques scellés (inputs/ originaux & outputs/ certifiés)
│   │   ├── dossiers/                  # S272_PO13546, S272_PO13800, S273_PO14100, S272_PO13690, LEVIS_PO88210, INDITEX_PO55401
│   │   ├── alberto_operating_sheet_*.pdf
│   │   └── alberto_commercial_order_matrix.xlsx
│   ├── supports/                      # Documentation métier et roadmap industrielle
│   │   ├── CLIENT_ALBERTO_WORKFLOW.md
│   │   └── USE_CASES_AND_ROADMAP.md
│   ├── scripts/                       # Scripts de diagnostic et bancs d'essai expérimentaux
│   ├── Gemini api key/                # Répertoire de clés d'API (api.txt.example inclus)
│   └── requirements.txt               # Dépendances Python du prototype
├── ARCHITECTURE.md                    # Spécification technique d'architecture détaillée
├── HANDOVER.md                        # Guide de passation & explications IA pour ingénieurs
├── requirements.txt                   # Dépendances racine
├── .gitignore                         # Règles strictes d'exclusion de sécurité
└── README.md                          # Documentation maîtresse du projet
```

---

## 3. Architecture Système & Pipeline

```mermaid
flowchart LR
    classDef client fill:#EFF6FF,stroke:#2563EB,stroke-width:2px,color:#1E3A8A,rx:6px,font-weight:bold
    classDef ai fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#78350F,rx:6px,font-weight:bold
    classDef core fill:#ECFDF5,stroke:#059669,stroke-width:2px,color:#064E3B,rx:6px,font-weight:bold
    classDef ui fill:#FDF2F8,stroke:#DB2777,stroke-width:2px,color:#831843,rx:6px,font-weight:bold
    classDef export fill:#F8FAFC,stroke:#475569,stroke-width:2px,color:#0F172A,rx:6px,font-weight:bold

    subgraph S1 ["1. Donneurs d'Ordres Export"]
        C1["Alberto GmbH<br/>(SAP PDF + Matrice WxL)"]:::client
        C2["Levi Strauss & Co.<br/>(Centric PLM Tech Pack)"]:::client
        C3["Inditex / Zara Man<br/>(Fast Fashion Matrix 10J)"]:::client
    end

    subgraph S2 ["2. Ingestion & Vision AI"]
        PyMuPDF["PyMuPDF (fitz)<br/>Rendu Vectoriel & Boxes"]:::ai
        Gemini["Gemini 3.8 Flash<br/>Extraction Multimodale"]:::ai
        MatrixParser["Extracteur Matriciel<br/>Heuristique Dynamique"]:::ai
    end

    subgraph S3 ["3. Noyau Métier DE.M.CO (Bounded Agent)"]
        Memory["Étage 0 : Mémoire Active<br/>Apprentissage Opérateur"]:::core
        EntityResolver["Résolution 4 Étages<br/>Tolérance Typo & LTR"]:::core
        StockCalculator["Calculateur SCM<br/>Besoins Bruts & Pertes"]:::core
        SQLite[("demco_inventory.db<br/>30k SKU, Clients, Mémoire")]:::core
    end

    subgraph S4 ["4. Console Opérateur Streamlit"]
        Viewer["Lecteur PDF Interactif<br/>Zoom +/-, Pan & Scrolls"]:::ui
        LayoutBar["Agencement 5 Modes<br/>50/50, Focus PDF, Focus ERP"]:::ui
        Tabs["Console HITL 6 Onglets<br/>Ingestion, BOM, SCM, DSI"]:::ui
    end

    subgraph S5 ["5. Passerelle Win DEMCO"]
        CSV["WIN_DEMCO_IMPORT.csv<br/>Fichier Plat 17 Colonnes"]:::export
        Excel["RAPPORT_SCM.xlsx<br/>Classeur Exécutif Multi-Onglets"]:::export
    end

    C1 & C2 & C3 --> PyMuPDF & Gemini & MatrixParser
    PyMuPDF -. Synchronisation .-> Viewer
    Gemini --> EntityResolver
    MatrixParser --> EntityResolver

    EntityResolver <--> Memory
    Memory <--> SQLite
    EntityResolver <--> SQLite
    EntityResolver --> StockCalculator
    StockCalculator <--> SQLite

    EntityResolver --> Tabs
    StockCalculator --> Tabs
    Tabs -. Focus Ligne .-> Viewer

    Tabs ==> CSV & Excel
```

---

## 4. Les 4 Piliers Stratégiques pour la DSI

1. **Architecture Agentique Bornée (*Bounded Agent*) :** L'agent utilise le VLM pour interpréter les variations de documents techniques, mais l'injection dans Win DEMCO est sécurisée par des garde-fous déterministes.
2. **Plateforme Multi-Donneurs d'Ordres :** Plus de développements ad-hoc par client. Un socle unifié accueille des adaptateurs pour Alberto, Levi's et Inditex.
3. **Mémoire Active d'Entreprise :** Tout arbitrage humain est enregistré dans `DEMCO_LEARNED_MAPPINGS` et appliqué avec 100% de confiance aux commandes futures.
4. **Learning-to-Rank (LTR) Transparent :** Au lieu d'entraîner prématurément un modèle ML sans données suffisantes, le système calcule et expose un vecteur de scoring à 5 dimensions ($f_1 \dots f_5$).

---

## 5. Cascade de Résolution Sémantique à 4 Étages & Mémoire Active

* **Étage 0 — Mémoire Active d'Entreprise (Apprentissage Opérateur) :** Rapprochement direct avec les arbitrages humains précédents enregistrés en base. Confiance = 100%.
* **Flux Dédié — Fourniture Client Directe (Admission Temporaire) :** Matières expédiées sous douane par le client (Contrib = 0). Aucun impact sur le stock magasin DEMCO.
* **Étage 1 — Match Référence Directe :** Identification exacte de la référence client dans la codification article ou les alias DEMCO. Confiance = 99%.
* **Étage 2 — Dictionnaire Multilingue Technique (DE / EN / ES / FR) :** Traduction terminologique spécialisée confection (*Taschenfutter* $\rightarrow$ Doublure, *Bundvlies* $\rightarrow$ Thermocollant). Confiance = 96%.
* **Étage 3 — IA Sémantique & Tolérance aux Fautes de Frappe :** Algorithme hybride associant distance de Levenshtein et analyse par sous-chaînes de tokens. Confiance = 84% à 94%.

---

## 6. Learning-to-Rank (LTR) & Scoring des Candidats

Pour chaque candidat extrait du catalogue magasin, le système calcule le score composite :

$$
S_{\text{rank}} = 0.35 f_{\text{text}} + 0.25 f_{\text{dim}} + 0.20 f_{\text{cat}} + 0.10 f_{\text{col}} + 0.10 f_{\text{freq}}
$$

* $f_{\text{text}}$ : Similarité textuelle normalisée de Levenshtein entre le libellé client et l'article magasin $\in [0, 1]$.
* $f_{\text{dim}}$ : Concordance exacte de la dimension technique ($1.0$ ou $0.0$).
* $f_{\text{cat}}$ : Concordance de la famille fonctionnelle KL ($1.0$).
* $f_{\text{col}}$ : Concordance de couleur ($0.85$ à $1.0$).
* $f_{\text{freq}}$ : Fréquence de sélection historique par l'opératrice $\in [0, 1]$.

---

## 7. Matrice des 6 Jeux de Données d'Essais Industriels

| Identifiant Dossier | Donneur d'Ordre    | Modèle / Fit       | Cas d'Usage Métier                         | Particularités Techniques                                               |
| :------------------ | :----------------- | :------------------ | :------------------------------------------ | :----------------------------------------------------------------------- |
| `S273_PO14100`    | Alberto GmbH       | 9250 · CHINO RELAX | **Cas 1 : Nouveau Modèle Inédit**   | Chino gabardine, faute de frappe résolue (*Bundvliss soft 30m*).      |
| `S272_PO13800`    | Alberto GmbH       | 7210 · IAN         | **Cas 2 : Répétition Stricte 100%** | Répétition parfaite saison 271, bypass complet de saisie.              |
| `S272_PO13546`    | Alberto GmbH       | 8457 · BILL        | **Cas 3 : Variante Modifiée**        | Modification de dimension de zip, alerte rupture fil KUMA.               |
| `S272_PO13690`    | Alberto GmbH       | 6100 · ROB SLIM    | **Cas 4 : Contribution Ambiguë**     | Zip avec contribution vide (arbitrage requis), boutons partagés à 50%. |
| `LEVIS_PO88210`   | Levi Strauss & Co. | 501 · ORIGINAL FIT | **Cas 5 : Multi-Clients Centric PLM** | Tech pack anglais, Selvedge Cone Mills, rivets cuivre, arcuate gold.     |
| `INDITEX_PO55401` | Inditex / Zara Man | ZARA · SLIM RAW    | **Cas 6 : Fast Fashion Express 10J**  | Matrice de coupe express (8 000 pcs), traçabilité chimique QR ZDHC.    |

---

## 8. Guide de Démarrage Rapide

```bash
cd Agent-Commercial/Prototype

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Initialiser la base SQLite multi-clients et les 6 dossiers
python setup_mock_db.py
python generate_all_mock_dossiers.py

# 4. Lancer la console opérateur Streamlit
streamlit run app.py
```

---

## 9. Suite de Tests Automatisés (166 Tests)

Pour lancer la suite de tests unitaires et d'intégration complète :

```bash
python test_app_comprehensive.py
```

Résultats : **166 / 166 tests validés avec succès (100%)** couvrant :

* L'intégrité de la base SQLite et des tables de mémoire active.
* Le moteur de diagnostic de styles et les 6 cas d'usage multi-clients.
* La cascade sémantique à 4 étages et le calcul des features LTR.
* La persistance des règles apprises par apprentissage actif.
* L'isolation des clés API et le scellage physique des dossiers disque.
