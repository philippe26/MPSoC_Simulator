# 🚀 SoC Simulator Toolkit - À lire en premier

## ✅ Ce que vous avez reçu

Un **modèle de simulation SoC complet en Python pur** pour explorer rapidement l'espace paramétrique de votre architecture RISC-V multi-cœurs (CVA6) en phase exploratoire.

**Aucune dépendance externe requise** – fonctionne en 30 secondes sur n'importe quel Python 3.7+.

---

## 📦 Fichiers essentiels

### 🟢 **Démarrage rapide**
```bash
# 1. Teste la simulation (30 secondes)
python3 soc_sim_standalone.py

# 2. Lance sweep exploratoire (5 minutes)
python3 sweep_params_standalone.py

# 3. Analyse résultats (lire les JSON)
```

### 📄 **Documentation**
- **QUICKSTART.md** ⭐ (7 KB) – Lisez ça en 5 min
- **INDEX.md** – Index complet de tout
- **README.md** – Documentation complète + API

### 🐍 **Code**
- **soc_sim_standalone.py** – Modèle simulation (12 KB)
- **sweep_params_standalone.py** – Sweep paramétrique (11 KB)
- **examples.py** – 6 exemples d'analyse personnalisée

---

## ⚡ En 60 secondes

```bash
# Copier les fichiers
# ...

# Exécuter
python3 soc_sim_standalone.py
```

Vous verrez:
```
SoC PERFORMANCE REPORT
======================================================================
  Cores: 4, CPU: 800 MHz, L1: 32KB, L2: 512KB
  IPC: 0.1131
  L1 Hit: 90.7%, L2 Hit: 80.2%
  Congestion: 98.7%
```

Interprétation: Votre interconnect est saturé à cette fréquence/bande passante. C'est une observation clé pour votre SoC!

---

## 🎯 Architecture du modèle

Le modèle simule:

```
┌─────────────────────────────────────────┐
│  4 cœurs RISC-V (CVA6) @ 800 MHz       │
│  ├─ L1 I-cache: 32 KB, 2ns latence    │
│  ├─ L1 D-cache: 32 KB, 3ns latence    │
│  └─ L2 partagé: 512 KB, 15ns latence  │
│                                         │
│  Interconnect (AXI-like)                │
│  ├─ Latence base: 2.0 ns               │
│  ├─ Bande passante: 25.6 GB/s          │
│  └─ Modèle congestion (contention)     │
│                                         │
│  LPDDR4 Controller                      │
│  ├─ Fréquence: 800 MHz                 │
│  ├─ tRCD: 12.5 ns, tRP: 12.5 ns       │
│  └─ Row buffer hit: ~60%               │
└─────────────────────────────────────────┘
```

**Tous les paramètres sont ajustables** pour CVA6 réel ou autre IP.

---

## 🔧 Cas d'usage

### 1️⃣ Évaluer votre CPU cible

```python
from soc_sim_standalone import SoCSimulator, SoCConfig

config = SoCConfig(
    num_cores=4,
    cpu_freq_mhz=1000,        # Votre fréquence
    l1_size_kb=32,
    l2_size_kb=512,
    lpddr4_freq_mhz=1600,    # Votre DDR
    ic_max_bandwidth_gbs=25.6
)

soc = SoCSimulator(config)
soc.simulate()
soc.print_report()
```

### 2️⃣ Trouver fréquence optimale

```bash
python3 examples.py
# Lance 6 analyses préconfigurées
```

### 3️⃣ Comparer architectures

```python
# Low-power vs High-perf
# See examples.py pour comparaison complète
```

---

## 📊 Résultats du sweep de démonstration

**CPU Frequency impact:**
```
 Freq (MHz) |    IPC | Trend
    400     |  0.209 |
    600     |  0.150 | ↓ 28%
    800     |  0.113 | ↓ 24%
   1000     |  0.091 | ↓ 19%
   1200     |  0.078 | ↓ 14%
```

→ **Insight**: IPC décroît avec fréquence → Interconnect saturé!

**Solution**: Augmenter `ic_max_bandwidth_gbs` de 25.6 → 51.2 GB/s

---

## 🎓 Modèle pédagogique

Le modèle est **intentionnellement simplifié** pour rester exploratoire:

✅ **Bon pour:**
- Exploration paramétrique rapide
- Identification goulots d'étranglement
- Trade-off analysis fréquence/cache/bande passante
- Planning pré-concept

❌ **Limites:**
- Cache hits statistique (pas vrai LRU)
- Workload aléatoire (pas traces réelles)
- Pas de cache coherency
- Pas de power modeling

→ **Next step**: Si vous avez besoin précision post-RTL, utiliser Verilator + SystemC (voir section Verilator du README).

---

## 🔍 Questions fréquentes

**Q: Pourquoi mon IPC est si bas (0.1)?**
→ C'est normal. DDR est loin des cœurs. Utilisez ce model pour explorer solutions (L2 plus gros, BW plus haute).

**Q: Comment valider contre hardware réel?**
→ Phase 2 du plan:
1. Exécuter workload réel sur CVA6
2. Mesurer IPC/cache-hits réels
3. Comparer avec simulation
4. Calibrer paramètres DDR/IC

**Q: Où mettre mon workload réel?**
→ Remplacer `ProcessorCore.run()` pour injecter traces mémoire réelles.

**Q: Puis-je ajouter mon propre cache model?**
→ Oui! Remplacer `CacheModel` par votre classe. API simple.

---

## 📈 Roadmap recommandée

### Semaine 1: Exploration
- [ ] Exécuter tous les sweeps (30 min)
- [ ] Analyser résultats (1h)
- [ ] Identifier goulots (30 min)
- [ ] Proposer architecture cible (1h)

### Semaine 2-3: Validation
- [ ] Comparer contre données publiques CVA6
- [ ] Mesurer sur hardware réel (si disponible)
- [ ] Calibrer modèle
- [ ] Raffiner paramètres

### Semaine 4+: Certification
- [ ] Intégrer traces réelles applicatif
- [ ] Valider pour EASA (si requis)
- [ ] Co-sim avec RTL (Verilator)

---

## 🛠️ Customisation courante

### Ajouter périphérique réaliste
```python
# Dans soc_sim_standalone.py

class NVMeController:
    def __init__(self):
        self.read_latency_ns = 100  # 100 µs
    
    def access(self, addr):
        return self.read_latency_ns
```

### Injecter traces réelles
```python
# Parser votre fichier trace (Verilog/gem5)
transactions = load_trace('my_workload.trace')

# Rejouer dans ProcessorCore.run()
for trans in transactions:
    # Simuler transaction
```

### Ajouter power model
```python
power_dyn = 0.001 * config.cpu_freq_mhz**2  # Watts
power_leak = 0.1  # Watts
total_power = power_dyn + power_leak
```

---

## 📞 Support technique

Pour chaque question, commencez par:
1. **Lire QUICKSTART.md** (5 min) – 90% des cas couverts
2. **Consulter examples.py** – Code d'exemple exécutable
3. **Examiner source code** – Bien commenté, Python simple

Aucun support formel, mais toolkit est **entièrement modifiable** par vous.

---

## 🎁 Bonus: Test en ligne de commande

```bash
# Lancer tous les sweeps
time python3 sweep_params_standalone.py

# Examiner résultats JSON
cat soc_results/cpu_frequency_results.json | python3 -m json.tool

# Comparer fréquences
python3 -c "
import json
with open('soc_results/cpu_frequency_results.json') as f:
    data = json.load(f)
for r in data:
    print(f\"{r['config']['cpu_freq_mhz']:5d} MHz: IPC={r['performance']['ipc']:.4f}\")
"
```

---

## ✨ Summary

**Vous avez un toolkit complet de simulation SoC en Python pur.**

- ✅ Aucune dépendance externe
- ✅ Prêt à l'emploi en 30 sec
- ✅ Modèle paramétrique complètement
- ✅ Sweep automatique 5 dimensions
- ✅ Code lisible et extensible
- ✅ Documentation complète

**Prochaine étape**: `python3 soc_sim_standalone.py`

Bon explorer! 🚀

---

**P.S.** Si vous avez questions spécifiques sur votre CVA6 ou avionique:
- Paramètres LPDDR4 → Consulter datasheet SoC
- Timing interconnect → Demander à team architecture
- Validation EASA → Voir section certification README

**Last updated**: March 2026
