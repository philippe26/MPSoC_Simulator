#!/usr/bin/env python3
"""
Sweep paramétrique du SoC
Explore impact de différents paramètres sur la performance
"""

import json
from pathlib import Path
from soc_sim_standalone import SoCSimulator, SoCConfig


class SweepManager:
    """Gestionnaire de sweep paramétrique"""
    
    def __init__(self, output_dir: str = "./soc_results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.results = []
    
    def run_sim(self, config: SoCConfig) -> dict:
        """Exécute une simulation"""
        soc = SoCSimulator(config)
        soc.simulate(duration_ns=100000)
        return soc.get_report()
    
    def sweep_cpu_frequency(self):
        """Sweep fréquence CPU"""
        print("\n" + "="*70)
        print("SWEEP 1: CPU Frequency Impact")
        print("="*70)
        
        frequencies = [400, 600, 800, 1000, 1200]
        
        for freq in frequencies:
            config = SoCConfig(
                num_cores=4,
                cpu_freq_mhz=freq,
                l1_size_kb=32,
                l2_size_kb=512,
                lpddr4_freq_mhz=800,
                ic_latency_ns=2.0,
                ic_max_bandwidth_gbs=25.6,
            )
            
            print(f"  CPU_FREQ={freq:4d} MHz...", end=' ', flush=True)
            report = self.run_sim(config)
            self.results.append(report)
            print(f"✓ IPC={report['performance']['ipc']:.4f}, L1_HR={report['cache']['l1_hit_rate_pct']:.1f}%")
        
        self._export_results("cpu_frequency")
    
    def sweep_cache_sizes(self):
        """Sweep tailles L1/L2"""
        print("\n" + "="*70)
        print("SWEEP 2: Cache Size Impact")
        print("="*70)
        
        l1_sizes = [16, 32, 64]
        l2_sizes = [256, 512, 1024]
        
        count = 0
        total = len(l1_sizes) * len(l2_sizes)
        
        for l1 in l1_sizes:
            for l2 in l2_sizes:
                count += 1
                config = SoCConfig(
                    num_cores=4,
                    cpu_freq_mhz=800,
                    l1_size_kb=l1,
                    l2_size_kb=l2,
                    lpddr4_freq_mhz=800,
                    ic_latency_ns=2.0,
                    ic_max_bandwidth_gbs=25.6,
                )
                
                print(f"  [{count:2d}/{total}] L1={l1:2d}KB, L2={l2:4d}KB...", 
                      end=' ', flush=True)
                report = self.run_sim(config)
                self.results.append(report)
                print(f"✓ IPC={report['performance']['ipc']:.4f}")
        
        self._export_results("cache_sizes")
    
    def sweep_memory_latency(self):
        """Sweep latences DDR et interconnect"""
        print("\n" + "="*70)
        print("SWEEP 3: Memory Latency Impact")
        print("="*70)
        
        ddr_latencies = [10, 15, 20, 30]
        ic_latencies = [1.0, 2.0, 5.0, 10.0]
        
        count = 0
        total = len(ddr_latencies) * len(ic_latencies)
        
        for ddr_lat in ddr_latencies:
            for ic_lat in ic_latencies:
                count += 1
                config = SoCConfig(
                    num_cores=4,
                    cpu_freq_mhz=800,
                    l1_size_kb=32,
                    l2_size_kb=512,
                    lpddr4_freq_mhz=800,
                    lpddr4_tRCD_ns=ddr_lat,
                    ic_latency_ns=ic_lat,
                    ic_max_bandwidth_gbs=25.6,
                )
                
                print(f"  [{count:2d}/{total:2d}] DDR_tRCD={ddr_lat:2.0f}ns, IC_LAT={ic_lat:4.1f}ns...", 
                      end=' ', flush=True)
                report = self.run_sim(config)
                self.results.append(report)
                print(f"✓ IPC={report['performance']['ipc']:.4f}")
        
        self._export_results("memory_latency")
    
    def sweep_bandwidth(self):
        """Sweep bande passante interconnect"""
        print("\n" + "="*70)
        print("SWEEP 4: Interconnect Bandwidth Impact")
        print("="*70)
        
        bandwidths = [12.8, 25.6, 51.2, 102.4]
        
        for bw in bandwidths:
            config = SoCConfig(
                num_cores=4,
                cpu_freq_mhz=800,
                l1_size_kb=32,
                l2_size_kb=512,
                lpddr4_freq_mhz=800,
                ic_latency_ns=2.0,
                ic_max_bandwidth_gbs=bw,
            )
            
            print(f"  IC_BW={bw:6.1f} GB/s...", end=' ', flush=True)
            report = self.run_sim(config)
            self.results.append(report)
            print(f"✓ Congestion={report['interconnect']['congestion_pct']:.1f}%")
        
        self._export_results("bandwidth")
    
    def sweep_num_cores(self):
        """Sweep nombre de cœurs"""
        print("\n" + "="*70)
        print("SWEEP 5: Number of Cores Scalability")
        print("="*70)
        
        cores = [1, 2, 4, 8]
        
        for n_cores in cores:
            config = SoCConfig(
                num_cores=n_cores,
                cpu_freq_mhz=800,
                l1_size_kb=32,
                l2_size_kb=512,
                lpddr4_freq_mhz=800,
                ic_latency_ns=2.0,
                ic_max_bandwidth_gbs=25.6,
            )
            
            print(f"  Cores={n_cores}...", end=' ', flush=True)
            report = self.run_sim(config)
            self.results.append(report)
            instr = report['performance']['total_instructions']
            print(f"✓ Instructions={instr:6d}, Congestion={report['interconnect']['congestion_pct']:.1f}%")
        
        self._export_results("num_cores")
    
    def _export_results(self, name: str):
        """Exporte derniers résultats en JSON"""
        json_file = self.output_dir / f"{name}_results.json"
        
        with open(json_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n  ✓ Résultats exportés: {json_file}")


class ResultsAnalyzer:
    """Analyse les résultats"""
    
    @staticmethod
    def print_analysis(results: list, sweep_name: str):
        """Imprime analyse des résultats"""
        if not results:
            return
        
        print("\n" + "="*70)
        print(f"ANALYSE: {sweep_name}")
        print("="*70)
        
        # Extraire colonne clé
        if sweep_name == "cpu_frequency":
            freq_ipc = [(r['config']['cpu_freq_mhz'], r['performance']['ipc']) 
                       for r in results]
            freq_ipc.sort()
            
            print("\nImpact fréquence CPU sur IPC:")
            print(f"{'Freq (MHz)':>12} | {'IPC':>8} | {'Trend':>10}")
            print("-" * 35)
            
            for i, (freq, ipc) in enumerate(freq_ipc):
                trend = ""
                if i > 0:
                    prev_ipc = freq_ipc[i-1][1]
                    if ipc > prev_ipc:
                        trend = "↑ +{:.1%}".format((ipc - prev_ipc) / prev_ipc)
                    elif ipc < prev_ipc:
                        trend = "↓ {:.1%}".format((prev_ipc - ipc) / prev_ipc)
                
                print(f"{freq:12.0f} | {ipc:8.4f} | {trend:>10}")
        
        elif sweep_name == "cache_sizes":
            print("\nImpact taille cache sur IPC:")
            
            # Grouper par L1
            by_l1 = {}
            for r in results:
                l1 = r['config']['l1_size_kb']
                if l1 not in by_l1:
                    by_l1[l1] = []
                by_l1[l1].append((r['config']['l2_size_kb'], r['performance']['ipc']))
            
            for l1 in sorted(by_l1.keys()):
                print(f"\nL1={l1}KB:")
                by_l1[l1].sort()
                for l2, ipc in by_l1[l1]:
                    print(f"  L2={l2:4d}KB → IPC={ipc:.4f}")
        
        elif sweep_name == "bandwidth":
            # Extraire bande passante depuis les résultats
            bw_values = [12.8, 25.6, 51.2, 102.4]
            bw_data = []
            for i, bw in enumerate(bw_values):
                if i < len(results):
                    r = results[i]
                    bw_data.append((bw, 
                                   r['performance']['ipc'],
                                   r['interconnect']['congestion_pct']))
            
            print("\nImpact bande passante sur IPC et congestion:")
            print(f"{'BW (GB/s)':>12} | {'IPC':>8} | {'Congestion (%)':>15}")
            print("-" * 40)
            
            for bw, ipc, cong in bw_data:
                print(f"{bw:12.1f} | {ipc:8.4f} | {cong:15.1f}")
            
            # Trouver point optimal
            best_idx = max(range(len(bw_data)), key=lambda i: bw_data[i][1])
            best = bw_data[best_idx]
            print(f"\n📈 Optimal: BW={best[0]:.1f} GB/s (IPC={best[1]:.4f})")
        
        elif sweep_name == "num_cores":
            core_data = [(r['config']['num_cores'],
                         r['performance']['total_instructions'],
                         r['performance']['ipc'],
                         r['interconnect']['congestion_pct'])
                        for r in results]
            core_data.sort()
            
            print("\nScalabilité multi-cœurs:")
            print(f"{'Cores':>6} | {'Instructions':>12} | {'IPC':>8} | {'Congestion (%)':>15}")
            print("-" * 50)
            
            for cores, instr, ipc, cong in core_data:
                print(f"{cores:6d} | {instr:12d} | {ipc:8.4f} | {cong:15.1f}")
            
            # Scalabilité linéaire
            if len(core_data) >= 2:
                speedup = core_data[-1][1] / core_data[0][1]
                ideal_speedup = core_data[-1][0] / core_data[0][0]
                efficiency = speedup / ideal_speedup
                print(f"\n📊 Speedup: {speedup:.2f}x (Efficacité: {efficiency:.1%})")


def main():
    """Exécution principale"""
    print("\n" + "="*70)
    print("SoC PARAMETER SWEEP - Exploration Phase")
    print("="*70)
    
    manager = SweepManager()
    analyzer = ResultsAnalyzer()
    
    # Exécuter tous les sweeps
    manager.results = []
    manager.sweep_cpu_frequency()
    analyzer.print_analysis(manager.results, "cpu_frequency")
    
    manager.results = []
    manager.sweep_cache_sizes()
    analyzer.print_analysis(manager.results, "cache_sizes")
    
    manager.results = []
    manager.sweep_bandwidth()
    analyzer.print_analysis(manager.results, "bandwidth")
    
    manager.results = []
    manager.sweep_num_cores()
    analyzer.print_analysis(manager.results, "num_cores")
    
    # Résumé
    print("\n" + "="*70)
    print("✅ EXPLORATION TERMINÉE")
    print("="*70)
    print(f"\n📁 Résultats sauvegardés dans: ./soc_results/")
    print("\nProchaines étapes recommandées:")
    print("  1. Analyser les fichiers JSON exportés")
    print("  2. Identifier le point optimal fréquence/bande passante")
    print("  3. Valider avec profiling sur hardware réel")
    print("  4. Affiner modèle pour cache coherency si multi-cœur")


if __name__ == "__main__":
    main()
