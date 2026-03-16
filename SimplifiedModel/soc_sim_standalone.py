"""
SoC Simulator - Version standalone (pas de dépendances externes)
Simulation déterministe pour exploration paramétrique rapide
"""

import json
import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
from enum import Enum


class TransactionType(Enum):
    """Types de transactions mémoire"""
    READ = "read"
    WRITE = "write"
    FETCH = "fetch"


@dataclass
class SoCConfig:
    """Configuration SoC"""
    # CPU
    num_cores: int = 4
    cpu_freq_mhz: int = 800
    
    # Caches (KB)
    l1_size_kb: int = 32
    l1_line_size: int = 64
    l1_assoc: int = 4
    
    l2_size_kb: int = 512
    l2_line_size: int = 64
    l2_assoc: int = 8
    
    # Mémoire DDR
    lpddr4_freq_mhz: int = 800
    lpddr4_tRCD_ns: float = 12.5
    lpddr4_tRP_ns: float = 12.5
    lpddr4_tRAS_ns: float = 40.0
    lpddr4_bank_width: int = 4
    lpddr4_burst_len: int = 16
    
    # Interconnect
    ic_latency_ns: float = 2.0
    ic_max_bandwidth_gbs: float = 25.6
    ic_num_ports: int = 8


class CacheModel:
    """Modèle de cache simplifié avec statistiques"""
    
    def __init__(self, name: str, size_kb: int, line_size: int, assoc: int, latency_ns: float):
        self.name = name
        self.size_kb = size_kb
        self.line_size = line_size
        self.assoc = assoc
        self.latency_ns = latency_ns
        
        self.num_lines = (size_kb * 1024) // line_size
        self.num_sets = self.num_lines // assoc
        
        self.hits = 0
        self.misses = 0
        self.access_count = 0
    
    def compute_hit_rate(self, addr: int, is_hit: bool) -> Tuple[bool, float]:
        """
        Simule accès cache.
        Hit rate réaliste : 85-95% pour L1, 70-90% pour L2
        """
        self.access_count += 1
        
        # Hit probability basée sur type cache
        if "L1" in self.name:
            hit_prob = 0.90  # 90% hit rate L1
        else:
            hit_prob = 0.80  # 80% hit rate L2
        
        # Déterministe basé sur adresse pour reproductibilité
        addr_hash = (addr >> 6) % 100
        is_hit = (addr_hash < (hit_prob * 100))
        
        if is_hit:
            self.hits += 1
            return True, self.latency_ns
        else:
            self.misses += 1
            return False, self.latency_ns
    
    def get_hit_rate(self) -> float:
        total = self.hits + self.misses
        return (self.hits / total * 100) if total > 0 else 0.0


class InterconnectModel:
    """Modèle interconnect avec contention"""
    
    def __init__(self, config: SoCConfig):
        self.config = config
        self.max_bandwidth_bytes_per_ns = config.ic_max_bandwidth_gbs / 1000.0
        self.total_bytes_transferred = 0
        self.total_time_ns = 0
        
        self.transactions_total = 0
        self.transactions_congested = 0
    
    def get_latency(self, size_bytes: int, current_time: float) -> float:
        """Calcule latence avec modèle de congestion"""
        # Latence de base
        latency = self.config.ic_latency_ns
        
        # Bande passante utilisée
        self.total_bytes_transferred += size_bytes
        time_window_ns = 1000.0  # Fenêtre d'analyse
        
        bandwidth_util = self.total_bytes_transferred / (self.max_bandwidth_bytes_per_ns * time_window_ns)
        bandwidth_util = min(1.0, bandwidth_util)
        
        # Congestion delay exponentielle
        congestion_delay = (bandwidth_util ** 2) * 50.0
        
        self.transactions_total += 1
        if bandwidth_util > 0.7:
            self.transactions_congested += 1
        
        # Réinitialiser périodiquement
        if current_time % 10000 < size_bytes:
            self.total_bytes_transferred = 0
        
        return latency + congestion_delay
    
    def get_congestion_pct(self) -> float:
        if self.transactions_total == 0:
            return 0.0
        return (self.transactions_congested / self.transactions_total) * 100


class DDRController:
    """Contrôleur LPDDR4"""
    
    def __init__(self, config: SoCConfig):
        self.config = config
        self.freq_mhz = config.lpddr4_freq_mhz
        self.cycle_ns = 1000.0 / self.freq_mhz
        
        self.total_accesses = 0
        self.row_hits = 0
        self.row_misses = 0
    
    def get_access_latency(self, addr: int) -> float:
        """Latence DDR avec hit/miss de row buffer"""
        self.total_accesses += 1
        
        cas_latency_ns = self.config.lpddr4_tRCD_ns
        burst_cycles = self.config.lpddr4_burst_len // 8
        burst_time_ns = burst_cycles * self.cycle_ns
        
        # Déterministe basé sur adresse
        addr_hash = (addr >> 12) % 100
        is_row_hit = (addr_hash < 60)  # 60% row hit rate
        
        if is_row_hit:
            self.row_hits += 1
            return cas_latency_ns + burst_time_ns
        else:
            self.row_misses += 1
            return (self.config.lpddr4_tRP_ns + 
                   self.config.lpddr4_tRCD_ns + 
                   cas_latency_ns + burst_time_ns)
    
    def get_row_hit_rate(self) -> float:
        total = self.row_hits + self.row_misses
        return (self.row_hits / total * 100) if total > 0 else 0.0


class SoCSimulator:
    """Simulateur SoC"""
    
    def __init__(self, config: SoCConfig):
        self.config = config
        self.cycle_ns = 1000.0 / config.cpu_freq_mhz
        
        # Composants
        self.l1_caches = []
        for i in range(config.num_cores * 2):  # I-cache + D-cache par cœur
            cache = CacheModel(
                name=f"L1_{i}",
                size_kb=config.l1_size_kb,
                line_size=config.l1_line_size,
                assoc=config.l1_assoc,
                latency_ns=3.0
            )
            self.l1_caches.append(cache)
        
        self.l2_cache = CacheModel(
            name="L2",
            size_kb=config.l2_size_kb,
            line_size=config.l2_line_size,
            assoc=config.l2_assoc,
            latency_ns=15.0
        )
        
        self.interconnect = InterconnectModel(config)
        self.ddr = DDRController(config)
        
        # Stats
        self.total_instructions = 0
        self.total_cycles = 0
        self.l1_accesses = 0
        self.l2_accesses = 0
    
    def simulate(self, duration_ns: float = 100000):
        """Lance la simulation"""
        current_time = 0.0
        instructions = 0
        memory_access_counter = 0
        
        # Pattern de workload simple et déterministe
        while current_time < duration_ns:
            # Instruction fetch (tous les cycles)
            fetch_addr = (instructions * 4) % 0x10000
            
            # Accès L1 I-cache
            l1_hit, l1_lat = self.l1_caches[0].compute_hit_rate(fetch_addr, True)
            current_time += l1_lat
            
            # 50% des instructions font un accès mémoire
            if instructions % 2 == 0:
                data_addr = 0x80000000 + (memory_access_counter * 8) % 0x100000
                memory_access_counter += 1
                
                # L1 D-cache access
                l1_hit_d, l1_lat_d = self.l1_caches[1].compute_hit_rate(data_addr, True)
                self.l1_accesses += 1
                
                if not l1_hit_d:
                    # L2 access
                    l2_hit, l2_lat = self.l2_cache.compute_hit_rate(data_addr, True)
                    self.l2_accesses += 1
                    current_time += l2_lat
                    
                    if not l2_hit:
                        # DDR access
                        ddr_lat = self.ddr.get_access_latency(data_addr)
                        ic_lat = self.interconnect.get_latency(8, current_time)
                        current_time += ddr_lat + ic_lat
                    else:
                        current_time += l2_lat
                else:
                    current_time += l1_lat_d
            
            # Cycle baseline
            current_time += self.cycle_ns
            instructions += 1
        
        self.total_instructions = instructions
        self.total_cycles = int(current_time / self.cycle_ns)
    
    def get_report(self) -> Dict:
        """Génère rapport"""
        ipc = self.total_instructions / self.total_cycles if self.total_cycles > 0 else 0
        
        # Moyennes caches
        l1_hits = sum(c.hits for c in self.l1_caches)
        l1_misses = sum(c.misses for c in self.l1_caches)
        l1_hr = (l1_hits / (l1_hits + l1_misses) * 100) if (l1_hits + l1_misses) > 0 else 0
        
        l2_hr = self.l2_cache.get_hit_rate()
        
        return {
            "config": {
                "num_cores": self.config.num_cores,
                "cpu_freq_mhz": self.config.cpu_freq_mhz,
                "l1_size_kb": self.config.l1_size_kb,
                "l2_size_kb": self.config.l2_size_kb,
                "lpddr4_freq_mhz": self.config.lpddr4_freq_mhz,
                "ic_latency_ns": self.config.ic_latency_ns,
            },
            "performance": {
                "ipc": ipc,
                "total_instructions": self.total_instructions,
                "total_cycles": self.total_cycles,
            },
            "cache": {
                "l1_hit_rate_pct": l1_hr,
                "l1_misses": l1_misses,
                "l2_hit_rate_pct": l2_hr,
                "l2_misses": self.l2_cache.misses,
            },
            "memory": {
                "ddr_row_hit_rate_pct": self.ddr.get_row_hit_rate(),
                "ddr_total_accesses": self.ddr.total_accesses,
            },
            "interconnect": {
                "congestion_pct": self.interconnect.get_congestion_pct(),
                "transactions_total": self.interconnect.transactions_total,
                "transactions_congested": self.interconnect.transactions_congested,
            }
        }
    
    def print_report(self):
        """Affiche rapport formaté"""
        report = self.get_report()
        
        print("\n" + "="*70)
        print(f"SoC PERFORMANCE REPORT")
        print("="*70)
        
        print(f"\n📊 CONFIGURATION:")
        print(f"  Cores: {report['config']['num_cores']}")
        print(f"  CPU Frequency: {report['config']['cpu_freq_mhz']} MHz")
        print(f"  L1 Cache: {report['config']['l1_size_kb']} KB")
        print(f"  L2 Cache: {report['config']['l2_size_kb']} KB")
        print(f"  DDR Frequency: {report['config']['lpddr4_freq_mhz']} MHz")
        
        print(f"\n⚡ PERFORMANCE:")
        print(f"  IPC: {report['performance']['ipc']:.3f}")
        print(f"  Total Instructions: {report['performance']['total_instructions']:,}")
        print(f"  Total Cycles: {report['performance']['total_cycles']:,}")
        
        print(f"\n💾 CACHE HIERARCHY:")
        print(f"  L1 Hit Rate: {report['cache']['l1_hit_rate_pct']:.1f}%")
        print(f"  L1 Misses: {report['cache']['l1_misses']}")
        print(f"  L2 Hit Rate: {report['cache']['l2_hit_rate_pct']:.1f}%")
        print(f"  L2 Misses: {report['cache']['l2_misses']}")
        
        print(f"\n🗄️  MEMORY:")
        print(f"  DDR Row Hit Rate: {report['memory']['ddr_row_hit_rate_pct']:.1f}%")
        print(f"  DDR Total Accesses: {report['memory']['ddr_total_accesses']}")
        
        print(f"\n🔗 INTERCONNECT:")
        print(f"  Congestion: {report['interconnect']['congestion_pct']:.1f}%")
        
        print("\n" + "="*70)
        
        return report


if __name__ == "__main__":
    # Configuration par défaut
    config = SoCConfig(
        num_cores=4,
        cpu_freq_mhz=800,
        l1_size_kb=32,
        l2_size_kb=512,
        lpddr4_freq_mhz=800,
        ic_latency_ns=2.0,
        ic_max_bandwidth_gbs=25.6
    )
    
    print("🚀 Démarrage simulateur SoC...")
    soc = SoCSimulator(config)
    soc.simulate(duration_ns=100000)
    soc.print_report()
