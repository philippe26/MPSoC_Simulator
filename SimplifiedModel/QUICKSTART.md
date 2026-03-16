# SoC Simulator - Démarrage rapide

## Installation (5 minutes)

```bash
# Pas de dépendances externes requises - fonctionne avec Python 3.7+
python3 --version  # Vérifier Python installé

# Cloner ou télécharger les fichiers
# - soc_sim_standalone.py      (modèle de simulation)
# - sweep_params_standalone.py (sweep paramétrique)
```

## Usage basique (2 minutes)

### Simulation simple

```bash
python3 soc_sim_standalone.py
```

Résultat attendu:
```
📊 CONFIGURATION:
  Cores: 4
  CPU Frequency: 800 MHz
  L1 Cache: 32 KB
  L2 Cache: 512 KB

⚡ PERFORMANCE:
  IPC: 0.1131
  L1 Hit Rate: 90.7%
```

### Modifier les paramètres

```python
from soc_sim_standalone import SoCSimulator, SoCConfig

# Votre config custom
config = SoCConfig(
    num_cores=8,           # 8 cœurs au lieu de 4
    cpu_freq_mhz=1000,     # 1000 MHz au lieu de 800
    l1_size_kb=64,         # L1 plus grand
    l2_size_kb=1024,       # L2 plus grand
    ic_max_bandwidth_gbs=51.2  # Double bande passante
)

soc = SoCSimulator(config)
soc.simulate(duration_ns=100000)
soc.print_report()
```

### Sweep paramétrique complet

```bash
python3 sweep_params_standalone.py
```

Cela exécute automatiquement :
1. **CPU Frequency sweep** (400-1200 MHz)
2. **Cache sizes sweep** (L1: 16-64KB, L2: 256-1024KB)
3. **Memory latency sweep** (DDR + Interconnect)
4. **Bandwidth sweep** (12.8-102.4 GB/s)
5. **Core scalability** (1-8 cœurs)

Résultats sauvegardés dans `./soc_results/*.json`

---

## Cas d'usage courants

### 1. Évaluer impact fréquence CPU

```python
from soc_sim_standalone import SoCSimulator, SoCConfig

for freq in [600, 800, 1000, 1200]:
    config = SoCConfig(cpu_freq_mhz=freq)
    soc = SoCSimulator(config)
    soc.simulate()
    report = soc.get_report()
    print(f"CPU {freq} MHz: IPC = {report['performance']['ipc']:.4f}")
```

### 2. Trouver L1/L2 optimal

```python
import json

results = []

for l1 in [32, 64, 128]:
    for l2 in [512, 1024, 2048]:
        config = SoCConfig(
            l1_size_kb=l1,
            l2_size_kb=l2
        )
        soc = SoCSimulator(config)
        soc.simulate()
        report = soc.get_report()
        
        results.append({
            'l1': l1,
            'l2': l2,
            'l1_hr': report['cache']['l1_hit_rate_pct'],
            'l2_hr': report['cache']['l2_hit_rate_pct'],
            'ipc': report['performance']['ipc']
        })

# Sauvegarder
with open('cache_optimization.json', 'w') as f:
    json.dump(results, f, indent=2)

# Afficher
for r in results:
    print(f"L1={r['l1']}KB, L2={r['l2']}KB: IPC={r['ipc']:.4f}")
```

### 3. Comparer architectures

```python
configs = {
    "Low-Power": SoCConfig(
        cpu_freq_mhz=400,
        l1_size_kb=16,
        l2_size_kb=256,
        ic_max_bandwidth_gbs=12.8
    ),
    "Balanced": SoCConfig(
        cpu_freq_mhz=800,
        l1_size_kb=32,
        l2_size_kb=512,
        ic_max_bandwidth_gbs=25.6
    ),
    "High-Perf": SoCConfig(
        cpu_freq_mhz=1200,
        l1_size_kb=64,
        l2_size_kb=1024,
        ic_max_bandwidth_gbs=51.2
    ),
}

for name, config in configs.items():
    soc = SoCSimulator(config)
    soc.simulate()
    report = soc.get_report()
    ipc = report['performance']['ipc']
    cong = report['interconnect']['congestion_pct']
    print(f"{name:15} → IPC={ipc:.4f}, Congestion={cong:.1f}%")
```

---

## Paramètres communs

### Fréquences CPU typiques (MHz)
- Ultra-low-power: 200-400 MHz
- Embedded: 400-800 MHz
- Mainstream: 800-1200 MHz
- High-performance: 1200-2000 MHz

### Tailles cache L1 (KB)
- Petit: 16-32 KB
- Standard: 32-64 KB
- Grand: 64-128 KB

### Tailles cache L2 (KB)
- Petit: 256-512 KB
- Standard: 512-1024 KB
- Grand: 1024-2048 KB

### DDR frequencies et timings
```
LPDDR4-800   → tRCD=12.5ns, tRP=12.5ns
LPDDR4-1600  → tRCD=10ns, tRP=10ns
LPDDR5-6400  → tRCD=5ns, tRP=5ns (plus rapide)
```

### Interconnect bandwidth (GB/s)
- LPDDR4-800: 12.8 GB/s
- LPDDR4-1600: 25.6 GB/s
- LPDDR4-2400: 38.4 GB/s
- LPDDR5-6400: 51.2 GB/s

---

## Interprétation des résultats

| Métrique | Bon | Acceptable | Mauvais |
|----------|-----|-----------|---------|
| **IPC** | > 1.5 | 0.5-1.5 | < 0.5 |
| **L1 Hit Rate** | > 95% | 85-95% | < 85% |
| **L2 Hit Rate** | > 90% | 70-90% | < 70% |
| **Congestion** | < 20% | 20-50% | > 50% |

### Cas 1 : Haute fréquence, IPC faible
→ Goulot d'étranglement mémoire/interconnect
→ Solution: Augmenter bande passante ou réduire fréquence

### Cas 2 : Cache hits bas
→ Workload a mauvaise localité spatiale
→ Solution: Augmenter taille cache L2

### Cas 3 : Forte congestion multi-cœur
→ Interconnect saturé
→ Solution: Ajouter ports, augmenter bande passante

---

## Résultats des sweeps

Les fichiers JSON générés contiennent :

```json
{
  "config": {
    "num_cores": 4,
    "cpu_freq_mhz": 800,
    "l1_size_kb": 32,
    ...
  },
  "performance": {
    "ipc": 0.1131,
    "total_instructions": 9055,
    "total_cycles": 80063
  },
  "cache": {
    "l1_hit_rate_pct": 90.7,
    "l1_misses": 1264,
    "l2_hit_rate_pct": 80.2,
    "l2_misses": 464
  },
  "interconnect": {
    "congestion_pct": 98.7,
    "transactions_congested": 464
  }
}
```

Vous pouvez les analyser avec :

```python
import json

with open('soc_results/cpu_frequency_results.json') as f:
    results = json.load(f)

# Extraire colonne IPC
ipcs = [r['performance']['ipc'] for r in results]

# Trouver max
best = max(results, key=lambda r: r['performance']['ipc'])
print(f"Best: {best['config']['cpu_freq_mhz']} MHz → IPC={best['performance']['ipc']:.4f}")
```

---

## Limitations du modèle (à connaître)

⚠️ **Current model:**
- Modèle de cache statistique (pas vrai LRU)
- Pas de vrais patterns mémoire (aléatoire)
- Pas de cache coherency pour multi-cœur
- Périphériques non modélisés
- Pas de prédiction de branchement

✅ **C'est OK pour :**
- Exploration paramétrique rapide
- Trade-off analysis fréquence/cache/bande passante
- Architecture planning pré-concept

❌ **Non optimal pour :**
- Validation détaillée post-RTL
- Optimisation cache coherency
- Performance multi-appli complexe

---

## Prochaines étapes

1. **Affiner le workload**: Injecter traces réelles de votre appli
2. **Ajouter power model**: Estimer puissance totale
3. **Valider sur hardware**: Comparer contre measurements CVA6 réel
4. **Intégrer full-system**: Faire co-simulation avec Verilator/gem5 si besoin

---

## Support

Si vous avez besoin d'étendre le modèle :

1. **Ajouter latences réalistes?**
   - Modifier `DDRController.get_access_latency()`
   - Ajouter vrai modèle de row buffer

2. **Meilleur workload?**
   - Parser traces RISC-V réelles
   - Rejouer patterns dans `SoCSimulator.simulate()`

3. **Power/thermal?**
   - Ajouter classe `PowerModel`
   - Formule: P_dynamic = C × f × V²

**Questions?** Consulter `README.md` pour détails architecture.
