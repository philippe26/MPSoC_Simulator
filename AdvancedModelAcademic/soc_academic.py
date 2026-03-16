#!/usr/bin/env python3

from dataclasses import dataclass
from collections import deque, defaultdict
import random

# =========================================================
# CONFIG
# =========================================================

@dataclass
class SoCConfig:

    num_cores: int = 4

    cpu_freq_mhz: int = 900
    local_ic_freq_mhz: int = 300
    ddr_ic_freq_mhz: int = 300

    cdc_latency_cycles: int = 10

    ddr_slots: int = 8

    # OoO core
    fetch_width: int = 4
    issue_width: int = 4
    commit_width: int = 4

    rob_size: int = 96
    iq_size: int = 48

    arch_regs: int = 32
    phys_regs: int = 128

    # caches
    l1_size: int = 32
    l2_size: int = 512

    l1_latency: int = 3
    l2_latency: int = 15

    ddr_latency: int = 80


# =========================================================
# CACHE
# =========================================================

class Cache:

    def __init__(self, size, latency):

        self.size = size
        self.latency = latency

        self.data = {}
        self.time = 0

    def access(self, addr):

        self.time += 1

        if addr in self.data:

            self.data[addr] = self.time
            return True, self.latency

        if len(self.data) >= self.size:

            lru = min(self.data, key=self.data.get)
            del self.data[lru]

        self.data[addr] = self.time

        return False, self.latency


# =========================================================
# CDC
# =========================================================

class CDC:

    def __init__(self, config):

        self.lat_cycles = config.cdc_latency_cycles
        self.cpu_freq = config.cpu_freq_mhz

    def latency_ns(self):

        cycle = 1000 / self.cpu_freq
        return self.lat_cycles * cycle


# =========================================================
# DDR INTERCONNECT WITH SLOTS
# =========================================================

class DDRInterconnect:

    def __init__(self, config):

        self.slots = config.ddr_slots
        self.ddr_latency = config.ddr_latency

        self.transaction = 0
        self.accesses = 0

    def schedule(self, core):

        current_slot = self.transaction % self.slots
        assigned = core % self.slots

        if current_slot == assigned:
            wait = 0
        elif assigned > current_slot:
            wait = assigned - current_slot
        else:
            wait = self.slots - current_slot + assigned

        self.transaction += 1

        return wait

    def access(self, core, addr):

        wait = self.schedule(core)

        self.accesses += 1

        return wait * 10 + self.ddr_latency


# =========================================================
# LOCAL INTERCONNECT
# =========================================================

class LocalInterconnect:

    def __init__(self, config):

        self.latency = 5

    def access(self):

        return self.latency


# =========================================================
# MEMORY SYSTEM
# =========================================================

class MemoryHierarchy:

    def __init__(self, config, core_id, ddr, cdc):

        self.l1 = Cache(config.l1_size, config.l1_latency)
        self.l2 = Cache(config.l2_size, config.l2_latency)

        self.core_id = core_id

        self.local_ic = LocalInterconnect(config)

        self.ddr = ddr
        self.cdc = cdc

    def access(self, addr):

        hit, lat = self.l1.access(addr)

        if hit:
            return lat

        lat += self.local_ic.access()

        hit, lat2 = self.l2.access(addr)

        if hit:
            return lat + lat2

        lat += lat2

        lat += self.cdc.latency_ns()

        lat += self.ddr.access(self.core_id, addr)

        lat += self.cdc.latency_ns()

        return lat


# =========================================================
# INSTRUCTION
# =========================================================

class Instruction:

    def __init__(self, pc):

        self.pc = pc

        self.is_load = random.random() < 0.2
        self.is_store = random.random() < 0.1

        self.ready = False


# =========================================================
# ROB
# =========================================================

class ROBEntry:

    def __init__(self, instr):

        self.instr = instr
        self.ready = False


class ROB:

    def __init__(self, size):

        self.entries = deque()
        self.size = size

    def can_alloc(self):

        return len(self.entries) < self.size

    def alloc(self, entry):

        self.entries.append(entry)

    def commit(self, width):

        committed = 0

        while self.entries and committed < width:

            if not self.entries[0].ready:
                break

            self.entries.popleft()
            committed += 1

        return committed


# =========================================================
# ISSUE QUEUE
# =========================================================

class IssueQueue:

    def __init__(self, size):

        self.size = size
        self.entries = []

    def can_alloc(self):

        return len(self.entries) < self.size

    def insert(self, instr):

        self.entries.append(instr)

    def issue(self, width):

        issued = []

        for instr in list(self.entries):

            if len(issued) >= width:
                break

            issued.append(instr)
            self.entries.remove(instr)

        return issued


# =========================================================
# OOO CORE
# =========================================================

class OoOCore:

    def __init__(self, core_id, config, mem):

        self.id = core_id
        self.config = config
        self.mem = mem

        self.pc = core_id * 0x10000

        self.rob = ROB(config.rob_size)
        self.iq = IssueQueue(config.iq_size)

        self.executing = []

        self.cycle = 0
        self.instructions = 0

    def fetch(self):

        instrs = []

        for _ in range(self.config.fetch_width):

            instr = Instruction(self.pc)
            self.pc += 4

            instrs.append(instr)

        return instrs

    def rename(self, instrs):

        for instr in instrs:

            if not self.rob.can_alloc():
                return

            if not self.iq.can_alloc():
                return

            self.rob.alloc(ROBEntry(instr))

            self.iq.insert(instr)

    def issue(self):

        issued = self.iq.issue(self.config.issue_width)

        for instr in issued:

            latency = 1

            if instr.is_load or instr.is_store:

                addr = instr.pc * 64
                latency = self.mem.access(addr)

            done = self.cycle + latency

            self.executing.append((done, instr))

    def complete(self):

        for done, instr in list(self.executing):

            if done <= self.cycle:

                for e in self.rob.entries:

                    if e.instr == instr:
                        e.ready = True

                self.executing.remove((done, instr))

    def commit(self):

        c = self.rob.commit(self.config.commit_width)

        self.instructions += c

    def step(self):

        self.complete()

        self.commit()

        self.issue()

        instrs = self.fetch()

        self.rename(instrs)

        self.cycle += 1


# =========================================================
# SOC
# =========================================================

class SoC:

    def __init__(self, config):

        self.ddr = DDRInterconnect(config)

        self.cdc = CDC(config)

        self.memories = [
            MemoryHierarchy(config, i, self.ddr, self.cdc)
            for i in range(config.num_cores)
        ]

        self.cores = [
            OoOCore(i, config, self.memories[i])
            for i in range(config.num_cores)
        ]

    def run(self, cycles):

        for _ in range(cycles):

            for c in self.cores:

                c.step()

    def report(self):

        print("\n===== SoC REPORT =====")

        total_instr = 0
        total_cycles = 0

        for c in self.cores:

            ipc = c.instructions / c.cycle

            print(f"\nCore {c.id}")
            print("cycles:", c.cycle)
            print("instructions:", c.instructions)
            print("IPC:", round(ipc,3))

            total_instr += c.instructions
            total_cycles += c.cycle

        print("\nDDR accesses:", self.ddr.accesses)
        print("Global IPC:", round(total_instr/total_cycles,3))


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    config = SoCConfig()

    soc = SoC(config)

    soc.run(20000)

    soc.report()