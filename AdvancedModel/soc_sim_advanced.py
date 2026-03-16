#!/usr/bin/env python3
"""
SoC Simulator Advanced (CORRECTED) - Architecture réaliste avec:
- Cache L2 privatisé par cœur
- Cache L1 séparé I/D
- Dual-issue (2 instr/cycle)
- Write policy: WT (Write Through) ou CB (Copy Back)
- Associativité configurable (2-16 ways)
- Interconnect local L1-L2 + périphériques
- Interconnect DDR avec multiplexage temporel (time slots)
- CDC (Clock Domain Crossing) pour changements de fréquence
- Domaines de horloge multiples
"""

from dataclasses import dataclass
from enum import Enum
from collections import defaultdict
from typing import Dict, List, Tuple, Optional


class WritePolicy(Enum):
    """Politiques d'écriture cache"""
    WT = "write_through"  # Write-through: écriture immédiate en mémoire
    CB = "copy_back"      # Copy-back/Write-back: écriture à l'éviction


class TransactionType(Enum):
    """Types de transactions"""
    READ = "read"
    WRITE = "write"
    FETCH = "fetch"
    LOCAL_PERIPH = "local_periph"


@dataclass
class SoCAdvancedConfig:
    """Configuration SoC avancée (CORRIGÉE)"""
    # CPU
    num_cores: int = 4
    cpu_freq_mhz: int = 900           # 500-1500 MHz variable
    dual_issue: bool = True            # 2 instructions/cycle
    
    # Cache L1 (I-Cache et D-Cache séparés)
    l1_size_kb: int = 32               # Par cache (I ET D)
    l1_line_size: int = 64
    l1_assoc: int = 4                  # 2-16 ways, default 4
    l1_write_policy: str = "WT"        # "WT" ou "CB"
    
    # Cache L2 PRIVÉ par cœur
    l2_size_kb: int = 256              # Par cœur!
    l2_line_size: int = 64
    l2_assoc: int = 8                  # 2-16 ways, default 8
    l2_write_policy: str = "WT"        # "WT" ou "CB"
    
    # Interconnect local (L1-L2 + périphériques)
    local_ic_freq_mhz: int = 300
    local_ic_latency_ns: float = 5.0
    
    # Interconnect DDR
    ddr_ic_freq_mhz: int = 300
    ddr_ic_slots: int = 4
    ddr_ic_latency_ns: float = 5.0
    
    # DDR4
    ddr4_freq_mhz: int = 800
    ddr4_tRCD_ns: float = 13.75
    ddr4_tRP_ns: float = 13.75
    ddr4_tRAS_ns: float = 35.0
    ddr4_bank_width: int = 8
    ddr4_burst_len: int = 8
    
    # CDC (Clock Domain Crossing)
    cdc_latency_cycles: int = 10
    
    # Périphériques locaux
    has_local_timer: bool = True
    has_local_rom: bool = True


class CacheModel:
    """Modèle cache avec paramètres configurables"""
    
    def __init__(self, name: str, size_kb: int, line_size: int, 
                 assoc: int, latency_ns: float, write_policy: str = "WT"):
        """
        Args:
            name: Nom du cache
            size_kb: Taille en KB
            line_size: Taille ligne en bytes
            assoc: Associativité (2-16 ways)
            latency_ns: Latence d'accès
            write_policy: "WT" (Write-Through) ou "CB" (Copy-Back)
        """
        self.name = name
        self.size_kb = size_kb
        self.line_size = line_size
        self.assoc = max(2, min(16, assoc))  # Clamp 2-16
        self.latency_ns = latency_ns
        self.write_policy = write_policy
        
        self.num_lines = (size_kb * 1024) // line_size
        self.num_sets = self.num_lines // self.assoc
        
        # Stats
        self.hits = 0
        self.misses = 0
        self.writes = 0
        self.write_through_events = 0  # Pour WT
        self.cache = {}
        self.lru_counter = defaultdict(int)
        self.access_count = 0
        self.dirty_bits = {}  # Pour CB
    
    def get_set_index(self, addr: int) -> int:
        return (addr // self.line_size) % self.num_sets
    
    def get_tag(self, addr: int) -> int:
        return addr // (self.line_size * self.num_sets)
    
    def access(self, addr: int, is_write: bool = False) -> Tuple[bool, float]:
        """
        Accès cache
        Retourne: (hit, latency_ns)
        """
        tag = self.get_tag(addr)
        set_idx = self.get_set_index(addr)
        key = (set_idx, tag)
        
        self.access_count += 1
        
        if key in self.cache:
            # HIT
            self.hits += 1
            self.lru_counter[key] = self.access_count
            
            if is_write:
                self.writes += 1
                if self.write_policy == "WT":
                    # WT: écriture immédiate en mémoire
                    self.write_through_events += 1
                    return True, self.latency_ns + 5  # +5ns pour WT
                else:
                    # CB: marquer comme dirty
                    self.dirty_bits[key] = True
                    return True, self.latency_ns
            
            return True, self.latency_ns
        else:
            # MISS
            self.misses += 1
            
            # Éviction LRU si set plein
            set_keys = [(k, self.lru_counter[k]) for k in self.cache.keys() 
                        if k[0] == set_idx]
            
            if len(set_keys) >= self.assoc:
                lru_key = min(set_keys, key=lambda x: x[1])[0]
                if self.write_policy == "CB" and self.dirty_bits.get(lru_key, False):
                    # CB: writeback du dirty line
                    pass  # Latence writeback non modélisée ici
                del self.cache[lru_key]
                self.dirty_bits.pop(lru_key, None)
            
            self.cache[key] = True
            self.lru_counter[key] = self.access_count
            if is_write and self.write_policy == "CB":
                self.dirty_bits[key] = True
            
            return False, self.latency_ns
    
    def get_hit_rate(self) -> float:
        total = self.hits + self.misses
        return (self.hits / total * 100) if total > 0 else 0.0


class LocalPeripheral:
    """Périphérique local (Timer, ROM)"""
    
    def __init__(self, name: str, core_id: int, latency_ns: float = 3.0):
        self.name = name
        self.core_id = core_id
        self.latency_ns = latency_ns
        self.accesses = 0
    
    def access(self) -> float:
        self.accesses += 1
        return self.latency_ns


class CDCModule:
    """Clock Domain Crossing"""
    
    def __init__(self, source_freq_mhz: int, dest_freq_mhz: int, 
                 cdc_latency_cycles: int = 10):
        self.source_freq = source_freq_mhz
        self.dest_freq = dest_freq_mhz
        self.cdc_latency_cycles = cdc_latency_cycles
        self.crossings = 0
    
    def get_latency_cycles(self) -> int:
        self.crossings += 1
        return self.cdc_latency_cycles
    
    def get_latency_ns(self, cpu_freq_mhz: int) -> float:
        cycle_ns = 1000.0 / cpu_freq_mhz
        return self.cdc_latency_cycles * cycle_ns


class LocalInterconnect:
    """Interconnect local L1-L2 + périphériques (300 MHz)"""
    
    def __init__(self, config: SoCAdvancedConfig, core_id: int):
        self.config = config
        self.core_id = core_id
        self.freq_mhz = config.local_ic_freq_mhz
        self.cycle_ns = 1000.0 / self.freq_mhz
        
        # Cache L2 privatisé
        self.l2_cache = CacheModel(
            name=f"L2_Core{core_id}",
            size_kb=config.l2_size_kb,
            line_size=config.l2_line_size,
            assoc=config.l2_assoc,
            latency_ns=15.0,
            write_policy=config.l2_write_policy
        )
        
        # Périphériques
        self.timer = LocalPeripheral(f"Timer_{core_id}", core_id)
        self.rom = LocalPeripheral(f"ROM_{core_id}", core_id, latency_ns=10.0)
        
        self.transactions = 0
    
    def is_local_periph_addr(self, addr: int) -> bool:
        return (addr >= 0x80000000) and (addr <= 0x8000FFFF)
    
    def access(self, addr: int, is_write: bool = False) -> Tuple[bool, float, bool]:
        """Retourne: (hit, latency_ns, is_local_periph)"""
        self.transactions += 1
        
        if self.is_local_periph_addr(addr):
            if (addr & 0x0F000) == 0x0000:
                return True, self.timer.access(), True
            else:
                return True, self.rom.access(), True
        
        # Accès L2
        l2_hit, l2_lat = self.l2_cache.access(addr, is_write)
        return l2_hit, l2_lat, False


class DDRInterconnect:
    """Interconnect DDR avec multiplexage temporel"""
    
    def __init__(self, config: SoCAdvancedConfig):
        self.config = config
        self.freq_mhz = config.ddr_ic_freq_mhz
        self.cycle_ns = 1000.0 / self.freq_mhz
        
        self.num_slots = config.ddr_ic_slots
        self.slot_duration_ns = self.cycle_ns * 100
        
        self.ddr_accesses_per_core = defaultdict(int)
        self.ddr_latencies_per_core = defaultdict(float)
        self.total_transactions = 0
    
    def get_next_available_slot(self, core_id: int) -> float:
        slot_assigned = core_id % self.num_slots
        wait_time = (slot_assigned - (self.total_transactions % self.num_slots)) * self.slot_duration_ns
        if wait_time < 0:
            wait_time += self.num_slots * self.slot_duration_ns
        return wait_time
    
    def access(self, core_id: int, addr: int) -> float:
        self.total_transactions += 1
        self.ddr_accesses_per_core[core_id] += 1
        
        slot_latency = self.get_next_available_slot(core_id)
        ddr_lat = 50 + (addr % 100) % 50
        total_latency = slot_latency + ddr_lat
        self.ddr_latencies_per_core[core_id] += total_latency
        
        return total_latency
    
    def get_avg_latency(self, core_id: int) -> float:
        accesses = self.ddr_accesses_per_core[core_id]
        if accesses == 0:
            return 0
        return self.ddr_latencies_per_core[core_id] / accesses


class ProcessorCore:
    """Cœur RISC-V avec dual-issue et caches L1 séparés"""
    
    def __init__(self, core_id: int, config: SoCAdvancedConfig, 
                 ddr_ic: DDRInterconnect, cdc_to_ddr: CDCModule):
        self.core_id = core_id
        self.config = config
        self.ddr_ic = ddr_ic
        self.cdc_to_ddr = cdc_to_ddr
        
        self.freq_mhz = config.cpu_freq_mhz
        self.cycle_ns = 1000.0 / self.freq_mhz
        self.dual_issue = config.dual_issue
        
        # L1 caches séparés
        self.l1_icache = CacheModel(
            name=f"L1_I_Core{core_id}",
            size_kb=config.l1_size_kb,
            line_size=config.l1_line_size,
            assoc=config.l1_assoc,
            latency_ns=2.0,
            write_policy=config.l1_write_policy
        )
        
        self.l1_dcache = CacheModel(
            name=f"L1_D_Core{core_id}",
            size_kb=config.l1_size_kb,
            line_size=config.l1_line_size,
            assoc=config.l1_assoc,
            latency_ns=3.0,
            write_policy=config.l1_write_policy
        )
        
        # Local interconnect
        self.local_ic = LocalInterconnect(config, core_id)
        
        # Stats
        self.instructions_executed = 0
        self.cycles_executed = 0
        self.cdc_crossings = 0
    
    def run(self, duration_ns: float):
        """Simule exécution du cœur"""
        current_time = 0.0
        
        while current_time < duration_ns:
            self.cycles_executed += 1
            
            # Dual-issue: 2 instructions par cycle
            num_instrs = 2 if self.dual_issue else 1
            self.instructions_executed += num_instrs
            
            for _ in range(num_instrs):
                # Fetch instruction
                fetch_addr = self.core_id * 0x10000 + (self.cycles_executed * 4) % 0x10000
                l1_hit, l1_lat = self.l1_icache.access(fetch_addr, is_write=False)
                current_time += l1_lat
                
                # Data access (50%)
                if self.cycles_executed % 2 == 0:
                    data_addr = 0x80000000 + (self.cycles_executed * 8) % 0x1000000
                    is_write = self.cycles_executed % 4 == 0  # 25% writes
                    
                    # L1 D-cache
                    l1_hit_d, l1_lat_d = self.l1_dcache.access(data_addr, is_write=is_write)
                    current_time += l1_lat_d
                    
                    if not l1_hit_d:
                        # Local IC (L2)
                        l2_hit, l2_lat, is_periph = self.local_ic.access(data_addr, is_write)
                        current_time += l2_lat
                        
                        if not l2_hit and not is_periph:
                            # DDR access (avec CDC)
                            cdc_cycles = self.cdc_to_ddr.get_latency_cycles()
                            cdc_lat = cdc_cycles * self.cycle_ns
                            current_time += cdc_lat
                            self.cdc_crossings += 1
                            
                            ddr_lat = self.ddr_ic.access(self.core_id, data_addr)
                            current_time += ddr_lat
                            
                            cdc_lat_return = cdc_cycles * self.cycle_ns
                            current_time += cdc_lat_return
                            self.cdc_crossings += 1
            
            # Base cycle
            current_time += self.cycle_ns


class SoCAdvancedSimulator:
    """Simulateur SoC avancé (CORRIGÉ)"""
    
    def __init__(self, config: SoCAdvancedConfig):
        self.config = config
        
        self.cdc_cpu_to_ddr = CDCModule(
            source_freq_mhz=config.cpu_freq_mhz,
            dest_freq_mhz=config.ddr_ic_freq_mhz,
            cdc_latency_cycles=config.cdc_latency_cycles
        )
        
        self.ddr_ic = DDRInterconnect(config)
        
        self.cores = []
        for i in range(config.num_cores):
            core = ProcessorCore(i, config, self.ddr_ic, self.cdc_cpu_to_ddr)
            self.cores.append(core)
        
        self.simulation_duration_ns = 0
    
    def simulate(self, duration_ns: float = 100000):
        """Lance la simulation"""
        self.simulation_duration_ns = duration_ns
        for core in self.cores:
            core.run(duration_ns)
    
    def get_report(self) -> Dict:
        """Génère rapport"""
        # Calcul CORRECT de l'IPC
        total_instructions = sum(c.instructions_executed for c in self.cores)
        total_cycles = sum(c.cycles_executed for c in self.cores)
        
        ipc = (total_instructions / total_cycles) if total_cycles > 0 else 0
        
        # Stats L1
        l1_hits = sum(c.l1_icache.hits + c.l1_dcache.hits for c in self.cores)
        l1_misses = sum(c.l1_icache.misses + c.l1_dcache.misses for c in self.cores)
        
        # Stats L2
        l2_hits_per_core = [c.local_ic.l2_cache.hits for c in self.cores]
        l2_misses_per_core = [c.local_ic.l2_cache.misses for c in self.cores]
        
        ddr_accesses = sum(self.ddr_ic.ddr_accesses_per_core.values())
        ddr_avg_lat = sum(self.ddr_ic.get_avg_latency(i) 
                         for i in range(self.config.num_cores)) / self.config.num_cores if ddr_accesses > 0 else 0
        
        total_cdc = sum(c.cdc_crossings for c in self.cores)
        
        return {
            "config": {
                "num_cores": self.config.num_cores,
                "cpu_freq_mhz": self.config.cpu_freq_mhz,
                "dual_issue": self.config.dual_issue,
                "l1_size_kb": self.config.l1_size_kb,
                "l1_assoc": self.config.l1_assoc,
                "l1_write_policy": self.config.l1_write_policy,
                "l2_size_kb_per_core": self.config.l2_size_kb,
                "l2_assoc": self.config.l2_assoc,
                "l2_write_policy": self.config.l2_write_policy,
            },
            "performance": {
                "total_instructions": total_instructions,
                "total_cycles": total_cycles,
                "ipc": ipc,  # CORRIGÉ!
            },
            "cache": {
                "l1_hit_rate_pct": (l1_hits / (l1_hits + l1_misses) * 100) 
                                   if (l1_hits + l1_misses) > 0 else 0,
                "l1_hits": l1_hits,
                "l1_misses": l1_misses,
                "l2_hits_per_core": l2_hits_per_core,
                "l2_misses_per_core": l2_misses_per_core,
                "l2_hit_rate_per_core": [
                    (h / (h + m) * 100) if (h + m) > 0 else 0
                    for h, m in zip(l2_hits_per_core, l2_misses_per_core)
                ],
            },
            "memory_system": {
                "ddr_accesses": ddr_accesses,
                "ddr_avg_latency_ns": ddr_avg_lat,
                "ddr_multiplexing_enabled": True,
                "ddr_slots": self.config.ddr_ic_slots,
            },
            "clock_domains": {
                "cpu_freq_mhz": self.config.cpu_freq_mhz,
                "cdc_crossings_total": total_cdc,
                "cdc_latency_cycles": self.config.cdc_latency_cycles,
            },
            "peripherals": {
                "timer_accesses_per_core": [c.local_ic.timer.accesses for c in self.cores],
                "rom_accesses_per_core": [c.local_ic.rom.accesses for c in self.cores],
            }
        }
    
    def print_report(self):
        """Affiche rapport formaté"""
        report = self.get_report()
        
        print("\n" + "="*70)
        print("SoC ADVANCED SIMULATOR - PERFORMANCE REPORT (CORRECTED)")
        print("="*70)
        
        print(f"\n📊 CONFIGURATION:")
        print(f"  Cores: {report['config']['num_cores']}")
        print(f"  CPU Frequency: {report['config']['cpu_freq_mhz']} MHz")
        print(f"  Dual-Issue: {'✓ Yes (2 instr/cycle)' if report['config']['dual_issue'] else '✗ No (1 instr/cycle)'}")
        print(f"  L1 Cache: {report['config']['l1_size_kb']} KB (I-cache and D-cache separated)")
        print(f"    - Associativity: {report['config']['l1_assoc']}-way")
        print(f"    - Write Policy: {report['config']['l1_write_policy']} (Write-{'Through' if report['config']['l1_write_policy'] == 'WT' else 'Back'})")
        print(f"  L2 Cache: {report['config']['l2_size_kb']} KB per core (PRIVATIZED)")
        print(f"    - Associativity: {report['config']['l2_assoc']}-way")
        print(f"    - Write Policy: {report['config']['l2_write_policy']}")
        
        print(f"\n⚡ PERFORMANCE:")
        print(f"  Total Instructions: {report['performance']['total_instructions']:,}")
        print(f"  Total Cycles: {report['performance']['total_cycles']:,}")
        print(f"  IPC (Instructions Per Cycle): {report['performance']['ipc']:.4f}")
        
        print(f"\n💾 CACHE HIERARCHY:")
        print(f"  L1 Hit Rate: {report['cache']['l1_hit_rate_pct']:.1f}%")
        print(f"    - Hits: {report['cache']['l1_hits']}")
        print(f"    - Misses: {report['cache']['l1_misses']}")
        print(f"  L2 (Privatized by core):")
        for i in range(self.config.num_cores):
            hr = report['cache']['l2_hit_rate_per_core'][i]
            print(f"    Core {i}: {hr:.1f}% hit rate ({report['cache']['l2_hits_per_core'][i]} hits, "
                  f"{report['cache']['l2_misses_per_core'][i]} misses)")
        
        print(f"\n🗄️  MEMORY SUBSYSTEM:")
        print(f"  DDR Accesses: {report['memory_system']['ddr_accesses']}")
        print(f"  DDR Avg Latency: {report['memory_system']['ddr_avg_latency_ns']:.1f} ns")
        print(f"  DDR Multiplexing: Enabled")
        print(f"  Time Slots: {report['memory_system']['ddr_slots']}")
        
        print(f"\n🔄 CLOCK DOMAINS:")
        print(f"  CPU Domain: {report['clock_domains']['cpu_freq_mhz']} MHz")
        print(f"  CDC Crossings: {report['clock_domains']['cdc_crossings_total']}")
        print(f"  CDC Latency: {report['clock_domains']['cdc_latency_cycles']} cycles (~{report['clock_domains']['cdc_latency_cycles'] * 1000.0 / self.config.cpu_freq_mhz:.1f} ns @ {self.config.cpu_freq_mhz} MHz)")
        
        print(f"\n📍 LOCAL PERIPHERALS:")
        for i in range(self.config.num_cores):
            timer_acc = report['peripherals']['timer_accesses_per_core'][i]
            rom_acc = report['peripherals']['rom_accesses_per_core'][i]
            print(f"  Core {i}: Timer={timer_acc} accesses, ROM={rom_acc} accesses")
        
        print("\n" + "="*70)


if __name__ == "__main__":
    # Configuration CORRIGÉE
    config = SoCAdvancedConfig(
        num_cores=4,
        cpu_freq_mhz=900,
        dual_issue=True,               # 2 instr/cycle
        l1_size_kb=32,
        l1_assoc=4,                    # 4-way
        l1_write_policy="WT",          # Write-Through
        l2_size_kb=256,
        l2_assoc=8,                    # 8-way
        l2_write_policy="WT",
        local_ic_freq_mhz=300,
        ddr_ic_freq_mhz=300,
        ddr4_freq_mhz=800,
        cdc_latency_cycles=10,
    )
    
    print("🚀 Advanced SoC Simulator - Starting...\n")
    print("Features:")
    print("  ✓ Dual-issue (2 instructions/cycle)")
    print("  ✓ L1 caches séparés (I-cache et D-cache)")
    print("  ✓ Write Policy configurable (WT/CB)")
    print("  ✓ Associativité configurable (2-16 ways)")
    print("  ✓ L2 cache privatisé par cœur")
    print("  ✓ Interconnect local (L1-L2 + Timer/ROM)")
    print("  ✓ DDR multiplexé avec time slots")
    print("  ✓ Multiple clock domains (CPU/IC/DDR)")
    print("  ✓ CDC latency penalty")
    print("  ✓ IPC calculation CORRECTED")
    
    soc = SoCAdvancedSimulator(config)
    soc.simulate(duration_ns=100000)
    soc.print_report()
