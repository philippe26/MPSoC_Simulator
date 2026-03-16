#!/usr/bin/env python3

"""
Academic Microarchitecture Simulator
Simplified OoO CPU inspired by gem5 style models
"""

from dataclasses import dataclass
from collections import deque, defaultdict
import random


# =========================================================
# CONFIGURATION
# =========================================================

@dataclass
class CPUConfig:

    freq_mhz: int = 1000

    fetch_width: int = 4
    issue_width: int = 4
    commit_width: int = 4

    rob_size: int = 64
    iq_size: int = 32

    l1_latency: int = 3
    l2_latency: int = 12
    ddr_latency: int = 80

    branch_mispredict_penalty: int = 10


# =========================================================
# INSTRUCTION MODEL
# =========================================================

class Instruction:

    def __init__(self, pc):

        self.pc = pc
        self.is_load = random.random() < 0.2
        self.is_store = random.random() < 0.1
        self.is_branch = random.random() < 0.15

        self.executed = False
        self.ready = False
        self.done_cycle = None


# =========================================================
# BRANCH PREDICTOR
# =========================================================

class BranchPredictor:

    def __init__(self):

        self.table = defaultdict(lambda: 2)

    def predict(self, pc):

        return self.table[pc] >= 2

    def update(self, pc, taken):

        val = self.table[pc]

        if taken:
            val = min(3, val + 1)
        else:
            val = max(0, val - 1)

        self.table[pc] = val


# =========================================================
# CACHE
# =========================================================

class Cache:

    def __init__(self, latency, size=1024):

        self.latency = latency
        self.size = size

        self.storage = {}
        self.access_counter = 0

        self.hits = 0
        self.misses = 0

    def access(self, addr):

        self.access_counter += 1

        if addr in self.storage:

            self.hits += 1
            self.storage[addr] = self.access_counter

            return True, self.latency

        self.misses += 1

        if len(self.storage) >= self.size:

            lru = min(self.storage, key=self.storage.get)
            del self.storage[lru]

        self.storage[addr] = self.access_counter

        return False, self.latency


# =========================================================
# MEMORY SYSTEM
# =========================================================

class MemorySystem:

    def __init__(self, config: CPUConfig):

        self.l1 = Cache(config.l1_latency, 256)
        self.l2 = Cache(config.l2_latency, 1024)

        self.ddr_latency = config.ddr_latency

    def access(self, addr):

        hit, lat = self.l1.access(addr)

        if hit:
            return lat

        hit, lat2 = self.l2.access(addr)

        if hit:
            return lat + lat2

        return lat + lat2 + self.ddr_latency


# =========================================================
# REORDER BUFFER
# =========================================================

class ROBEntry:

    def __init__(self, instr):

        self.instr = instr
        self.ready = False


class ReorderBuffer:

    def __init__(self, size):

        self.size = size
        self.entries = deque()

    def can_allocate(self):

        return len(self.entries) < self.size

    def allocate(self, instr):

        entry = ROBEntry(instr)
        self.entries.append(entry)
        return entry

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

    def can_allocate(self):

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
# CPU CORE
# =========================================================

class CPUCore:

    def __init__(self, config: CPUConfig):

        self.config = config

        self.pc = 0
        self.cycle = 0

        self.branch_predictor = BranchPredictor()

        self.rob = ReorderBuffer(config.rob_size)
        self.iq = IssueQueue(config.iq_size)

        self.memory = MemorySystem(config)

        self.inflight_exec = []

        self.instructions = 0

        self.stalls = 0

    # -----------------------------------------------------

    def fetch(self):

        fetched = []

        for _ in range(self.config.fetch_width):

            instr = Instruction(self.pc)
            self.pc += 4

            fetched.append(instr)

        return fetched

    # -----------------------------------------------------

    def decode_rename(self, instrs):

        for instr in instrs:

            if not self.rob.can_allocate():
                self.stalls += 1
                return

            if not self.iq.can_allocate():
                self.stalls += 1
                return

            self.rob.allocate(instr)
            self.iq.insert(instr)

    # -----------------------------------------------------

    def issue(self):

        issued = self.iq.issue(self.config.issue_width)

        for instr in issued:

            latency = 1

            if instr.is_load or instr.is_store:

                addr = instr.pc * 64
                latency = self.memory.access(addr)

            done_cycle = self.cycle + latency

            self.inflight_exec.append((done_cycle, instr))

    # -----------------------------------------------------

    def execute_complete(self):

        for done, instr in list(self.inflight_exec):

            if done <= self.cycle:

                instr.executed = True
                instr.ready = True

                for entry in self.rob.entries:
                    if entry.instr == instr:
                        entry.ready = True
                        break

                self.inflight_exec.remove((done, instr))

    # -----------------------------------------------------

    def commit(self):

        committed = self.rob.commit(self.config.commit_width)

        self.instructions += committed

    # -----------------------------------------------------

    def step(self):

        self.execute_complete()

        self.commit()

        self.issue()

        fetched = self.fetch()

        self.decode_rename(fetched)

        self.cycle += 1

    # -----------------------------------------------------

    def run(self, cycles):

        for _ in range(cycles):

            self.step()

    # -----------------------------------------------------

    def report(self):

        ipc = self.instructions / self.cycle

        print("\n=== CPU REPORT ===")

        print("Cycles:", self.cycle)
        print("Instructions:", self.instructions)
        print("IPC:", round(ipc, 3))
        print("Stalls:", self.stalls)


# =========================================================
# MAIN
# =========================================================

def main():

    config = CPUConfig()

    cpu = CPUCore(config)

    cpu.run(10000)

    cpu.report()


if __name__ == "__main__":

    main()