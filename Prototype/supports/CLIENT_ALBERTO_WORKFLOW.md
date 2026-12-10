# DE.M.CO — Client Alberto Technical Workflow & Master Engineering Blueprint

## 1. Executive Summary & Context
* **Client Profile:** **Alberto GmbH & Co. KG** (Mönchengladbach, Germany) — Premium menswear, casual trousers, golf pants, and luxury denim.
* **Operational Reality:** Alberto operates on German SAP enterprise software, which produces rigid, highly structured technical data with German/English terminology and strict CAD geometries.
* **The Business Challenge:** Multiple handoffs between Alberto's cloud portals, the shared network drive, and DEMCO's internal departments (*Commercial*, *Développement / Bureau de Patronage*, *Achats / Approvisionnement*, *Atelier de Coupe & Confection*).
* **The Core Objective:** Replace the 4 to 5 hours of manual, eye-squinting data entry per document with an automated, Human-in-the-Loop (HITL) ingestion pipeline targeting **Win DEMCO**.

---

## 2. Trilingual Textile & ERP Glossary (FR ⟷ EN ⟷ DE)

### 2.1 Core Documents & Logistics
| French (DEMCO Floor) | English (Code & Architecture) | German (Alberto SAP / Portal) | Operational Definition & Role |
| :--- | :--- | :--- | :--- |
| **Fiche Technique** | Tech Pack / Spec Sheet | *Technisches Datenblatt* | The master blueprint containing design sketches, measurements, and BOM. |
| **Tableau de Mesures / Gradation** | Measurement Spec / POM Table | *Masstabelle / Gradierung* | Matrix of Point of Measures (POM: waist, inseam, rise) across sizes with tolerances. |
| **Patronage / CAO** | CAD Pattern / Geometry | *Schnittmuster / CAD* | The 2D vector geometry of all fabric pieces for Lectra robotic cutting machines. |
| **Nomenclature** | Bill of Materials (BOM) | *Stückliste (BOM)* | Exhaustive inventory of fabrics, pocketings, buttons, zippers, rivets, and labels. |
| **Fournitures & Accessoires** | Trims & Accessories | *Zutaten / Accessoires* | All non-fabric components (shank buttons, snaps, care labels, zip fasteners). |
| **Fil à coudre / Nähgarn** | Sewing Thread | *Nähgarn* | Thread spools specified by ticket numbers (e.g., T60 heavy, T105 top-stitching). |
| **Packliste** | Packing List / Carton Matrix | *Packliste* | Box breakdown, ratio of sizes per carton, barcoding, and shipping stickers. |
| **Ordre de Fabrication (OF)** | Production Order / Work Order | *Produktionsauftrag* | The official factory work ticket that authorizes cutting, sewing, and washing. |
| **Fiche suiveuse (Ticket TK)** | Routing Ticket / Traveler | *Begleitkarte / Laufkarte* | Barcoded paper bundle ticket traveling with cut fabric layers through sewing lines. |
| **Gamme de Montage / Fiche Confection** | Assembly Sequence / Sewing Spec | *Verarbeitungsanweisung* | Step-by-step sewing instructions (seam types, stitch densities, machine folders). |
| **Travail à Façon (CMT)** | Cut, Make & Trim (CMT) | *Lohnkonfektion (CMT)* | Sourcing model: Client provides fabric & trims; DEMCO only provides manufacturing labor. |
| **Achat Complet (FOB)** | Full Package (FOB) | *Vollkauf (FOB)* | Sourcing model: DEMCO purchases all raw materials, threads, and accessories. |
| **Placement de Coupe** | Cutting Marker | *Schnittbild / Lage* | Lectra CAD nest optimizing fabric yield to minimize fabric waste before cutting. |

### 2.2 Éléments de Couture & Anatomie Vêtement (Stitching Elements)
| Terme Français (Atelier DEMCO) | English Technical Term | German Technical Term | Définition & Fonction Usine |
| :--- | :--- | :--- | :--- |
| **Point d'arrêt (ou Bride)** | Bar-tack | *Riegel / Riegelnaht* | Renfort zig-zag serré aux coins des poches et passants de ceinture contre l'arrachement. |
| **Surpiqûre (Simple / Double)** | Topstitching (Single/Double needle) | *Absteppung / Ziernaht* | Ligne de points visible extérieure (braguette, poches, rehausse dos) assurant style et tenue. |
| **Couture rabattue** | Flat-felled seam | *Kappnaht* | Coutures imbriquées et rabattues ultra-résistantes (typique entrejambe et côté jeans). |
| **Surjet (3 fils / 5 fils)** | Overlock / Serging stitch | *Versäuberung / Overlock* | Couture de propreté sur bords de tissu coupés pour empêcher l'effilochage. |
| **Passant de ceinture** | Belt loop | *Gürtelschlaufe* | Pattes de tissu pliées et bridées sur la ceinture pour retenir la ceinture cuir. |
| **Rehausse (ou Empiècement dos)** | Back Yoke | *Hinterhose Sattel* | Pièce trapézoïdale au dos donnant la courbure anatomique et l'ajustement aux fesses. |
| **Sous-pont & Braguette** | Fly shield & J-stitch fly | *Untertritt & Reißverschlussleiste* | Rabat de protection sous le zip et surpiqûre arrondie en 'J' sur l'avant. |
| **Poche gousset (ou Ticket)** | Coin pocket / Watch pocket | *Münztasche / Uhrentasche* | Petite poche incrustée à l'intérieur de la poche cavalière avant droite. |
| **Ourlet bas** | Bottom hem | *Saum / Hosenbeinsaum* | Repli piqué au bas de la jambe (couture chaînette ou point noué). |

### 2.3 Défauts de Confection & Délavage (Quality & Fitting Defects)
| Terme Français (Contrôle Qualité) | English Technical Term | German Technical Term | Description Réelle sur Photos Client |
| :--- | :--- | :--- | :--- |
| **Plissement / Fronce** | Puckering | *Kräuseln / Nahtkräuseln* | Ondulation disgracieuse du tissu le long d'une couture (tension fil trop forte). |
| **Vrillage (Jambe qui vrille)** | Leg twist / Seam torque | *Schrägzug / Verdrehte Hosenbeine* | La couture d'entrejambe pivote vers l'avant après lavage à cause du sens de trame. |
| **Saut de point** | Skipped stitch | *Fehlstich* | Fil n'ayant pas bouclé, laissant un trou dans la ligne de surpiqûre. |
| **Décalage de raccord** | Seam misalignment | *Nahtversatz* | Lignes de couture qui ne se croisent pas parfaitement (ex. croisure ceinture ou fourche). |
| **Éraillure / Brûlure laser** | Laser burn / Fabric cut | *Laserschaden / Stoffbeschädigung* | Tissu fragilisé ou troué par le laser ou le grattage manuel en délavage. |
| **Nuance de délavage** | Shade / Cast variation | *Farbtonabweichung* | Différence de nuance de bleu entre la jambe gauche et droite après délavage. |

---

## 3. The 7 Columns of Alberto's SAP BOM Table

Extracted directly from Alberto's German SAP technical export:

| Column Name | German Origin | French ERP Equivalent | Technical Description & Rules |
| :--- | :--- | :--- | :--- |
| **`KL`** | *Klasse* (Class/Category) | `Famille Composant` | Category code (e.g. `T` = Tissu, `Z` = Zutaten/Accessoires, `N` = Nähgarn/Thread). |
| **`GR`** | *Größe* (Size/Group) | `Grille / Tailles` | Size range or grouping indicating which pant sizes use this specific trim. |
| **`material`** | *Materialnummer* | `Code Article Client` | Alberto's internal raw material SKU (e.g. `MAT-89211`). |
| **`description`** | *Bezeichnung* | `Désignation Fourniture` | Full German/English description (e.g. *"YKK Reißverschluss 4.5 Metall 12cm"*). |
| **`dim`** | *Dimension* | `Dimension / Laize` | Dimensions: zipper length (`12cm`), button line (`30L`), fabric width (`58"`). |
| **`colour`** | *Farbe* | `Couleur / Pantone` | Color code, Pantone ID, or finish (e.g. `Antique Brass`, `Black 6 HC`). |
| **`operation`** | *Arbeitsgang* | `Poste Confection` | Factory assembly routing (e.g. `Confection`, `Coupe`, `Délavage`). |

---

## 4. Organizational Architecture & Commercial Division of Labor

The Commercial Department operates as a multi-stage pipeline:

```
┌─────────────────────────────────┐     ┌─────────────────────────────────┐     ┌──────────────────────────────────┐
│      OPERATOR 1: NADINE         │     │      OPERATOR 2: GESTIONNAIRE   │     │      OPERATOR 3: WIN DEMCO       │
│  (The Secure Client Gateway)    │     │      (Ingestion & Dispatch)     │     │     (The Manual Saisie Lead)     │
├─────────────────────────────────┤     ├─────────────────────────────────┤     ├──────────────────────────────────┤
│ • Authenticates via YubiKey     │     │ • Pulls files from shared drive │     │ • Checks if Style exists / diff  │
│   (Hardware FIDO2 2FA Dongle)   │────>│   (//srv-partage/Alberto/)      │────>│ • Creates ARTICLE record first   │
│ • Downloads Alberto SAP + PDFs  │     │ • Dispatches CAD to Lectra      │     │ • Enters Size Matrix for Coupe   │
│ • Drops raw files on network    │     │ • Coordinates order planning    │     │ • Mental fuzzy-match on 30k SKUs │
│   shared drive (Réseau Partagé) │     │                                 │     │ • Creates COMMANDE record second │
└─────────────────────────────────┘     └─────────────────────────────────┘     └──────────────────────────────────┘
```

### Human Psychology & Change Management Insights
* **The "You want to automate us" Resistance (Operator 3):**
  * Fear of obsolescence: Clerks who have spent 10 years typing manual data fear AI will eliminate their jobs.
  * *Strategy:* Position the system as an **accelerator / Iron Man suit**, not a replacement. The AI handles the 45-minute fuzzy-matching and German translation; the operator remains the pilot who signs off.
* **The Visionary Champion (Nadine):**
  * Nadine explicitly recognized that manually checking whether components exist in Win DEMCO is a massive waste of human intellect. She is your key user and internal sponsor.

---

## 5. Relational ERP Constraint: "Article First, Commande Second"

In Win DEMCO's relational database architecture, there is an absolute **Foreign Key Dependency**:

```
[ Alberto Tech Pack & PO ]
           │
           ▼
┌────────────────────────────────────────────────────────┐
│ STEP 1: CRÉATION ARTICLE / MODÈLE                      │
│ • Garment definition must exist in the database first. │
│ • Defines: Style Code, Model Name, Fabric, Lining,     │
│   Threads, Buttons, Zippers, and Size Matrix.          │
│ • If Reconduction: Clones existing style & edits delta.│
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ STEP 2: SAISIE BON DE COMMANDE CLIENT                  │
│ • Cannot order a phantom product! Must link to Article.│
│ • Inputs: Alberto PO Number, Quantities per Size,      │
│   Delivery Dates, Unit Price.                          │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ STEP 3: GÉNÉRATION DE L'OF (ORDRE DE FABRICATION)      │
│ • Combines Article BOM + PO Quantities.                │
│ • Releases production tickets (Tickets TK) for Coupe.  │
└────────────────────────────────────────────────────────┘
```

---

## 6. The Native Win DEMCO Integration Hook (`[Importer]`)

### The Breakthrough Discovery:
Win DEMCO contains native UI buttons:
* **`[Importer]`** $\rightarrow$ Imports Article definitions and Nomenclature BOM lines.
* **`[Importer Commande]`** $\rightarrow$ Imports Purchase Orders and Size Matrix breakdowns.

### Two-Phase Automation Roadmap:

#### Phase 1: Human-in-the-Loop File Bridge (Current MVP)
1. Ingest Alberto SAP files from `//srv-partage/Alberto/`.
2. AI extracts the 7 BOM columns, matches DEMCO 30k inventory, and runs delta-diff checks.
3. Operator reviews in the Streamlit HITL UI (30-second audit).
4. Streamlit generates the exact Excel/CSV format required by Win DEMCO's native `[Importer]` buttons.
5. Operator clicks `[Importer]` in Win DEMCO.
* **Why Phase 1 keeps the human click:**
  * **Liability Protection:** The operator signs off on the data. If an order error occurs, the AI engineer is not blamed.
  * **Zero Technical Risk:** No need for database credentials or hacking desktop binaries.

#### Phase 2: Direct Headless Injection (Future Scaling)
* Once the AI achieves 99.8% precision over 50 orders, transition from file import to:
  * Direct SQL Staging Table inserts (`INSERT INTO STG_COMMANDE_IMPORT`).
  * Or headless Win DEMCO CLI / RPA auto-trigger.

---

## 7. The Sourcing Logic Engine (The "DEMCO Contribution" Rule)

Alberto’s trims report contains a critical column: **`DEMCO Contribution`**:

```
                            [ Item in Alberto BOM ]
                                       │
            ┌──────────────────────────┴──────────────────────────┐
            ▼                                                     ▼
 [ DEMCO Contribution == 0 ]                           [ DEMCO Contribution > 0 ]
            │                                                     │
            ▼                                                     ▼
    FOURNITURE CLIENT                                     FOURNITURE DEMCO
 (Alberto ships from Germany)                          (DEMCO provides material)
            │                                                     │
            ▼                                         ┌───────────┴───────────┐
     Action for Imen:                                 ▼                       ▼
 Track physical shipment / customs             [ In Stock ]           [ Out of Stock ]
 (Cost to DEMCO = 0 DT)                               │                       │
                                                      ▼                       ▼
                                              Reserve from Stock      Issue Purchase Order (Achat)
```

---

## 8. Complete System Architecture Blueprint

```
[ Alberto German SAP Portal ]
              │ (Nadine authenticates via YubiKey Hardware 2FA & downloads files)
              ▼
[ Réseau Partagé //srv-partage/Alberto/ ]
  ├── Tech_Pack_Style.pdf
  ├── Measurements.pdf
  ├── Alberto_SAP_Export (KL, GR, Material, Description, Dim, Colour, Operation)
  └── CAD_Files/ (.tmp, .dxf) ──> (Auto-routed to Département Développement / Lectra)
              │
              ▼
┌────────────────────────────────────────────────────────┐
│ DE.M.CO AI INGESTION ENGINE (Your System)              │
│ • Reads Alberto SAP 7-column table & Tech Pack         │
│ • Evaluates "DEMCO Contribution" rules (Client vs DEMCO)│
│ • Performs Reconduction Delta check                    │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│ STREAMLIT HITL INTERFACE (Dual-Pane Review)            │
│ • Operator audits extracted values & inventory matches │
│ • 1-Click: "Générer Fichiers d'Import Win DEMCO"       │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│ WIN DEMCO DESKTOP SOFTWARE                             │
│ • Operator clicks [Importer] ──> Article & BOM created!│
│ • Operator clicks [Importer Commande] ──> PO created!  │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
[ Département Développement / Lectra ]
(Calculates shrinkage, cutting markers, prints factory Fiche Technique)
```
