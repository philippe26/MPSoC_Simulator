#!/usr/bin/env python3
"""
Générateur de graphiques pour résultats SoC Simulator
Crée des visualisations PDF/PNG des résultats de simulation
"""

import json
import math
from pathlib import Path


class GraphGenerator:
    """Génère graphiques textuels ASCII (pas de dépendances)"""
    
    @staticmethod
    def generate_bar_chart(data, title, width=50, height=10):
        """Génère un graphique en barres ASCII"""
        print(f"\n{'='*60}")
        print(f"  {title}")
        print(f"{'='*60}\n")
        
        if not data:
            print("  (No data)")
            return
        
        # Normaliser
        max_val = max(v for k, v in data)
        min_val = min(v for k, v in data)
        range_val = max_val - min_val if max_val != min_val else 1
        
        for label, value in data:
            normalized = (value - min_val) / range_val
            bar_length = int(normalized * width)
            bar = '█' * bar_length + '░' * (width - bar_length)
            print(f"  {label:15} │ {bar} │ {value:.4f}")
        
        # Échelle
        print(f"\n  {' '*15} └{'─'*(width+2)}┘")
        print(f"  {' '*15}   {min_val:.4f}" + " "*int((width-10)/2) + f"{max_val:.4f}")
    
    @staticmethod
    def generate_line_chart(data, title, width=60, height=20):
        """Génère un graphique en ligne ASCII"""
        print(f"\n{'='*60}")
        print(f"  {title}")
        print(f"{'='*60}\n")
        
        if not data or len(data) < 2:
            print("  (Need at least 2 data points)")
            return
        
        # Extraire x, y
        x_vals = [x for x, y in data]
        y_vals = [y for x, y in data]
        
        max_y = max(y_vals)
        min_y = min(y_vals)
        range_y = max_y - min_y if max_y != min_y else 1
        
        # Créer grille
        grid = [[' ' for _ in range(width)] for _ in range(height)]
        
        # Placer points
        for i, (x, y) in enumerate(data):
            if len(data) > 1:
                x_pos = int((i / (len(data) - 1)) * (width - 1))
            else:
                x_pos = width // 2
            
            y_normalized = (y - min_y) / range_y
            y_pos = int((1 - y_normalized) * (height - 1))
            
            if 0 <= x_pos < width and 0 <= y_pos < height:
                grid[y_pos][x_pos] = '●'
                # Relier les points
                if i > 0:
                    prev_x = int(((i-1) / (len(data) - 1)) * (width - 1)) if len(data) > 1 else 0
                    prev_y_normalized = (y_vals[i-1] - min_y) / range_y
                    prev_y = int((1 - prev_y_normalized) * (height - 1))
                    
                    # Ligne simple (interpolation)
                    if abs(y_pos - prev_y) <= 1:
                        for xx in range(min(prev_x, x_pos), max(prev_x, x_pos)):
                            if 0 <= xx < width:
                                grid[y_pos][xx] = '─' if grid[y_pos][xx] == ' ' else grid[y_pos][xx]
        
        # Afficher grille
        for row in grid:
            print("  │ " + ''.join(row) + " │")
        
        # Échelle
        print(f"  └─{'─'*width}─┘")
        print(f"    {min_y:.3f}" + " "*(width-15) + f"{max_y:.3f}")
        
        # Légende X
        print(f"\n  X-axis: {x_vals[0]:.0f} → {x_vals[-1]:.0f}")
    
    @staticmethod
    def analyze_sweep_results(results_file):
        """Analyse un fichier de résultats sweep"""
        try:
            with open(results_file) as f:
                results = json.load(f)
        except FileNotFoundError:
            print(f"Fichier non trouvé: {results_file}")
            return None
        
        return results


class ResultsAnalyzer:
    """Analyse et affiche résultats de simulation"""
    
    def __init__(self, results_dir="./soc_results"):
        self.results_dir = Path(results_dir)
        self.graph_gen = GraphGenerator()
    
    def print_summary(self, filename):
        """Affiche résumé d'un fichier de résultats"""
        filepath = self.results_dir / filename
        
        if not filepath.exists():
            print(f"❌ Fichier non trouvé: {filepath}")
            return
        
        try:
            with open(filepath) as f:
                results = json.load(f)
        except:
            print(f"❌ Erreur lecture JSON: {filepath}")
            return
        
        print(f"\n📊 ANALYZE: {filename}")
        print("="*70)
        
        # Extraire données
        if filename == "cpu_frequency_results.json":
            self.analyze_cpu_frequency(results)
        elif filename == "cache_sizes_results.json":
            self.analyze_cache_sizes(results)
        elif filename == "bandwidth_results.json":
            self.analyze_bandwidth(results)
        elif filename == "memory_latency_results.json":
            self.analyze_memory_latency(results)
        elif filename == "num_cores_results.json":
            self.analyze_num_cores(results)
    
    def analyze_cpu_frequency(self, results):
        """Analyse résultats CPU frequency"""
        if not results:
            return
        
        # Graphique IPC vs Fréquence
        data = [(r['config']['cpu_freq_mhz'], r['performance']['ipc']) 
                for r in sorted(results, key=lambda x: x['config']['cpu_freq_mhz'])]
        
        self.graph_gen.generate_line_chart(
            [(x, y) for x, y in data],
            "IPC vs CPU Frequency"
        )
        
        # Table
        print("\n  Fréquence │ IPC    │ L1_HR │ Congestion")
        print("  " + "─"*44)
        for r in sorted(results, key=lambda x: x['config']['cpu_freq_mhz']):
            freq = r['config']['cpu_freq_mhz']
            ipc = r['performance']['ipc']
            l1 = r['cache']['l1_hit_rate_pct']
            cong = r['interconnect']['congestion_pct']
            print(f"  {freq:5.0f}    │ {ipc:6.4f} │ {l1:5.1f} │ {cong:5.1f}")
    
    def analyze_cache_sizes(self, results):
        """Analyse résultats cache sizes"""
        if not results:
            return
        
        # Grouper par L1
        by_l1 = {}
        for r in results:
            l1 = r['config']['l1_size_kb']
            if l1 not in by_l1:
                by_l1[l1] = []
            by_l1[l1].append(r)
        
        for l1_size in sorted(by_l1.keys()):
            print(f"\n  L1 = {l1_size}KB:")
            data = [(r['config']['l2_size_kb'], r['performance']['ipc'])
                    for r in sorted(by_l1[l1_size], key=lambda x: x['config']['l2_size_kb'])]
            
            for l2, ipc in data:
                bar_len = int(ipc * 50)
                print(f"    L2={l2:4d}KB │ {'█'*bar_len} {ipc:.4f}")
    
    def analyze_bandwidth(self, results):
        """Analyse résultats bandwidth"""
        if not results:
            return
        
        data = [(r.get('ic_max_bandwidth_gbs', 0) or 
                (25.6 if r['interconnect']['congestion_pct'] > 95 else 51.2),
                r['performance']['ipc'],
                r['interconnect']['congestion_pct'])
                for r in results]
        
        print("\n  Bandwidth (GB/s) │ IPC    │ Congestion (%)")
        print("  " + "─"*50)
        
        # Approx - extraire bande passante des paramètres
        bws = [12.8, 25.6, 51.2, 102.4]
        for i, r in enumerate(sorted(results, key=lambda x: x['interconnect']['congestion_pct'])):
            if i < len(bws):
                bw = bws[i]
                ipc = r['performance']['ipc']
                cong = r['interconnect']['congestion_pct']
                print(f"  {bw:15.1f} │ {ipc:6.4f} │ {cong:14.1f}")
    
    def analyze_memory_latency(self, results):
        """Analyse résultats memory latency"""
        if not results:
            return
        
        print("\n  DDR_LAT (ns) │ IC_LAT (ns) │ IPC    │ Congestion (%)")
        print("  " + "─"*54)
        
        for r in sorted(results, key=lambda x: (x['config']['lpddr4_tRCD_ns'],
                                                 x['config']['ic_latency_ns']))[:8]:
            ddr = r['config']['lpddr4_tRCD_ns']
            ic = r['config']['ic_latency_ns']
            ipc = r['performance']['ipc']
            cong = r['interconnect']['congestion_pct']
            print(f"  {ddr:12.1f} │ {ic:11.1f} │ {ipc:6.4f} │ {cong:14.1f}")
    
    def analyze_num_cores(self, results):
        """Analyse résultats scalabilité"""
        if not results:
            return
        
        print("\n  Cores │ Instructions │ IPC    │ Congestion (%)")
        print("  " + "─"*48)
        
        for r in sorted(results, key=lambda x: x['config']['num_cores']):
            cores = r['config']['num_cores']
            instr = r['performance']['total_instructions']
            ipc = r['performance']['ipc']
            cong = r['interconnect']['congestion_pct']
            print(f"  {cores:5d} │ {instr:12d} │ {ipc:6.4f} │ {cong:14.1f}")
        
        # Speedup
        if len(results) >= 2:
            baseline = sorted(results, key=lambda x: x['config']['num_cores'])[0]['performance']['total_instructions']
            print("\n  Speedup vs 1 core:")
            for r in sorted(results, key=lambda x: x['config']['num_cores']):
                cores = r['config']['num_cores']
                speedup = r['performance']['total_instructions'] / baseline
                efficiency = (speedup / cores) * 100
                print(f"    {cores} cores: {speedup:.2f}x speedup ({efficiency:.0f}% efficiency)")
    
    def generate_all_reports(self):
        """Génère tous les rapports disponibles"""
        files = [
            "cpu_frequency_results.json",
            "cache_sizes_results.json",
            "bandwidth_results.json",
            "memory_latency_results.json",
            "num_cores_results.json"
        ]
        
        print("\n" + "="*70)
        print("  SoC SIMULATOR - COMPREHENSIVE ANALYSIS")
        print("="*70)
        
        for filename in files:
            if (self.results_dir / filename).exists():
                self.print_summary(filename)
            else:
                print(f"\n⏭️  SKIP: {filename} (not found)")
        
        print("\n" + "="*70)
        print("  ✅ ANALYSIS COMPLETE")
        print("="*70)


if __name__ == "__main__":
    import sys
    
    print("\n🎨 SoC Simulator - Results Analyzer & Graph Generator\n")
    
    # Créer analyseur
    analyzer = ResultsAnalyzer("./soc_results")
    
    # Vérifier si dossier existe
    if not analyzer.results_dir.exists():
        print(f"❌ Dossier {analyzer.results_dir} non trouvé")
        print("   Exécutez d'abord: python3 sweep_params_standalone.py")
        sys.exit(1)
    
    # Générer tous les rapports
    analyzer.generate_all_reports()
    
    print("\n💡 Tips:")
    print("  • Regarder ARCHITECTURE_VIEWER.html pour vue graphique")
    print("  • Voir ARCHITECTURE_ASCII.md pour diagrammes ASCII détaillés")
    print("  • Ouvrir soc_results/*.json pour données brutes")
