================================================================================
         SoC SIMULATOR - ARCHITECTURE GRAPHIQUE COMPLÈTE
================================================================================

1️⃣  VUE GÉNÉRALE - SYSTÈME GLOBAL
================================================================================

                          SoC Simulator Environment
    ┌─────────────────────────────────────────────────────────────────────┐
    │                                                                       │
    │  ┌────────────────────────────────────────────────────────────────┐ │
    │  │                      PROCESSOR CLUSTER                         │ │
    │  │                                                                │ │
    │  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │ │
    │  │  │Core 0    │  │Core 1    │  │Core 2    │  │Core 3    │      │ │
    │  │  │RISC-V    │  │RISC-V    │  │RISC-V    │  │RISC-V    │      │ │
    │  │  │CVA6      │  │CVA6      │  │CVA6      │  │CVA6      │      │ │
    │  │  └────▲─────┘  └────▲─────┘  └────▲─────┘  └────▲─────┘      │ │
    │  │       │              │              │              │           │ │
    │  │  ┌────┴──────────────┴──────────────┴──────────────┴────┐      │ │
    │  │  │                                                       │      │ │
    │  │  │         L1 I-Cache / L1 D-Cache per Core            │      │ │
    │  │  │    (32 KB, 4-way, 64B lines, 2-3ns latency)        │      │ │
    │  │  │                                                       │      │ │
    │  │  └────┬──────────────────────────────────────────────┬──┘      │ │
    │  │       │                                              │          │ │
    │  │       └──────────────────┬───────────────────────────┘          │ │
    │  │                          │                                      │ │
    │  └──────────────────────────┼──────────────────────────────────────┘ │
    │                             │                                        │
    │  ┌──────────────────────────▼──────────────────────────────────────┐ │
    │  │                    L2 CACHE (Shared)                             │ │
    │  │                                                                  │ │
    │  │          512 KB, 8-way, 64B lines, 15ns latency                │ │
    │  │                                                                  │ │
    │  └──────────────────────────┬──────────────────────────────────────┘ │
    │                             │                                        │
    │  ┌──────────────────────────▼──────────────────────────────────────┐ │
    │  │                    INTERCONNECT (AXI-like)                       │ │
    │  │                                                                  │ │
    │  │  Latency: 2.0 ns   |   BW: 25.6 GB/s   |   Congestion Model   │ │
    │  │  8 ports           |   Arbitration     |   Transaction queue   │ │
    │  │                                                                  │ │
    │  └──────────────────────────┬──────────────────────────────────────┘ │
    │                             │                                        │
    │  ┌──────────────────────────▼──────────────────────────────────────┐ │
    │  │                  MEMORY SUBSYSTEM                                │ │
    │  │                                                                  │ │
    │  │  ┌──────────────────────────────────────────────────────────┐  │ │
    │  │  │         LPDDR4 Controller                                │  │ │
    │  │  │  ┌─────────────────────────────────────────────────┐    │  │ │
    │  │  │  │ Frequency: 800 MHz                              │    │  │ │
    │  │  │  │ tRCD: 12.5 ns (Row-Column Delay)              │    │  │ │
    │  │  │  │ tRP: 12.5 ns  (Precharge time)                │    │  │ │
    │  │  │  │ tRAS: 40 ns   (Row Active time)               │    │  │ │
    │  │  │  │ Banks: 4      (Bank width)                    │    │  │ │
    │  │  │  │ Burst: 16B    (Burst length)                  │    │  │ │
    │  │  │  │ Row Hit Rate: ~60%                             │    │  │ │
    │  │  │  └─────────────────────────────────────────────────┘    │  │ │
    │  │  │                                                           │  │ │
    │  │  └──────────────────────────────────────────────────────────┘  │ │
    │  │                                                                  │ │
    │  │  ┌──────────────────────────────────────────────────────────┐  │ │
    │  │  │  DRAM (Behavioral Model)                                 │  │ │
    │  │  │  • Row buffer simulation                                 │  │ │
    │  │  │  • Bank management                                       │  │ │
    │  │  │  • Latency injection (DDR-realistic)                    │  │ │
    │  │  └──────────────────────────────────────────────────────────┘  │ │
    │  │                                                                  │ │
    │  └──────────────────────────────────────────────────────────────────┘ │
    │                                                                       │
    └─────────────────────────────────────────────────────────────────────┘

2️⃣  VUE HIÉRARCHIE DE CACHE - DÉTAILLÉE
================================================================================

                    PROCESSOR CORES (4x CVA6)
                            ▲
                            │ 64-bit Bus (per core)
                   ┌────────┴────────┐
                   │                 │
              ┌────▼───┐        ┌────▼───┐
              │L1 I$ 32│        │L1 D$ 32│
              │  KB    │        │  KB    │
              │ 4-way  │        │ 4-way  │
              │64B line│        │64B line│
              │ 2-3 ns │        │ 3 ns   │
              │ Hit %: │        │ Hit %: │
              │ ~92%   │        │ ~90%   │
              └────┬───┘        └────┬───┘
                   │                 │
                   └────────┬────────┘
                            │
                    L1 Miss Rate: ~10%
                            │
                            ▼
                ╔═══════════════════════╗
                ║    L2 CACHE SHARED     ║
                ║   512 KB | 8-way      ║
                ║   64B lines | 15ns    ║
                ║   Hit Rate: ~80%      ║
                ╚═══════════┬═══════════╝
                            │
                    L2 Miss Rate: ~20%
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  INTERCONNECT                     │
        │  (arbitrage, congestion)          │
        │  Latency: 2.0 ns (de base)        │
        │  Congestion delay: + up to 50ns   │
        └────────┬────────────────────────┘
                 │
                 ▼
        ┌──────────────────────────┐
        │  LPDDR4 DRAM             │
        │  Latency:                │
        │  • Row hit:  ~25 ns      │
        │  • Row miss: ~65 ns      │
        │                          │
        │  Total latency ~80-90ns  │
        └──────────────────────────┘


3️⃣  VUE FLUX DE DONNÉES - EXEMPLE DE TRANSACTION
================================================================================

Timeline d'une transaction mémoire COMPLÈTE:

Time(ns)
    0 ┌─ Core 0 lance instruction FETCH
      │
    3 │ ├─ L1 I-cache lookup
      │ └─ HIT (92% cas) ─→ Return data immédiatement, retour au core
      │
    4 │ ├─ Core continue exécution
      │
    6 │ └─ Core 0 lance DATA READ (50% instructions)
      │
    9 │ ├─ L1 D-cache lookup
      │ └─ MISS (8% cas) ─→ Aller L2
      │
   24 │ ├─ L2 cache lookup (latency 15ns)
      │ └─ HIT (80% cas) ─→ Return data
      │
   26 │ └─ Core reçoit data
      │
      │
      │ SCÉNARIO L2 MISS (16% des accès L1 miss):
      │
   24 │ └─ L2 MISS ─→ Aller interconnect
      │
   26 │ ├─ Interconnect arbitrage (2ns)
      │ ├─ Check congestion: utilisation IC = 45%
      │ └─ Congestion delay: + 10ns (petit)
      │
   36 │ ├─ Enter LPDDR4 queue
      │
   50 │ ├─ DDR controller processes:
      │ │  • Row buffer check (déterministe)
      │ │  • 60% row HIT (pas de precharge/activate)
      │ │  • CAS latency: 12.5ns
      │ │  • Burst: ~7.5ns
      │ │  Total DDR latency: 20ns (hit) ou 60ns (miss)
      │
   60 │ │ ├─ Row HIT (60% cas)
      │ │ └─ Data on bus
      │
  120 │ │ └─ Row MISS (40% cas)
      │ │    └─ Data on bus
      │
  110 │ └─ Interconnect retour (+2ns arbitrage)
      │
  130 │ └─ L2 cache update
      │
  145 │ └─ Core reçoit data (final)
      │
      └─────────────────────────────────────────────

   TEMPS TOTAL: 145ns pour L2 miss complet
               26ns pour L1 hit
               35ns pour L2 hit


4️⃣  VUE CONTENTION INTERCONNECT
================================================================================

                      Interconnect Traffic Model

Utilisation BW (%) vs Contention:

100% ┌─────────────────────────────────────────────────────
     │
  80%├─ ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  Saturation
     │ ░░░░░░░░░░░░░░░░░░░░░░░░  (Exp. contention)
  
  60%├─ ░░░░░░░░░░░░░░░░░░░      Critical point
     │ ░░░░░░░░░░░░░░░░           (IPC dégradé)
  
  40%├─ ░░░░░░░░░░░              Green zone
     │ ░░░░░░░░░                  (Perf bon)
  
  20%├─ ░░░░░░░░
     │ ░░░░░
  
   0%└─ ░
     └──────────────────────────────────────────────────────

Delay vs Utilisation:
     
Delay (ns)
  50 ┤                           ╱╱ Exp. growth
     │                        ╱╱╱
  40 ┤                     ╱╱╱
     │                  ╱╱╱
  30 ┤               ╱╱╱
     │            ╱╱╱
  20 ┤         ╱╱
     │      ╱╱
  10 ┤   ╱╱
     │ ╱╱
   0 └──────────────────────────────────────────────────
     0% 10% 20% 30% 40% 50% 60% 70% 80% 90% 100%
        Interconnect Utilisation


5️⃣  VUE MODÈLE MULTI-CŒURS - SCALABILITÉ
================================================================================

Nombre de cœurs vs Throughput vs Congestion:

4 Cores (Baseline):
    Core0 ──┐
    Core1 ──┤  L1 Caches ──┐
    Core2 ──┤               ├─ L2 Shared ──┐
    Core3 ──┘  (per core)  │                 │
              32KB each    │     512KB      │
                           │    8-way       ├─ IC──┐
                           │    15ns        │      ├─ DDR
                           └────────────────┘      │
                                             Util: 20%
                                             Delay: +2ns

8 Cores (Proposed Scaling):
    Core0 ──┐
    Core1 ──┤
    Core2 ──┤  L1 Caches ──┐
    Core3 ──┤               ├─ L2 Shared ──┐
    Core4 ──┤  (per core)  │               │
    Core5 ──┤  32KB each   │    1024KB    │
    Core6 ──┤               │   8-way       ├─ IC──┐
    Core7 ──┘               │   15ns        │      ├─ DDR
                            │               │  Util: 60%
                            └───────────────┘  Delay: +25ns
                                            ⚠️  SATURATION!

Solution: Augmenter IC bandwidth:
    • LPDDR4-1600: 25.6 GB/s ──→ 32 GB/s OK
    • LPDDR4-2400: 38.4 GB/s ──→ Excellent


6️⃣  VUE STATISTIQUES - RÉSULTATS TYPIQUES
================================================================================

Configuration: 4 cores @ 800 MHz, 32KB L1, 512KB L2

                    ┌─────────────────────────────────┐
                    │  PERFORMANCE METRICS            │
                    ├─────────────────────────────────┤
                    │ IPC:        0.1131  [cycles]   │
                    │ Instructions: 9,055 [total]    │
                    │ Duration:    100µs  [simulated]│
                    └─────────────────────────────────┘

        ┌─────────────────────────────────────┐
        │  CACHE STATISTICS                  │
        ├─────────────────────────────────────┤
        │ L1 Hit Rate:     90.7%              │
        │  │                                  │
        │  ├─ 8154 hits                       │
        │  └─ 1264 misses                     │
        │                                     │
        │ L2 Hit Rate:     80.2%              │
        │  │                                  │
        │  ├─ 1013 hits (from L1 misses)     │
        │  └─ 251 misses (go to DDR)         │
        └─────────────────────────────────────┘

        ┌─────────────────────────────────────┐
        │  MEMORY STATISTICS                 │
        ├─────────────────────────────────────┤
        │ DDR Access Attempts: 251            │
        │  │                                  │
        │  ├─ Row Buffer Hits:    ~150 (60%) │
        │  └─ Row Buffer Misses:  ~101 (40%) │
        │                                     │
        │ Average DDR Latency:   25-65 ns    │
        │  ├─ Hit:  ~25 ns                   │
        │  └─ Miss: ~65 ns                   │
        └─────────────────────────────────────┘

        ┌─────────────────────────────────────┐
        │  INTERCONNECT CONGESTION           │
        ├─────────────────────────────────────┤
        │ Utilisation:     ~99% ⚠️ SATURÉ!  │
        │                                     │
        │ Transactions:    251 total          │
        │  └─ Congested:   248 (98.8%)        │
        │                                     │
        │ Max Congestion Delay: +45 ns        │
        │                                     │
        │ ⚠️ RECOMMENDATION:                 │
        │   Augmenter IC BW de 25.6→51.2 GB/s │
        └─────────────────────────────────────┘


7️⃣  VUE IMPACT FRÉQUENCE - SWEEP RÉSULTATS
================================================================================

IPC vs CPU Frequency:

IPC
0.25│  ●                                    (400 MHz)
    │
0.20│   ●                                  (600 MHz)
    │
0.15│     ●                                (800 MHz)
    │
0.10│       ●                              (1000 MHz)
    │
0.05│         ●                            (1200 MHz)
    │
0.00└────────────────────────────────────────────────
     400   600   800  1000  1200
     CPU Frequency (MHz)

     ↓ IPC décroît = IC est goulot!


L1 Hit Rate vs Fréquence:

Hit Rate (%)
100%│ ●●●●●●●●● ~91% constant (indépendant freq)
    │
 80%│
    │
 60%│
    │
 40%│
    │
 20%│
    │
  0%└────────────────────────────────────────────────
     400   600   800  1000  1200
     CPU Frequency (MHz)


Congestion vs Fréquence:

Congestion (%)
100%│ ●●●●●●●●● ~99% (BW saturée!)
    │
 80%│
    │
 60%│
    │
 40%│
    │
 20%│
    │
  0%└────────────────────────────────────────────────
     400   600   800  1000  1200
     CPU Frequency (MHz)

     ↑ Plus haute freq = plus de requêtes = plus saturation


8️⃣  VUE TABLEAU COMPARATIF - ARCHITECTURES
================================================================================

┌──────────────────┬───────────┬─────────┬──────────┬──────────────┐
│ Architecture     │ Cores@Freq│ L1/L2   │ DDR freq │ IC BW        │
├──────────────────┼───────────┼─────────┼──────────┼──────────────┤
│                  │           │         │          │              │
│ IoT Edge         │ 1@400MHz  │ 16/128  │ 400MHz   │ 6.4 GB/s    │
│ ├─ Power: Low    │           │ 4-way   │ LPDDR4   │ (limited)    │
│ └─ Perf: Minimal │           │         │          │              │
│                  │           │         │          │              │
│ Embedded         │ 2@600MHz  │ 32/256  │ 800MHz   │ 12.8 GB/s   │
│ ├─ Power: Med    │           │ 4-way   │ LPDDR4   │ (ok)         │
│ └─ Perf: Medium  │           │         │          │              │
│                  │           │         │          │              │
│ Mid-Range (YOU)  │ 4@800MHz  │ 32/512  │ 800MHz   │ 25.6 GB/s   │
│ ├─ Power: Normal │           │ 4/8-way │ LPDDR4   │ (saturé!)    │
│ └─ Perf: Good    │           │         │          │              │
│                  │           │         │          │              │
│ High-Perf        │ 8@1200MHz │ 64/1024 │ 1600MHz  │ 51.2 GB/s   │
│ ├─ Power: High   │           │ 8-way   │ LPDDR4   │ (plenty)     │
│ └─ Perf: Excellent│          │         │          │              │
│                  │           │         │          │              │
└──────────────────┴───────────┴─────────┴──────────┴──────────────┘

Recommandation pour vous:
    ➜ Rester à 800 MHz (thermal/power OK)
    ➜ Augmenter IC BW: 25.6 → 51.2 GB/s
    ➜ Ou augmenter L2: 512KB → 1MB


9️⃣  VUE SIMULATION STATE MACHINE
================================================================================

                    SoC Simulator State Machine

    ┌──────────────────────────────────────────────────────────┐
    │                  INITIALIZATION                          │
    └──────────────┬───────────────────────────────────────────┘
                   │
                   ▼
    ┌──────────────────────────────────────────────────────────┐
    │  CreateComponents:                                       │
    │  • L1 I/D Caches (per core)                             │
    │  • L2 Shared Cache                                      │
    │  • Interconnect Model                                   │
    │  • DDR Controller                                        │
    │  Config loaded: SoCConfig parameters                    │
    └──────────────┬───────────────────────────────────────────┘
                   │
                   ▼
    ┌──────────────────────────────────────────────────────────┐
    │              SIMULATION MAIN LOOP                        │
    │                                                          │
    │  For each cycle (duration_ns):                          │
    │                                                          │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 1. Fetch Instruction (per core)               │   │
    │    │    └─ L1 I-cache lookup                       │   │
    │    │       ├─ Hit (92%) → latency = 2ns           │   │
    │    │       └─ Miss → cascade to L2                 │   │
    │    └────────────────────────────────────────────────┘   │
    │    │                                                     │
    │    ▼                                                     │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 2. Data Access (50% of instructions)          │   │
    │    │    └─ L1 D-cache lookup                       │   │
    │    │       ├─ Hit (90%) → latency = 3ns           │   │
    │    │       └─ Miss → cascade to L2                 │   │
    │    └────────────────────────────────────────────────┘   │
    │    │                                                     │
    │    ▼                                                     │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 3. L2 Lookup (only on L1 miss)                │   │
    │    │    └─ L2 cache lookup                         │   │
    │    │       ├─ Hit (80%) → latency = 15ns          │   │
    │    │       └─ Miss → DDR access                    │   │
    │    └────────────────────────────────────────────────┘   │
    │    │                                                     │
    │    ▼                                                     │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 4. Interconnect (L2 miss only)                │   │
    │    │    └─ Arbitrage + contention model            │   │
    │    │       ├─ Base latency: 2ns                    │   │
    │    │       └─ Congestion penalty: +10-50ns         │   │
    │    └────────────────────────────────────────────────┘   │
    │    │                                                     │
    │    ▼                                                     │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 5. DDR Access (final level)                   │   │
    │    │    └─ Row buffer simulation                   │   │
    │    │       ├─ Hit (60%): ~25ns                     │   │
    │    │       └─ Miss (40%): ~65ns                    │   │
    │    └────────────────────────────────────────────────┘   │
    │    │                                                     │
    │    ▼                                                     │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 6. Update Statistics                          │   │
    │    │    • Cache hits/misses                        │   │
    │    │    • Latencies                                │   │
    │    │    • Congestion events                        │   │
    │    │    • IPC calculation                          │   │
    │    └────────────────────────────────────────────────┘   │
    │    │                                                     │
    │    ▼                                                     │
    │    ┌────────────────────────────────────────────────┐   │
    │    │ 7. Base CPU Cycle                             │   │
    │    │    time += cycle_ns (= 1000/freq_mhz)        │   │
    │    │    instructions += 1                          │   │
    │    └────────────────────────────────────────────────┘   │
    │                                                          │
    └──────────────┬───────────────────────────────────────────┘
                   │ (repeat until time > duration)
                   │
                   ▼
    ┌──────────────────────────────────────────────────────────┐
    │              GENERATE REPORT                             │
    │                                                          │
    │  • Calculate IPC = total_instr / total_cycles          │
    │  • Cache hit rates (L1, L2)                            │
    │  • DDR statistics                                      │
    │  • Interconnect congestion                             │
    │                                                          │
    └──────────────┬───────────────────────────────────────────┘
                   │
                   ▼
    ┌──────────────────────────────────────────────────────────┐
    │              OUTPUT RESULTS                              │
    │                                                          │
    │  ✓ SoC PERFORMANCE REPORT                               │
    │    - Configuration summary                              │
    │    - Performance metrics (IPC)                           │
    │    - Cache hierarchy stats                              │
    │    - Memory subsystem analysis                          │
    │    - Interconnect congestion                            │
    │                                                          │
    └──────────────────────────────────────────────────────────┘


🔟  VUE RÉSEAU DE DÉPENDANCES
================================================================================

               SoC Components Interaction Map

    ┌────────────────────────────────────────────────────┐
    │                  SoCConfig                         │
    │  (All parameters come from here)                   │
    └────┬──────────────────────────────────────────────┘
         │
         ├─────┬────────────────────┬────────────────────┐
         │     │                    │                    │
         ▼     ▼                    ▼                    ▼
    ┌────────┐ ┌────────┐      ┌──────────┐      ┌─────────────┐
    │ Cores  │ │ Caches │      │ IC Model │      │ DDR Control │
    │ (4x)   │ │ (L1/L2)│      │          │      │             │
    └────┬───┘ └───┬────┘      └────┬─────┘      └────┬────────┘
         │         │                │                 │
         └─────┬───┴────────────────┴─────────────────┘
               │
               ▼
         ┌─────────────────┐
         │  Simulation     │
         │  Main Loop      │
         │                 │
         │  Cycle by cycle │
         │  transaction    │
         │  processing     │
         └────────┬────────┘
                  │
                  ▼
         ┌─────────────────┐
         │  Statistics     │
         │  Collector      │
         │                 │
         │  IPC, hit rates │
         │  latencies      │
         │  congestion     │
         └────────┬────────┘
                  │
                  ▼
         ┌─────────────────┐
         │  Report         │
         │  Generator      │
         │                 │
         │  JSON output    │
         │  Text report    │
         └─────────────────┘


================================================================================
                          FIN DES DIAGRAMMES
================================================================================

Pour visualiser interactivement:
  • Voir ARCHITECTURE_VIEWER.html (fichier suivant)
  • Ou lancer: python3 sweep_params_standalone.py
  • Voir JSON results dans soc_results/

Pour plus de détails:
  • README.md (architecture documentation)
  • soc_sim_standalone.py (source code avec commentaires)

Légende:
  ● = Point de données
  ▓ = Zone saturée
  ░ = Zone active
  ✓ = Performance OK
  ⚠️ = Attention requise
  ❌ = Problème

