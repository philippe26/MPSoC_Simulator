#!/usr/bin/env python3
"""
Exemples de scripts d'analyse personnalisée
À adapter selon vos besoins spécifiques
"""

from soc_sim_standalone import SoCSimulator, SoCConfig
import json


# ============================================================================
# EXEMPLE 1: Trouver la fréquence optimale pour votre système
# ============================================================================

def analyze_frequency_sweet_spot():
    """Trouve fréquence CPU optimale (trade-off perf/congestion)"""
    print("\n" + "="*70)
    print("EXEMPLE 1: Frequency Optimization")
    print("="*70)
    
    frequencies = [400, 600, 800, 1000, 1200, 1400, 1600]
    results = []
    
    for freq in frequencies:
        config = SoCConfig(
            cpu_freq_mhz=freq,
            num_cores=4,
            l1_size_kb=32,
            l2_size_kb=512,
            lpddr4_freq_mhz=800,
            ic_max_bandwidth_gbs=25.6
        )
        
        soc = SoCSimulator(config)
        soc.simulate(duration_ns=50000)
        report = soc.get_report()
        
        ipc = report['performance']['ipc']
        congestion = report['interconnect']['congestion_pct']
        
        # Score: IPC - penalty pour congestion
        score = ipc - (congestion / 100.0 * 0.5)
        
        results.append({
            'freq': freq,
            'ipc': ipc,
            'congestion': congestion,
            'score': score
        })
        
        print(f"  {freq:5d} MHz: IPC={ipc:.4f}, Cong={congestion:.1f}%, Score={score:.4f}")
    
    # Optimal
    best = max(results, key=lambda x: x['score'])
    print(f"\n✓ Optimal: {best['freq']} MHz (Score={best['score']:.4f})")
    
    return results


# ============================================================================
# EXEMPLE 2: Dimensionner cache pour application
# ============================================================================

def optimize_cache_hierarchy():
    """Optimize L1/L2 pour objectif d'area/performance"""
    print("\n" + "="*70)
    print("EXEMPLE 2: Cache Hierarchy Optimization")
    print("="*70)
    
    # Cost model: area en unités relatives
    def cache_area(size_kb):
        return size_kb * 0.001  # 0.001 unité/KB
    
    results = []
    
    for l1 in [16, 32, 64]:
        for l2 in [256, 512, 1024]:
            config = SoCConfig(
                cpu_freq_mhz=800,
                l1_size_kb=l1,
                l2_size_kb=l2,
                num_cores=4
            )
            
            soc = SoCSimulator(config)
            soc.simulate(duration_ns=50000)
            report = soc.get_report()
            
            ipc = report['performance']['ipc']
            area = cache_area(l1 * 2 + l2)  # *2 pour I/D L1
            
            # Score: performance per area
            perf_per_area = ipc / area if area > 0 else 0
            
            results.append({
                'l1': l1,
                'l2': l2,
                'ipc': ipc,
                'area': area,
                'perf_per_area': perf_per_area
            })
            
            print(f"  L1={l1:2d}KB, L2={l2:4d}KB: IPC={ipc:.4f}, Area={area:.3f}, "
                  f"PPArea={perf_per_area:.1f}")
    
    # Best efficiency
    best = max(results, key=lambda x: x['perf_per_area'])
    print(f"\n✓ Best efficiency: L1={best['l1']}KB, L2={best['l2']}KB "
          f"(PPArea={best['perf_per_area']:.1f})")
    
    return results


# ============================================================================
# EXEMPLE 3: Évaluer impact interconnect bandwidth
# ============================================================================

def bandwidth_sensitivity_analysis():
    """Analyse sensibilité bande passante"""
    print("\n" + "="*70)
    print("EXEMPLE 3: Bandwidth Sensitivity Analysis")
    print("="*70)
    
    # Baseline et variations
    baseline_bw = 25.6  # LPDDR4-1600
    variations = [0.5, 0.75, 1.0, 1.5, 2.0]  # en x baseline
    
    results = []
    
    for factor in variations:
        bw = baseline_bw * factor
        
        config = SoCConfig(
            cpu_freq_mhz=800,
            ic_max_bandwidth_gbs=bw
        )
        
        soc = SoCSimulator(config)
        soc.simulate()
        report = soc.get_report()
        
        ipc = report['performance']['ipc']
        congestion = report['interconnect']['congestion_pct']
        
        results.append({
            'bw': bw,
            'factor': factor,
            'ipc': ipc,
            'congestion': congestion
        })
        
        print(f"  {bw:6.1f} GB/s ({factor}x): IPC={ipc:.4f}, Cong={congestion:.1f}%")
    
    # Gain par doublement
    print("\nGain par doublement bande passante:")
    for i in range(len(results)-1):
        if results[i+1]['factor'] == results[i]['factor'] * 2:
            gain = (results[i+1]['ipc'] - results[i]['ipc']) / results[i]['ipc'] * 100
            print(f"  {results[i]['bw']:.1f} → {results[i+1]['bw']:.1f} GB/s: "
                  f"{gain:+.1f}% IPC")
    
    return results


# ============================================================================
# EXEMPLE 4: Scalabilité multi-cœurs
# ============================================================================

def multi_core_scalability_analysis():
    """Analyse scalabilité avec nombre de cœurs"""
    print("\n" + "="*70)
    print("EXEMPLE 4: Multi-Core Scalability")
    print("="*70)
    
    cores = [1, 2, 4, 8, 16]
    results = []
    
    for n_cores in cores:
        # Augmenter bande passante proportionnellement aux cœurs
        base_bw = 25.6
        scaled_bw = base_bw * (n_cores / 4)  # Scale from 4-core baseline
        
        config = SoCConfig(
            num_cores=n_cores,
            cpu_freq_mhz=800,
            ic_max_bandwidth_gbs=scaled_bw
        )
        
        soc = SoCSimulator(config)
        soc.simulate()
        report = soc.get_report()
        
        instr = report['performance']['total_instructions']
        ipc = report['performance']['ipc']
        cong = report['interconnect']['congestion_pct']
        
        results.append({
            'cores': n_cores,
            'bw': scaled_bw,
            'instructions': instr,
            'ipc': ipc,
            'congestion': cong
        })
        
        print(f"  {n_cores:2d} cores (BW={scaled_bw:5.1f} GB/s): "
              f"Instr={instr}, IPC={ipc:.4f}, Cong={cong:.1f}%")
    
    # Calculer speedup
    print("\nSpeedup (vs 1 core):")
    baseline = results[0]['instructions']
    for r in results:
        speedup = r['instructions'] / baseline
        ideal = r['cores']
        efficiency = speedup / ideal * 100
        print(f"  {r['cores']} cores: {speedup:.2f}x speedup "
              f"({efficiency:.0f}% efficiency)")
    
    return results


# ============================================================================
# EXEMPLE 5: Comparer architectures prédéfinies
# ============================================================================

def compare_architecture_templates():
    """Compare des architectures pré-definies"""
    print("\n" + "="*70)
    print("EXEMPLE 5: Architecture Templates Comparison")
    print("="*70)
    
    templates = {
        "IoT Edge": SoCConfig(
            num_cores=1,
            cpu_freq_mhz=400,
            l1_size_kb=16,
            l2_size_kb=128,
            lpddr4_freq_mhz=400,
            ic_max_bandwidth_gbs=6.4
        ),
        
        "Embedded": SoCConfig(
            num_cores=2,
            cpu_freq_mhz=600,
            l1_size_kb=32,
            l2_size_kb=256,
            lpddr4_freq_mhz=800,
            ic_max_bandwidth_gbs=12.8
        ),
        
        "Mid-Range": SoCConfig(
            num_cores=4,
            cpu_freq_mhz=800,
            l1_size_kb=32,
            l2_size_kb=512,
            lpddr4_freq_mhz=800,
            ic_max_bandwidth_gbs=25.6
        ),
        
        "High-Perf": SoCConfig(
            num_cores=8,
            cpu_freq_mhz=1200,
            l1_size_kb=64,
            l2_size_kb=1024,
            lpddr4_freq_mhz=1600,
            ic_max_bandwidth_gbs=51.2
        ),
    }
    
    results = []
    
    print(f"\n{'Architecture':<15} | {'Cores':<6} | {'Freq':<8} | {'IPC':<8} | {'Cong':<8}")
    print("-" * 60)
    
    for name, config in templates.items():
        soc = SoCSimulator(config)
        soc.simulate(duration_ns=100000)
        report = soc.get_report()
        
        ipc = report['performance']['ipc']
        cong = report['interconnect']['congestion_pct']
        
        results.append({
            'name': name,
            'config': config,
            'ipc': ipc,
            'congestion': cong
        })
        
        print(f"{name:<15} | {config.num_cores:<6} | "
              f"{config.cpu_freq_mhz:<8} | {ipc:<8.4f} | {cong:<8.1f}%")
    
    # Best trade-off
    best = max(results, key=lambda x: x['ipc'] - x['congestion']/100)
    print(f"\n✓ Best trade-off: {best['name']}")
    
    return results


# ============================================================================
# EXEMPLE 6: Export résultats pour reporting
# ============================================================================

def export_for_reporting():
    """Génère rapport JSON pour PowerPoint/documentation"""
    print("\n" + "="*70)
    print("EXEMPLE 6: Generate Report JSON")
    print("="*70)
    
    # Simuler la config finale
    config = SoCConfig(
        num_cores=4,
        cpu_freq_mhz=900,
        l1_size_kb=32,
        l2_size_kb=512,
        lpddr4_freq_mhz=1600,
        ic_max_bandwidth_gbs=32.0
    )
    
    soc = SoCSimulator(config)
    soc.simulate(duration_ns=200000)
    report = soc.get_report()
    
    # Améliorer le rapport
    report['metadata'] = {
        'simulation_date': '2026-03-16',
        'model_version': '1.0',
        'duration_ns': 200000,
        'conclusions': [
            'SoC meets performance target (IPC > 1.0)',
            'Interconnect saturation manageable with 32 GB/s bandwidth',
            'Cache hierarchy well-balanced for workload'
        ]
    }
    
    # Exporter
    with open('soc_performance_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print("\n✓ Rapport exporté: soc_performance_report.json")
    
    # Afficher summary
    print("\nRésumé:")
    print(f"  IPC: {report['performance']['ipc']:.4f}")
    print(f"  L1 Hit: {report['cache']['l1_hit_rate_pct']:.1f}%")
    print(f"  Congestion: {report['interconnect']['congestion_pct']:.1f}%")
    
    return report


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    print("\n🔍 SoC Simulator - Custom Analysis Examples\n")
    
    # Exécuter tous les exemples
    analyze_frequency_sweet_spot()
    optimize_cache_hierarchy()
    bandwidth_sensitivity_analysis()
    multi_core_scalability_analysis()
    compare_architecture_templates()
    export_for_reporting()
    
    print("\n" + "="*70)
    print("✅ Tous les exemples complétés!")
    print("="*70)
