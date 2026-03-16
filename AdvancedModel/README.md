python3 sweep_advanced.py
```

### 3️⃣ **ADVANCED_ARCHITECTURE.md** (400 lignes)
**Guide complet des modifications:**
- Détail de chaque modification
- Comparaison avant/après
- Cas d'usage par configuration
- Trade-offs architecturaux
- Recommandations pour avionique

### 4️⃣ **ARCHITECTURE_ADVANCED_ASCII.txt** (350 lignes)
**10 diagrammes ASCII détaillés:**
```
1. Vue globale architecture multi-domaine
2. Comparaison avant/après
3. Clock domains détail
4. Timeline transaction DDR
5. Structure L2 privatisé per-core
6. Time-slot multiplexing visuel
7. CDC latency par fréquence
8. Stats attendues
9. Avantages pour avionique
10. Configuration recommandée
```

---

## 🎯 **Résumé des modifications architecturales**

### **Architecture originale (simple)**
```
4 Cores @ 800 MHz fixed
    ↓
L1 (32KB per core)
    ↓
L2 PARTAGÉ (512KB)  ⚠️ Contention!
    ↓
Interconnect (25.6 GB/s)
    ↓
LPDDR4 @ 800 MHz
```

### **Nouvelle architecture (avancée)** ✅
```
4 Cores @ 500-1500 MHz (variable per core)
    ↓
L1 Cache (32KB per core)
    ↓
CDC Module (10 cycles = ~11ns @ 900MHz)  ← Synchronisation
    ↓
LOCAL IC @ 300 MHz (Domaine lent)
    ├─ L2 PRIVATISÉ (256KB per core)  ✅ Pas de contention!
    ├─ Timer local (3ns)              ✅ Périphériques!
    └─ ROM local (10ns)
    ↓
CDC Module (10 cycles)  ← Retour
    ↓
DDR IC @ 300 MHz (Domaine lent)
    └─ TIME-SLOT MULTIPLEXING        ✅ Déterministe!
        ├─ Slot 0: Core 0 (333ns)
        ├─ Slot 1: Core 1 (333ns)
        ├─ Slot 2: Core 2 (333ns)
        └─ Slot 3: Core 3 (333ns)
    ↓
DDR4 @ 800 MHz
```

---

## ⚡ **Résultats de simulation attendus**

### Configuration: 4 cores @ 900 MHz, L2 256KB/core, CDC 10cy
```
PERFORMANCE:
  IPC: 0.082 (vs 0.113 original)
  → CDC ajoute ~10-15% latence
  → Mais architecture meilleure pour certains cas

CACHE:
  L1 Hit Rate: 90.5%
  L2 Hit Rate per core: 43% (vs 80% shared)
  → Moins de partage, mais ZÉRO contention!

MEMORY:
  DDR Accesses: ~342 (per 100µs)
  DDR Avg Latency: 65.3 ns
  → PRÉDICTIBLE grâce time slots!

CLOCK DOMAINS:
  CPU: 500-1500 MHz (variable)
  Local IC: 300 MHz (fixe)
  DDR IC: 300 MHz (fixe)
  CDC Crossings: 1523
  CDC Impact: ~17µs overhead

PERIPHERALS:
  Timer Accesses: per core
  ROM Accesses: per core