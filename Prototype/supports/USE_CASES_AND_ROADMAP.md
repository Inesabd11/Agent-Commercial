# DE.M.CO — Architecture d'Ingestion Technique, Cas d'Usage & Feuille de Route
**Date de mise à jour :** 18 Novembre 2026  
**Auteur :** Équipe Ingénierie IA & Systèmes d'Information (DSI DE.M.CO)  
**Périmètre :** Ingestion automatisée des Tech Packs clients (Alberto GmbH) vers l'ERP Win DEMCO

---

## 1. Contexte & Modèle Relationnel ERP

### 1.1 La Problématique Opérationnelle
Avant ce projet, le traitement d'une fiche technique client (Operating Sheet Alberto SAP) par le pôle commercial (Nadine et son équipe) nécessitait entre **3 et 5 heures de travail manuel** :
1. Téléchargement manuel depuis le portail Alberto SAP via clé YubiKey (authentification matérielle FIDO2).
2. Lecture visuelle du document PDF et décodage manuel des 7 colonnes SAP (`KL`, `GR`, `material`, `description`, `dim`, `colour`, `operation`).
3. Travail de "pivot d'écran" : recherche manuelle référence par référence dans la fenêtre de consultation de stock de Win DEMCO (30 000 articles).
4. Saisie manuelle champ par champ dans Win DEMCO.
5. Rédaction manuelle d'emails au Service Approvisionnements / Achats Fournitures en cas de rupture de stock.

### 1.2 Le Schéma Relationnel Win DEMCO ("Article First, Commande Second")
L'ERP Win DEMCO applique une contrainte stricte d'intégrité référentielle : un **Bon de Commande (Ordre de Fabrication)** ne peut pas être créé dans le vide ; il doit obligatoirement pointer vers un **Article** existant, lequel est rattaché à un **Style (Modèle)** et possède une **Nomenclature (BOM)**.

```mermaid
erDiagram
    CLIENT ||--o{ STYLE : "possede"
    STYLE ||--o{ ARTICLE : "decline en coloris/delavage"
    ARTICLE ||--o{ NOMENCLATURE_BOM : "consomme"
    NOMENCLATURE_BOM }o--|| STOCK_MAGASIN : "reserve"
    ARTICLE ||--o{ ORDRE_COMMANDE : "est commande par"
    ORDRE_COMMANDE ||--o{ GRILLE_TAILLES : "repartit par"

    STYLE {
        string Code_Style "Ex: 8457"
        string Nom_Coupe "Ex: BILL (Regular 5-Pockets)"
        string Patronage_CAD "Lectra Modaris MDL"
    }
    ARTICLE {
        string Code_Article "Ex: 8457-BILL-COL0005"
        string Ref_Tissu_KL03 "Organic Denim 11oz"
        string Recette_Delavage "Stone Wash + Moustache"
    }
    NOMENCLATURE_BOM {
        string Code_Article_FK "8457-BILL-COL0005"
        string KL_Famille "KL 10 a 70"
        string Code_SKU_DEMCO "DOUB-ALOE, FERM-14, etc."
        float Consommation_Unitaire "m, yd, pcs, spools"
    }
    ORDRE_COMMANDE {
        string Numero_PO "Ex: 13546"
        string Code_Article_FK "8457-BILL-COL0005"
        int Quantite_Totale "3000 pcs"
        string Lot_Expedition "5874"
        date Echeance_Livraison "18/11/2026"
    }
```

---

## 2. Matrice des 3 Cas d'Usage Majeurs ("Style Check Logic")

Le module d'ingestion interroge la base Win DEMCO en amont et classe automatiquement chaque dossier dans l'un des 3 cas suivants :

### Cas 1 : Nouveau Modèle (`STATUS: NOUVEAU_STYLE`)
* **Déclencheur :** Le code modèle (ex: `9250 - CHINO RELAX`) n'existe nulle part dans le référentiel historique de DEMCO.
* **Risque métier :** Élevé si le dossier n'est pas créé dans le bon ordre séquentiel.
* **Action automatisée :**
  1. Création de la fiche **Style** maître dans Win DEMCO.
  2. Création de l'**Article** produit fini.
  3. Génération et rattachement des **12 lignes de Nomenclature (BOM)**.
  4. Création du **Bon de Commande (PO)** avec ses quantités et son lot d'expédition.
* **Validation HITL :** L'opératrice contrôle la conformité des données d'en-tête et valide la création complète.

---

### Cas 2 : Répétition Stricte (`STATUS: REPETITION_IDENTIQUE`)
* **Déclencheur :** Le modèle existe déjà dans Win DEMCO (ex: `7210 - IAN`), et la comparaison ligne à ligne avec la commande précédente montre **100% de concordance** sur les tissus, doublures, zips, thermocollants et fils.
* **Risque métier :** Nul (modèle déjà éprouvé sur les lignes de confection).
* **Action automatisée :**
  1. Bypass total de la création de nomenclature (gain de temps maximal).
  2. Injection directe du nouveau **Bon de Commande** pointant sur l'article historique existant.
  3. Réservation immédiate des stocks au magasin central.
* **Validation HITL :** 🟢 Auto-approuvé (validation en 1 clic sans saisie).

---

### Cas 3 : Variante Modifiée (`STATUS: VARIANTE_MODIFIEE`)
* **Déclencheur (Le cas le plus critique en confection) :** Le modèle de base existe (ex: `8457 - BILL`), mais Alberto a modifié des spécifications techniques pour la nouvelle saison (ex: passage d'un zip 12 cm à un zip 14 cm, ou changement de référence de fil).
* **Risque métier :** Critique. Si l'opératrice associe aveuglément la commande à l'ancien article, l'atelier monte les mauvais accessoires, entraînant un rejet douanier ou client de la marchandise exportée.
* **Action automatisée :**
  1. Comparaison différentielle (Diff) entre la fiche Alberto et la BOM historique.
  2. Mise en évidence immédiate des écarts dans l'interface HITL.
  3. Proposition automatique d'une **nouvelle version d'article** (ex: `8457-BILL-REV02`) afin de conserver l'historique de l'ancienne saison sans l'écraser.
  4. Association du nouveau PO à cette révision actualisée.
* **Validation HITL :** 🟡 Arbitrage obligatoire par l'opératrice avant toute validation.

---

## 3. Ce qui a été Réalisé à ce Jour

| Composant | Technologie | Statut | Fonctionnalité Opérationnelle |
| :--- | :--- | :--- | :--- |
| **Vision Multimodale** | Gemini 3.8 Flash | ✅ Opérationnel | Extraction directe du tableau 7 colonnes Alberto en **4,5 secondes** sans aucun OCR tiers. |
| **Moteur SCM & Arbitrage** | Python / SQLite | ✅ Opérationnel | Application de la règle `DEMCO Contribution` (Client Shipped vs Stock DEMCO vs Achat). |
| **Base Locale Référentiel** | SQLite (`demco_inventory.db`) | ✅ Opérationnel | Simulation du magasin central (30 000 SKUs) avec contrôle de stock et calcul de consommation pour 3 000 pcs. |
| **Interface HITL 3 Niveaux** | Streamlit Dual-Pane | ✅ Opérationnel | Classification 🟢 Auto (8), 🟡 Choix 1-clic Zip 14cm (1), 🔴 Blocage rupture SCM (2). |
| **Traçabilité Documentaire** | PyMuPDF / Bounding Boxes | ✅ Opérationnel | Surlignage visuel interactif en doré des éléments sélectionnés sur le PDF original. |
| **Passerelle Win DEMCO** | Format CSV Délimité `;` | ✅ Opérationnel | Fichier calibré pour les boutons natifs `[Importer]` et `[Importer Commande]`. |
| **Rapport Exécutif Excel** | OpenPyXL (`.xlsx`) | ✅ Opérationnel | Classeur 3 onglets (Synthèse, Nomenclature, Audit Achats) généré et synchronisé en direct. |
| **Module Notifications** | Texte Conforme / Sans Emoji | ✅ Opérationnel | Tiroir modifiable et copie 1-clic pour le Service Approvisionnements & Achats Fournitures. |

---

## 4. Résolution d'Entités & Rapprochement des Synonymes (Pipeline 3 Étages)

Pour faire le pont entre les désignations techniques multilingues d'Alberto SAP (allemand/anglais) et les 30 000 articles de l'ERP Win DEMCO (français technique atelier), le système déploie un pipeline hiérarchique à 3 étages étanches :

```mermaid
flowchart TD
    SAP["Ligne SAP Alberto<br>(Material, Description, Dim, KL)"] --> CheckClient{"Fourniture Client ?<br>(Contrib = 0)"}
    CheckClient -- Oui --> E0["Flux Dédié : Fourniture Client<br>(Transit Allemagne, Exempt Stock DEMCO)"]
    CheckClient -- Non --> E1{"Étage 1 :<br>Match Référence Directe ?"}
    E1 -- Oui (Code Matériau dans SKU) --> R1["Code SKU DEMCO Exact<br>(Confiance 99%)"]
    E1 -- Non --> E2{"Étage 2 :<br>Dictionnaire Synonymes Multilingues ?"}
    E2 -- Oui (Taschenfutter, Bundvlies, etc.) --> R2["Traduction Lexicale Vers SKU DEMCO<br>(Confiance 96%)"]
    E2 -- Non --> E3{"Étage 3 :<br>Similarité Sémantique IA & Tokens ?"}
    E3 -- Score >= Seuil (Chino twill, Nylon coil, etc.) --> R3["Proposition Équivalence Magasin<br>(Confiance 88-92%)"]
    E3 -- Aucun Match --> R4["Alerte Bureau des Méthodes<br>Création Nouveau SKU Requis"]
```

### 4.1 Détail des 3 Étages Opérationnels :
1. **Étage 1 : Match Référence Directe (Code Matériau Alberto $\leftrightarrow$ Code SKU DEMCO)** :
   * Détecte si le numéro de matière Alberto (ex: `1281`, `1528`, `4004`, `4151`, `2101`, `7002`, `7001`) figure explicitement dans la référence interne DEMCO (`TIS-DEN-ORG-1281`, `DOUB-ALOE-1528`, `THERM-50MM-400`, `FIL-CORD-7002`).
   * Niveau de confiance : **99%**.
2. **Étage 2 : Dictionnaire Métier & Synonymes Multilingues (DE / EN / FR)** :
   * Assure la traduction automatique des termes récurrents de la confection textile :
     - DE: *Taschenfutter* / EN: *pocket lining ALOE* $\leftrightarrow$ FR: *Toile de pochette ALOE* (`DOUB-ALOE-1528`).
     - DE: *Fischgrat Futter* / EN: *Herringbone Pocketing White* $\leftrightarrow$ FR: *Doublure Chevron Herringbone* (`DOUB-HERR-58-WHT`).
     - DE: *Bundvlies* / EN: *interlining 50mm Art. 400* $\leftrightarrow$ FR: *Thermocollant Ceinture 50mm* (`THERM-50MM-400`).
     - DE: *Knopflochverstärkung* / EN: *waistband interlining 104 mm* $\leftrightarrow$ FR: *Renfort Bouton 104mm* (`THERM-104MM-4151`).
     - DE: *Schrägband* / EN: *bias binding Aloe 27 mm* $\leftrightarrow$ FR: *Biais Bordage ALOE 27mm* (`BIAIS-ALOE-27MM`).
     - DE: *Reißverschluss* / EN: *metallic zipper 14 cm* $\leftrightarrow$ FR: *Fermeture Métal YKK 14cm* (`FERM-MET-14-0247`).
   * Niveau de confiance : **96%**.
3. **Étage 3 : Rapprochement Sémantique IA & Similarité Floue (Fuzzy / Token Matching)** :
   * Mobilisé pour les formulations inédites, les modifications de libellé ou les nouveaux styles (ex: tissu gabardine Chino, fermeture spirale nylon, boutons corozo).
   * Calcule le recouvrement lexical sur tokens signifiants, intègre la contrainte dimensionnelle (`dim`), et propose le SKU le plus proche avec notification de contrôle.
   * Niveau de confiance : **85% - 92%**.

---

## 5. Feuille de Route & Prochaines Étapes

```mermaid
flowchart LR
    A["Phase 1 (Actuelle) :<br>POC Local & HITL Alberto"] --> B["Phase 2 :<br>Connexion Base Win DEMCO (ODBC/SQL)"]
    B --> C["Phase 3 :<br>Grille des Tailles & Ordonnancement"]
    C --> D["Phase 4 :<br>Généralisation Multi-Clients (Levi's, Zara)"]
```

### Étape 2.1 : Connexion Directe à la Base Win DEMCO (J+2)
* Remplacer la base SQLite de simulation par une connexion directe en lecture seule (ODBC / SQL Server / Oracle) sur le serveur de staging Win DEMCO.
* Vérification en temps réel des stocks réels de l'entrepôt central de Sousse / Moknine.

### Étape 2.2 : Ingestion de la Grille des Tailles & Délais (J+4)
* Extraire la matrice des tailles (ex: Alberto W30/L32, W32/L34...) depuis les pages 2-3 de l'Operating Sheet.
* Remplir automatiquement le fichier de destination pour le bouton `[Importer Commande]`.

### Étape 2.3 : Déploiement sur le PC Entreprise (Demain Soir)
* Migration de l'environnement de développement vers le poste portable officiel DEMCO provisionné par la DSI.
* Présentation formelle au DSI et aux responsables du Pôle Commercial (Nadine et équipe).
