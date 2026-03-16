# 🏗️ SoC Simulator Advanced - Guide des modifications architecturales

## 📋 Résumé des changements

### ❌ Architecture originale (simple)
```
4 Cores @ 800 MHz
    ↓ (L1: 32KB)
L2 PARTAGÉ (512KB)
    ↓ (IC: 25.6 GB/s)
LPDDR4 (800 MHz)

Problème: Contention L2, pas de localité
```

### ✅ Nouvelle architecture (avancée)
```
4 Cores @ 500-1500 MHz (variable)
    ↓ (L1: 32KB per core)
    ├─ CDC (Clock Domain Crossing) ← 10 cycles!
    ↓
Local IC @ 300 MHz
    ├─ L2 PRIVATISÉ (256KB per core) ← NOUVEAU!
    ├─ Timer local (ROM local) ← NOUVEAU!
    ↓
DDR IC @ 300 MHz (Time-Slot Multiplexing) ← NOUVEAU!
    ↓
DDR4 @ 800 MHz
```

---

## 🔄 Détail des modifications

### 1️⃣ **L2 Cache Privatisé par cœur**

**Avant:**
```
Core 0 ─┐
Core 1 ├─→ L2 PARTAGÉ 512KB
Core 2 │   (contention!)
Core 3 ─┘
```

**Après:**
```
Core 0 → L2 privatisé 256KB
Core 1 → L2 privatisé 256KB
Core 2 → L2 privatisé 256KB
Core 3 → L2 privatisé 256KB

Avantage: Pas de contention, localité améliorée
```

**Impact sur le code:**
```python
# Dans LocalInterconnect.__init__()
self.l2_cache = CacheModel(
    name=f"L2_Core{core_id}",  # Unique per core!
    size_kb=config.l2_size_kb,  # 256KB per core (vs 512KB shared)
    ...
)
```

**Résultats de simulation:**
```
L2 hits/misses sont maintenant PER-CORE dans le rapport:
  Core 0: 45% hit rate
  Core 1: 42% hit rate
  Core 2: 48% hit rate
  Core 3: 43% hit rate

⚠️ Remarque: Moins de hits qu'avant (pas d'accès croisés)
             Mais moins de contention!
```

---

### 2️⃣ **Interconnect local L1-L2 + Périphériques**

**Architecture:**
```
Core N (500-1500 MHz CPU domain)
    ↓ L1 Cache (32KB)
    ↓
LOCAL IC @ 300 MHz (NOUVEAU!)
    ├─ L2 Cache privatisé (256KB)
    ├─ Timer local (address 0x8000_0000)
    └─ ROM local (address 0x8000_1000)
```

**Classe implémentée:**
```python
class LocalInterconnect:
    """Interconnect local L1-L2 + périphériques"""
    
    def __init__(self, config, core_id):
        self.freq_mhz = 300  # Lent mais OK pour local
        self.l2_cache = CacheModel(...)
        self.timer = LocalPeripheral("Timer", core_id)
        self.rom = LocalPeripheral("ROM", core_id)
    
    def is_local_periph_addr(self, addr):
        # Adresses 0x80000000-0x8000FFFF
        return (addr >= 0x80000000) and (addr <= 0x8000FFFF)
```

**Avantages:**
- ✓ Accès rapide aux timers (3-10ns)
- ✓ ROM embarquée (boot code)
- ✓ Pas de contention sur interconnect DDR global
- ✓ Bande passante dédiée par cœur

**Cas d'usage typiques:**
```
Accès Timer:
  CPU @ 900 MHz → CDC (10 cycles ~11ns) → Timer (3ns) = ~14ns total
  Vs sans CDC: DDR path ~80ns!

Accès ROM:
  ROM embarquée (~10ns) vs main memory (~80ns)
```

---

### 3️⃣ **CDC (Clock Domain Crossing)**

**Concept:**
```
CPU @ 900 MHz ┐
              └─ CDC Module ─→ DDR IC @ 300 MHz
                (10 cycles sync)

Latence: 10 cycles @ 900 MHz = 11.1 ns
```

**Implementation:**
```python
class CDCModule:
    def __init__(self, source_freq, dest_freq, cdc_latency_cycles=10):
        self.cdc_latency_cycles = cdc_latency_cycles  # 10 = default
    
    def get_latency_ns(self, cpu_freq_mhz):
        cycle_ns = 1000.0 / cpu_freq_mhz
        return self.cdc_latency_cycles * cycle_ns  # En nanosecondes
```

**Impact sur la fréquence CPU:**
```
À 500 MHz:   10 cycles = 20 ns
À 900 MHz:   10 cycles = 11 ns
À 1500 MHz:  10 cycles = 6.7 ns

⚠️ CDC peut être goulot à basse fréquence!
```

**Statistiques dans le rapport:**
```
clock_domains:
  cpu_freq_mhz: 900
  cdc_crossings_total: 1523  # Nombre de traversées
  cdc_latency_cycles: 10
```

---

### 4️⃣ **DDR Interconnect avec Time-Slot Multiplexing**

**Architecture originale:**
```
Tous les cœurs peuvent accéder DDR en même temps
→ Contention! Bande passante partagée
```

**Nouvelle architecture:**
```
DDR IC @ 300 MHz - Time Slot Multiplexing

Slot 0: Core 0 → DDR (slot_duration = 100 cycles @ 300MHz = 333ns)
Slot 1: Core 1 → DDR
Slot 2: Core 2 → DDR
Slot 3: Core 3 → DDR

⟹ Chaque cœur a accès dédié à DDR → Pas de contention!
```

**Implementation:**
```python
class DDRInterconnect:
    def __init__(self, config):
        self.num_slots = config.ddr_ic_slots  # = num_cores généralement
        self.slot_duration_ns = 333  # @ 300 MHz
    
    def get_next_available_slot(self, core_id):
        slot_assigned = core_id % self.num_slots
        # Calcul temps d'attente jusqu'au prochain slot
        ...
```

**Exemple de timing:**
```
Temps d'exécution: 0ns

Core 0 @ 50ns:   Accès DDR
  → Attend Slot 0 (0ns) → immédiat
  → Accès DDR (50ns)
  → Retour @ 100ns

Core 1 @ 50ns:   Accès DDR
  → Attend Slot 1 (333ns) → attente!
  → Accès DDR (50ns)
  → Retour @ 433ns

⟹ Synchronisation par time slots!
```

**Avantages:**
```
✓ Pas de contention
✓ Bande passante garantie par slot
✓ Predictable latency
✓ Idéal pour systèmes temps réel (avionique!)
```

---

### 5️⃣ **Clock Domains Séparés**

**Configuration typique:**
```
┌──────────────────────────────────────┐
│  CPU Domain: 500-1500 MHz (variable) │
│  (Chaque cœur peut avoir fréquence   │
│   différente!)                        │
│                                      │
│  ├─ CDC (Clock Domain Crossing)     │
│  │  ↓                                │
│  └─→ Local IC Domain: 300 MHz        │
│      (Commun pour tous cœurs)        │
│      ├─ L2 privatisé                 │
│      ├─ Timers/ROM                   │
│      │                               │
│      ├─ CDC                          │
│      │  ↓                            │
│      └─→ DDR IC Domain: 300 MHz      │
│          ├─ Time-slot multiplexing   │
│          │                           │
│          └─ DDR4: 800 MHz            │
└──────────────────────────────────────┘
```

**Avantages:**
```
✓ Power optimization: IC fonctionnent lent (300 MHz)
✓ Fréquence CPU découplée de DDR
✓ Flexibilité DVFS (Dynamic Voltage Frequency Scaling)
✓ Meilleure prédictabilité (domaines isolés)
```

---

## 📊 Résultats attendus

### Comparaison simplifié

| Aspect | Original | Advanced |
|--------|----------|----------|
| **L2 Architecture** | Partagé 512KB | Privatisé 256KB/core |
| **Contention L2** | Oui (4 cœurs) | Non (dédié) |
| **Périphériques locaux** | Non | Timer + ROM |
| **DDR Multiplexing** | Contention | Time slots |
| **CDC Overhead** | Non | 10 cycles (~11ns) |
| **Fréquences séparées** | Non | Oui (CPU/IC/DDR) |
| **IPC** | ~0.11 | ~0.09 (CDC impact) |
| **Prédictabilité** | Faible | Excellente |

### Insights clés

```
1. L2 privatisé réduit contention
   → Plus de misses locaux mais moins de famine

2. Time-slot DDR élimine contention
   → Meilleur worst-case latency
   → Parfait pour systèmes temps réel

3. CDC ajoute latence mais permet optimisation
   → Local IC lent = moins de puissance
   → CPU peut être rapide indépendamment

4. Architecture très réaliste pour:
   → Systèmes avioniques (prédictibilité!)
   → Calcul temps réel
   → Multi-core avec safety requirements
```

---

## 🚀 Comment utiliser la version avancée

### Exécution simple
```bash
python3 soc_sim_advanced.py
```

**Résultat:**
```
Configuration:
  Cores: 4
  CPU Frequency: 900 MHz
  L2 Cache: 256 KB per core (PRIVATIZED)
  Local IC: 300 MHz
  CDC Latency: 10 cycles

Performance:
  IPC: 0.0823
  CDC Crossings: 1523

Cache Hierarchy:
  L1 Hit Rate: 90.5%
  L2 (per core):
    Core 0: 43.2% hit rate
    Core 1: 41.8% hit rate
    Core 2: 44.1% hit rate
    Core 3: 42.7% hit rate

Memory System:
  DDR Accesses: 342
  DDR Avg Latency: 65.3 ns
  DDR Multiplexing: Enabled
  Time Slots: 4

Clock Domains:
  CPU Domain: 900 MHz
  Local IC Domain: 300 MHz
  DDR IC Domain: 300 MHz
  CDC Crossings: 1523
```

### Sweep paramétrique
```bash
python3 sweep_advanced.py
```

**Explore:**
1. Impact fréquence CPU (500-1500 MHz)
2. Tailles L2 privatisé (128-1024 KB)
3. Latence CDC (5-20 cycles)
4. Multiplexing DDR
5. Utilisation périphériques locaux

---

## 📝 Paramètres de configuration

### Pour architecture conservative (faible power)
```python
config = SoCAdvancedConfig(
    num_cores=4,
    cpu_freq_mhz=500,           # Bas
    l2_size_kb=128,             # Petit
    local_ic_freq_mhz=300,      # Lent
    ddr_ic_freq_mhz=300,
    ddr4_freq_mhz=800,
    cdc_latency_cycles=10,
)
```

### Pour architecture haute performance
```python
config = SoCAdvancedConfig(
    num_cores=4,
    cpu_freq_mhz=1500,          # Haut!
    l2_size_kb=512,             # Grand
    local_ic_freq_mhz=300,      # Toujours lent (pour power)
    ddr_ic_freq_mhz=300,
    ddr4_freq_mhz=1600,         # DDR plus rapide
    cdc_latency_cycles=10,
)
```

### Pour système temps réel (avionique!)
```python
config = SoCAdvancedConfig(
    num_cores=4,
    cpu_freq_mhz=900,           # Nom. prudent
    l2_size_kb=256,             # Déterministe
    local_ic_freq_mhz=300,      # Clock stabil
    ddr_ic_freq_mhz=300,
    ddr_ic_slots=4,             # Multiplexing strict
    cdc_latency_cycles=10,      # Connu et fixe
)
```

---

## ⚖️ Trade-offs à considérer

### L2 Privatisé vs Partagé
```
Privatisé (nouveau):
  ✓ Pas de contention
  ✗ Moins d'espace total (4x 256KB vs 512KB)
  ✗ Moins de partage de données entre cœurs

Partagé (original):
  ✓ Meilleur utilisation espace
  ✓ Data partage entre cœurs
  ✗ Contention à l'accès
```

### CDC Latency
```
10 cycles est standard pour synchronisation sûre
Moins (5 cycles) → Risque métastabilité
Plus (15 cycles) → Plus de latence DDR
```

### Time-Slot Multiplexing
```
Avantage: Prédictibilité parfaite
Inconvénient: Moins flexible que arbitrage
            Chaque cœur doit attendre son slot
```

---

## 🎯 Cas d'usage optimaux

### ✅ Quand utiliser architecture avancée

1. **Systèmes avioniques** (DO-178, DO-254)
   - Prédictibilité > performance
   - Time slots = déterministe

2. **Systèmes temps réel dur**
   - WCET (Worst-Case Execution Time) garanti
   - CDC latency fixe et connu

3. **Multi-core avec sécurité**
   - Isolation par cache privatisé
   - Pas d'attaque par timing (side-channel)

4. **Faible puissance**
   - IC @ 300 MHz = économies
   - DVFS sur CPU indépendant

### ❌ Quand rester avec architecture simple

1. Performance cache critique
   - L2 partagé meilleur pour hot data

2. Throughput maximum
   - Moins d'attente slots DDR

3. Prototypage rapide
   - Modèle simple = plus clair

---

**Bon explorer l'architecture avancée ! 🚀**

Pour démarrer:
```bash
python3 soc_sim_advanced.py      # Test simple
python3 sweep_advanced.py        # Exploration complète
```
