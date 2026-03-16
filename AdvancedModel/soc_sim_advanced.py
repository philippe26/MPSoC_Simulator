#!/usr/bin/env python3

from dataclasses import dataclass
from enum import Enum
from collections import defaultdict
from typing import Dict, Tuple


class WritePolicy(Enum):
    WT = "write_through"
    CB = "copy_back"


class TransactionType(Enum):
    READ = "read"
    WRITE = "write"
    FETCH = "fetch"
    LOCAL_PERIPH = "local_periph"


@dataclass
class SoCAdvancedConfig:
    num_cores: int = 4
    cpu_freq_mhz: int = 900
    dual_issue: bool = True

    l1_size_kb: int = 32
    l1_line_size: int = 64
    l1_assoc: int = 4
    l1_write_policy: str = "WT"

    l2_size_kb: int = 256
    l2_line_size: int = 64
    l2_assoc: int = 8
    l2_write_policy: str = "WT"

    local_ic_freq_mhz: int = 300
    local_ic_latency_ns: float = 5.0

    ddr_ic_freq_mhz: int = 300
    ddr_ic_slots: int = 4

    ddr4_freq_mhz: int = 800
    ddr4_tRCD_ns: float = 13.75
    ddr4_tRP_ns: float = 13.75
    ddr4_tRAS_ns: float = 35.0

    cdc_latency_cycles: int = 10


# =========================================================
# CACHE
# =========================================================

class CacheModel:

    def __init__(self, name, size_kb, line_size, assoc, latency_ns, write_policy="WT"):

        self.name = name
        self.size_kb = size_kb
        self.line_size = line_size
        self.assoc = max(2, min(16, assoc))
        self.latency_ns = latency_ns
        self.write_policy = write_policy

        self.num_lines = max(1, (size_kb * 1024) // line_size)
        self.num_sets = max(1, self.num_lines // self.assoc)

        self.cache = {}
        self.lru = defaultdict(int)
        self.dirty = {}

        self.hits = 0
        self.misses = 0
        self.access_counter = 0

    def get_set(self, addr):
        return (addr // self.line_size) % self.num_sets

    def get_tag(self, addr):
        return (addr // self.line_size) // self.num_sets

    def access(self, addr, is_write=False):

        tag = self.get_tag(addr)
        set_idx = self.get_set(addr)
        key = (set_idx, tag)

        self.access_counter += 1

        if key in self.cache:

            self.hits += 1
            self.lru[key] = self.access_counter

            if is_write and self.write_policy == "CB":
                self.dirty[key] = True

            return True, self.latency_ns

        self.misses += 1

        set_keys = [(k, self.lru.get(k, 0)) for k in self.cache if k[0] == set_idx]

        if len(set_keys) >= self.assoc:

            lru_key = min(set_keys, key=lambda x: x[1])[0]

            del self.cache[lru_key]
            self.dirty.pop(lru_key, None)

        self.cache[key] = True
        self.lru[key] = self.access_counter

        if is_write and self.write_policy == "CB":
            self.dirty[key] = True

        return False, self.latency_ns


# =========================================================
# CDC
# =========================================================

class CDCModule:

    def __init__(self, source_freq, dest_freq, latency_cycles):

        self.source = source_freq
        self.dest = dest_freq
        self.latency_cycles = latency_cycles
        self.crossings = 0

    def get_latency_ns(self, cpu_freq):

        self.crossings += 1
        cycle_ns = 1000 / cpu_freq
        return cycle_ns * self.latency_cycles


# =========================================================
# DDR INTERCONNECT
# =========================================================

class DDRInterconnect:

    def __init__(self, config: SoCAdvancedConfig):

        self.config = config
        self.slots = config.ddr_ic_slots
        self.cycle = 0

        self.accesses = defaultdict(int)
        self.latencies = defaultdict(float)

    def schedule(self, core):

        current_slot = self.cycle % self.slots
        assigned = core % self.slots

        if current_slot == assigned:
            wait = 0
        elif assigned > current_slot:
            wait = assigned - current_slot
        else:
            wait = self.slots - current_slot + assigned

        self.cycle += 1
        return wait

    def access(self, core, addr):

        wait_slots = self.schedule(core)

        ddr_latency = (
            self.config.ddr4_tRCD_ns
            + self.config.ddr4_tRAS_ns
            + self.config.ddr4_tRP_ns
        )

        total = wait_slots * 10 + ddr_latency

        self.accesses[core] += 1
        self.latencies[core] += total

        return total


# =========================================================
# LOCAL IC
# =========================================================

class LocalInterconnect:

    def __init__(self, config, core):

        self.config = config
        self.core = core

        self.l2 = CacheModel(
            f"L2_{core}",
            config.l2_size_kb,
            config.l2_line_size,
            config.l2_assoc,
            15,
            config.l2_write_policy,
        )

        self.timer_access = 0
        self.rom_access = 0

    def is_local(self, addr):

        return 0x80000000 <= addr <= 0x8000FFFF

    def access(self, addr, write=False):

        if self.is_local(addr):

            offset = addr - 0x80000000

            if offset < 0x8000:
                self.timer_access += 1
                return True, 3, True

            else:
                self.rom_access += 1
                return True, 10, True

        hit, lat = self.l2.access(addr, write)
        return hit, lat, False


# =========================================================
# CORE
# =========================================================

class ProcessorCore:

    def __init__(self, core_id, config, ddr, cdc):

        self.id = core_id
        self.config = config
        self.ddr = ddr
        self.cdc = cdc

        self.cycle_ns = 1000 / config.cpu_freq_mhz

        self.l1i = CacheModel(
            f"L1I_{core_id}",
            config.l1_size_kb,
            config.l1_line_size,
            config.l1_assoc,
            2,
            config.l1_write_policy,
        )

        self.l1d = CacheModel(
            f"L1D_{core_id}",
            config.l1_size_kb,
            config.l1_line_size,
            config.l1_assoc,
            3,
            config.l1_write_policy,
        )

        self.local = LocalInterconnect(config, core_id)

        self.instructions = 0
        self.cycles = 0

    def run(self, duration_ns):

        max_cycles = int(duration_ns / self.cycle_ns)

        for c in range(max_cycles):

            self.cycles += 1

            instr = 2 if self.config.dual_issue else 1
            self.instructions += instr

            fetch_addr = (c * 4) % 65536
            self.l1i.access(fetch_addr)

            if c % 2 == 0:

                addr = 0x80000000 + (c * 64) % 0x100000

                hit, _ = self.l1d.access(addr)

                if not hit:

                    l2_hit, _, periph = self.local.access(addr)

                    if not l2_hit and not periph:

                        self.cdc.get_latency_ns(self.config.cpu_freq_mhz)
                        self.ddr.access(self.id, addr)
                        self.cdc.get_latency_ns(self.config.cpu_freq_mhz)


# =========================================================
# SOC
# =========================================================

class SoCAdvancedSimulator:

    def __init__(self, config):

        self.config = config

        self.ddr = DDRInterconnect(config)

        self.cdc = CDCModule(
            config.cpu_freq_mhz,
            config.ddr_ic_freq_mhz,
            config.cdc_latency_cycles,
        )

        self.cores = [
            ProcessorCore(i, config, self.ddr, self.cdc)
            for i in range(config.num_cores)
        ]

    def simulate(self, duration_ns):

        for c in self.cores:
            c.run(duration_ns)

    def report(self):

        total_instr = sum(c.instructions for c in self.cores)
        total_cycles = sum(c.cycles for c in self.cores)

        ipc = total_instr / (total_cycles / self.config.num_cores)

        print("\n=== REPORT ===")

        print("Instructions:", total_instr)
        print("Cycles:", total_cycles)
        print("IPC:", round(ipc, 3))

        ddr = sum(self.ddr.accesses.values())

        print("DDR accesses:", ddr)


# =========================================================

if __name__ == "__main__":

    config = SoCAdvancedConfig()

    soc = SoCAdvancedSimulator(config)

    soc.simulate(100000)

    soc.report()