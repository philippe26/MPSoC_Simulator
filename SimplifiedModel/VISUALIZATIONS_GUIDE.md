# 🎨 Visualisations du modèle SoC Simulator

## 📊 Ressources graphiques livrées

Vous avez maintenant **3 types de visualisations** pour comprendre l'architecture :

### 1️⃣ **ARCHITECTURE_ASCII.md** (Diagrammes textuels)
**Format:** Fichier Markdown avec diagrammes ASCII art  
**Accès:** Ouvrir dans VS Code ou navigateur  
**Contenu:**

```
✓ Vue générale complète du SoC
✓ Hiérarchie de cache détaillée
✓ Flux de données (timeline d'exécution)
✓ Modèle de contention interconnect
✓ Scalabilité multi-cœurs
✓ Statistiques résultats
✓ Impact fréquence CPU
✓ Comparaison architectures
✓ State machine simulation
✓ Graphiques de résultats (barres, courbes)
```

**Exemple de contenu:**
```
                    L1 Cache Hierarchy
             ┌──────────────────────────┐
             │   Hit Rate: 90.7%        │
             │   Latency: 2-3ns         │
             │   32KB per core          │
             └────────┬─────────────────┘
                      │
                      ▼
             ┌──────────────────────────┐
             │   L2 Cache - Shared      │
             │   Hit Rate: 80.2%        │
             │   Latency: 15ns          │
             │   512KB                  │
             └────────┬─────────────────┘
```

**Comment l'utiliser:**
```bash
# Dans VS Code:
1. Ouvrir ARCHITECTURE_ASCII.md
2. Voir les 10 diagrammes différents
3. Lire les explications détaillées

# Ou dans navigateur:
1. Fichier → Ouvrir ARCHITECTURE_ASCII.md
2. Navigateur affiche les diagrammes
```

---

### 2️⃣ **ARCHITECTURE_VIEWER.html** (Interface web interactive)
**Format:** Page HTML complète avec navigation par onglets  
**Accès:** Double-cliquer le fichier ou ouvrir dans navigateur  
**Contenu interactive:**

```
📑 5 onglets:

TAB 1: Architecture
  ├─ Diagramme SVG complet du SoC
  ├─ Visualisation cœurs, caches, interconnect, DDR
  └─ Spécifications techniques en cartes (cards)

TAB 2: Cache Hierarchy
  ├─ Hiérarchie L1 → L2 → DDR
  ├─ Timeline d'une transaction complète
  ├─ Graphique latences
  └─ Légende couleurs

TAB 3: Timeline Exemple
  ├─ Tableau détaillé d'exécution
  ├─ Temps précis pour chaque étape
  ├─ Scénarios L1 hit, L2 hit, DDR miss
  └─ Accumulation des latences

TAB 4: Résultats
  ├─ Cartes statistiques (IPC, hit rates)
  ├─ Graphique impact fréquence
  ├─ Identification goulots
  └─ Recommandations

TAB 5: Comparaison
  ├─ Tableau 4 architectures (IoT, Embedded, Mid-Range, High-Perf)
  ├─ Performance vs Power
  └─ Recommandations pour votre cas
```

**Comment l'utiliser:**
```bash
# Méthode 1: Double-cliquer
ARCHITECTURE_VIEWER.html → Ouvre dans navigateur par défaut

# Méthode 2: Navigateur manuel
1. File → Open
2. Sélectionner ARCHITECTURE_VIEWER.html
3. Voir interface interactive

# Méthode 3: Terminal
python3 -m http.server 8000
# Puis: http://localhost:8000/ARCHITECTURE_VIEWER.html
```

**Avantages:**
- ✓ Interface moderne et colorée
- ✓ Graphiques SVG vectoriels (scalables)
- ✓ Onglets pour navigation simple
- ✓ Cartes statistiques élégantes
- ✓ Fonctionne offline (pas de dépendances externes)
- ✓ Responsive design (fonctionne sur mobile/tablette)

---

### 3️⃣ **analyze_results.py** (Générateur de graphiques textuels)
**Format:** Script Python autonome  
**Accès:** `python3 analyze_results.py`  
**Contenu généré:**

```
Après sweep paramétrique, générer automatiquement:

📊 Graphiques ASCII:
  • Graphiques en barres (hit rates, congestion)
  • Graphiques en courbes (IPC vs fréquence)
  • Tableaux formatés

📋 Analyses:
  • CPU Frequency Impact (IPC décroît ⟹ IC saturé)
  • Cache Sizes Optimization (L1/L2 impact)
  • Memory Latency Sensitivity (DDR + IC)
  • Bandwidth Analysis (BW critical!)
  • Core Scalability (speedup, efficiency)
```

**Comment l'utiliser:**

```bash
# Étape 1: Générer les résultats
python3 sweep_params_standalone.py
# Crée soc_results/*.json

# Étape 2: Analyser
python3 analyze_results.py
# Affiche tous les graphiques ASCII dans terminal

# Exemple output:
  Fréquence │ IPC    │ L1_HR │ Congestion
  ───────────┼────────┼───────┼─────────────
    400     │ 0.2089 │ 90.4% │ 5.2%
    600     │ 0.1497 │ 90.9% │ 18.5%
    800     │ 0.1131 │ 90.7% │ 98.7%  ⚠️
   1000     │ 0.0912 │ 90.6% │ 99.1%  ⚠️
   1200     │ 0.0784 │ 90.9% │ 99.3%  ⚠️
```

---

## 🎯 Comparaison des 3 visualisations

| Aspect | ASCII Diagrams | HTML Viewer | Python Analyzer |
|--------|---|---|---|
| **Format** | Markdown texte | Page web | Terminale |
| **Interactivité** | Statique (lecture) | Dynamique (onglets) | Semi (CLI) |
| **Graphiques** | ASCII art | SVG vectoriels | ASCII texte |
| **Dépendances** | Aucune | Aucune | Python built-in |
| **Responsive** | N/A | Oui (mobile/desktop) | Console |
| **Détail** | Très détaillé | Bon équilibre | Focalisé résultats |
| **Meilleur pour** | Étude approfondie | Vue d'ensemble | Analyse rapide |

---

## 📖 Guide d'utilisation pratique

### Scénario 1: "Je veux comprendre l'architecture"
```
1. Ouvrir ARCHITECTURE_ASCII.md
2. Lire section 1 (Vue générale)
3. Lire section 2 (Hiérarchie cache)
4. Lire section 3 (Flux données)
⏱️ Temps: ~15 minutes
✓ Compréhension: Complète
```

### Scénario 2: "Je veux explorer visuellement"
```
1. Double-cliquer ARCHITECTURE_VIEWER.html
2. Voir Tab 1 (Architecture overview)
3. Explorer Tab 2 (Cache details)
4. Voir Tab 3 (Timeline)
5. Tab 4 (Results comparaison)
⏱️ Temps: ~10 minutes
✓ Compréhension: Visuelle et interactive
```

### Scénario 3: "Je viens de lancer un sweep"
```
1. python3 sweep_params_standalone.py
   (génère soc_results/*.json)
2. python3 analyze_results.py
   (affiche analyses)
3. Voir tableaux + graphiques ASCII
4. Ouvrir ARCHITECTURE_VIEWER.html Tab 4
   (pour voir recommandations)
⏱️ Temps: ~1 min (script) + 5 min (analyse)
✓ Compréhension: Insight rapide
```

### Scénario 4: "Je dois présenter les résultats"
```
1. python3 analyze_results.py
   → Copier graphiques ASCII
2. Ouvrir ARCHITECTURE_VIEWER.html
   → Screenshoot Tab 1 (architecture)
   → Screenshoot Tab 4 (résultats)
3. ARCHITECTURE_ASCII.md
   → Copier diagrammes pertinents
4. Assembler dans PowerPoint/rapport
⏱️ Temps: ~15 minutes
✓ Résultat: Présentation complète
```

---

## 🔗 Liens entre ressources

```
QUICKSTART.md
    ↓ (lire en 5 min)
    ↓
ARCHITECTURE_ASCII.md (comprendre détail)
    ↓
    ├─→ ARCHITECTURE_VIEWER.html (vision interactive)
    │
    └─→ sweep_params_standalone.py (générer données)
            ↓
            ↓
        soc_results/*.json
            ↓
            ↓
        analyze_results.py (générer analyses)
```

---

## 📱 Accès sur différents appareils

### Windows
```
1. Double-cliquer ARCHITECTURE_VIEWER.html
   → Ouvre dans Edge/Chrome
2. Ouvrir terminal (cmd)
3. python3 analyze_results.py
```

### macOS
```
1. Double-cliquer ARCHITECTURE_VIEWER.html
   → Ouvre dans Safari
2. Ouvrir Terminal
3. python3 analyze_results.py
```

### Linux
```
1. firefox ARCHITECTURE_VIEWER.html
   ou
   google-chrome ARCHITECTURE_VIEWER.html
2. Terminal: python3 analyze_results.py
```

### iPad (avec VS Code Web)
```
1. Codespaces ou VS Code Web
2. Voir ARCHITECTURE_ASCII.md dans l'éditeur
3. Ouvrir Terminal
4. python3 analyze_results.py
   → Voir résultats dans terminal
```

### Mobile (téléphone)
```
1. ARCHITECTURE_VIEWER.html → responsive design
2. Changer orientation portrait ↔ landscape
3. Onglets s'adaptent automatiquement
⚠️ Pas possible: Exécuter Python (besoin serveur)
```

---

## 🎨 Exemples de ce que vous verrez

### ARCHITECTURE_ASCII.md - Exemple 1
```
              SoC SIMULATOR - ARCHITECTURE
┌────────────────────────────────────────────┐
│  4x CVA6 RISC-V @ 800 MHz                 │
│  ├─ L1 Cache: 32KB (90.7% hit)            │
│  ├─ L2 Cache: 512KB (80.2% hit)           │
│  ├─ Interconnect: 25.6 GB/s (98.7% util) │
│  └─ LPDDR4: 800MHz (60% row hit)          │
│                                            │
│  IPC: 0.113 ⚠️ Limited by IC bandwidth   │
└────────────────────────────────────────────┘
```

### ARCHITECTURE_VIEWER.html - Exemple 2
```
Diagramme SVG coloré avec:
- Boîtes pour chaque composant
- Flèches pour connexions
- Couleurs par type (CPU=bleu, Cache=cyan, IC=rouge)
- Stats en cartes (IPC, hit rates)
- Graphiques avec canvas
```

### analyze_results.py - Exemple 3
```
IPC vs CPU Frequency:

  │
0.2│  ●                    (400 MHz)
  │    ●                  (600 MHz)
0.1│      ●                (800 MHz)
  │         ●              (1000 MHz)
  │           ●            (1200 MHz)
  └──────────────────────
    Fréquence croît ⟹ IPC décroît!
    
Conclusion: Goulot = interconnect BW
```

---

## 💡 Tips d'utilisation

### Tip 1: Vue rapide de l'architecture
→ Ouvrir **ARCHITECTURE_VIEWER.html** Tab 1 (1 minute)

### Tip 2: Comprendre comment ça marche
→ Lire **ARCHITECTURE_ASCII.md** sections 3-4 (10 minutes)

### Tip 3: Analyser vos résultats
→ Exécuter **analyze_results.py** après sweep (instant)

### Tip 4: Présenter visuellement
→ Combiner **ARCHITECTURE_VIEWER.html** + **ARCHITECTURE_ASCII.md**

### Tip 5: Déboguer un problème
→ Lire **ARCHITECTURE_ASCII.md** section 10 (state machine)

---

## 🚀 Workflow complet avec visualisations

```
Jour 1 - Découverte:
  ✓ Lire QUICKSTART.md (5 min)
  ✓ Voir ARCHITECTURE_VIEWER.html (10 min)
  ✓ Exécuter soc_sim_standalone.py (30 sec)
  ✓ Voir résultats (instant)

Jour 2 - Exploration:
  ✓ Exécuter sweep_params_standalone.py (30 sec)
  ✓ python3 analyze_results.py (instant)
  ✓ Voir tableaux de résultats

Jour 3 - Rapport:
  ✓ Screenshots ARCHITECTURE_VIEWER.html
  ✓ Copier diagrammes ARCHITECTURE_ASCII.md
  ✓ Intégrer dans PowerPoint
  ✓ Présenter résultats!
```

---

## ✅ Checklist pour utiliser les visualisations

- [ ] Téléchargé ARCHITECTURE_ASCII.md
- [ ] Téléchargé ARCHITECTURE_VIEWER.html
- [ ] Téléchargé analyze_results.py
- [ ] Ouvert ARCHITECTURE_VIEWER.html dans navigateur
- [ ] Cliqué sur les 5 onglets (navigation OK)
- [ ] Exécuté analyze_results.py (syntaxe OK)
- [ ] Compris la différence entre ASCII, HTML, Python
- [ ] Choisi ma ressource préférée pour analyser

---

## 📞 Besoin d'aide?

| Problème | Solution |
|----------|----------|
| ARCHITECTURE_VIEWER.html ne s'ouvre pas | → Double-cliquer dessus ou Ctrl+O navigateur |
| analyze_results.py: "No module named json" | → json est built-in, vérifier Python 3.7+ |
| Les graphiques ASCII sont bizarres | → Terminal doit supporter UTF-8 (VS Code OK) |
| Je ne vois pas les couleurs | → HTML utilise couleurs CSS (ok) |
| ARCHITECTURE_ASCII.md décalé dans VS Code | → Agrandir fenêtre ou changer font |

---

**Bon explorer visuellement! 🎨🚀**

Fichiers clés:
- **ARCHITECTURE_ASCII.md** → Diagrammes détaillés
- **ARCHITECTURE_VIEWER.html** → Interface interactive
- **analyze_results.py** → Analyses automatiques
