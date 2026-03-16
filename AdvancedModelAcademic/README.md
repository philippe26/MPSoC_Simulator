
# Improved version of Advanced Edition

## Changes 
✔ MSHR (miss status holding registers)
✔ DDR banks (8 banks)
✔ bus arbitration
✔ writeback modeling
✔ cache refill latency
✔ non-blocking caches

## architecture 

Core
 ├─ L1I
 ├─ L1D
 │
 └─ Miss Queue (MSHR)
      │
      ▼
  Local Interconnect
      │
      ▼
   L2 private
      │
      ▼
   NoC / Bus Arbiter
      │
      ▼
   DDR Controller
      ├─ Bank0
      ├─ Bank1
      ├─ Bank2
      └─ Bank7

This version improves the risc5 core as follow

                 +------------------+
                 |  Branch Predictor|
                 +---------+--------+
                           |
                           v
+---------+     +----------+-----------+
| Fetch   | --> | Decode / Rename      |
+---------+     +----------+-----------+
                           |
                           v
                     +-----+------+
                     | Issue Queue|
                     +-----+------+
                           |
              +------------+-----------+
              |                        |
              v                        v
         +----+-----+            +-----+----+
         |  ALU     |            |  LSU     |
         +----+-----+            +-----+----+
              |                        |
              +-----------+------------+
                          v
                    +-----+-----+
                    |  ROB      |
                    +-----+-----+
                          |
                          v
                        Commit
                          |
                          v
                Memory System
            L1 → L2 → Shared L3 → DDR