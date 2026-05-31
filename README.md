# RL for Logic Design Synthesis

> A reinforcement learning framework for optimizing digital circuit designs represented as **And-Inverter Graphs (AIGs)**, with a full pipeline from Verilog RTL to graph-based circuit representations.

---

## Table of Contents

- [Overview](#overview)
- [Background](#background)
- [Project Structure](#project-structure)
- [Pipeline](#pipeline)
- [Action Space](#action-space)
- [Test Circuits](#test-circuits)
- [Installation](#installation)
- [Usage](#usage)
- [Output](#output)
- [References](#references)

---

## Overview

This project implements a **Reinforcement Learning (RL) environment for Electronic Design Automation (EDA)**, specifically targeting the logic synthesis optimization problem. Given a combinational circuit described in Verilog, the system:

1. Converts it to an **And-Inverter Graph (AIG)** — a canonical graph representation of Boolean logic.
2. Represents the AIG as a **NetworkX directed graph** for use in RL environments.
3. Defines a structured **action space** of 7 classical logic optimization transformations.
4. Allows an RL agent to apply sequences of these transformations to minimize circuit area (AND gate count) or depth (critical path length).

This is inspired by prior work such as [DRiLLS](https://github.com/scale-lab/DRiLLS) (Deep RL for Logic Synthesis).

---

## Background

### And-Inverter Graphs (AIGs)

An AIG is a directed acyclic graph (DAG) where:
- **AND nodes** represent 2-input AND gates.
- **Inverter edges** represent logical negation.
- **Primary inputs/outputs** are the circuit's external signals.

AIGs are the standard internal representation used by logic synthesis tools (e.g., ABC, Yosys) because they are simple, canonical, and easy to manipulate algorithmically.

### The Optimization Problem

Given an initial AIG with `N` AND gates and depth `D`, the goal is to find a sequence of transformation actions that minimizes a cost function — typically:

```
cost = α × (AND gate count) + β × (circuit depth)
```

The search space is enormous (exponential in the number of transformations), making it a natural fit for RL-based exploration.

---

## Project Structure

```
rl_for_design_synthesis/
├── rl_codes/
│   ├── actions.py          # RL action space: 7 AIG optimization transformations
│   └── ver2graph.py        # Verilog → AIG → AAG → NetworkX graph converter
│
├── test_cases/             # Input Verilog (.v) circuit designs (20 circuits)
├── test_cases_aig/         # Pre-converted AIG (.aig) and AAG (.aag) files
│
├── output/
│   ├── aig/                # Binary AIG files produced by Yosys
│   ├── aag/                # ASCII AAG files (human-readable AIG format)
│   ├── graphs/             # PNG visualizations of each circuit's AIG graph
│   └── all_graphs.pkl      # Serialized NetworkX graphs (all circuits, one file)
│
├── DRiLLS/                 # Placeholder / reference for the DRiLLS framework
└── abc/                    # Placeholder for the ABC logic synthesis tool
```

---

## Pipeline

```
Verilog (.v)
     │
     ▼  [Yosys: proc; opt; memory; fsm; techmap; abc -g AND]
Binary AIG (.aig)
     │
     ▼  [ABC: read → write_aag]   (or Yosys write_aiger -ascii, as fallback)
ASCII AAG (.aag)
     │
     ▼  [ver2graph.py: parse_aag()]
NetworkX DiGraph
     │
     ▼  [actions.py: ActionDispatcher.apply_action()]
Optimized AIG (DiGraph)
```

### Step 1 — Verilog to AIG (Yosys)
`VerilogToAIGConverter.verilog_to_aig()` runs a Yosys synthesis script that maps the design to AND gates only (`abc -g AND`), producing a binary `.aig` file.

### Step 2 — AIG to AAG (ABC)
`VerilogToAIGConverter.aig_to_aag()` uses the ABC tool to convert the binary AIG to the ASCII **AIGER** format (`.aag`), which is easier to parse. If ABC is not available, Yosys writes the AAG directly.

### Step 3 — AAG to NetworkX Graph
`VerilogToAIGConverter.parse_aag()` parses the AIGER header and constructs a `nx.DiGraph` with typed nodes:
- `type='input'` — primary inputs
- `type='output'` — primary outputs
- `type='and'` — AND gates
- `type='latch'` — latches (for sequential circuits)

All graphs are serialized to `output/all_graphs.pkl` for use in training.

### Step 4 — Optimization (RL Actions)
The `ActionDispatcher` applies transformations to each graph. The RL agent selects actions from the `Action` enum and the environment returns a new graph state with an updated reward signal.

---

## Action Space

The RL action space consists of 7 classical AIG optimization techniques, implemented in `rl_codes/actions.py`:

| # | Action | Description |
|---|--------|-------------|
| 0 | `REWRITE` | Local rewriting using pattern matching (e.g., AND(x,x)→x, eliminates inverter chains) |
| 1 | `REFACTOR` | Algebraic factorization — extracts common divisors to share logic |
| 2 | `BALANCE` | Tree balancing to reduce circuit depth (critical path length) |
| 3 | `RESUB` | Resubstitution — replaces a node's logic with an existing intermediate signal |
| 4 | `REWRITE_Z` | Zero-cost rewrite — applies `REWRITE` only when gate count does not increase |
| 5 | `FRAIG` | Functionally Reduced AIG — merges nodes proven equivalent by simulation |
| 6 | `STRASH` | Structural hashing — eliminates structurally duplicate AND nodes |

Each action can be applied network-wide or targeted at a specific node. The `ActionDispatcher` supports two backends:
- **Manual (NetworkX-based)** — pure Python, no external dependencies.
- **ABC-based** — delegates to the ABC synthesis tool via subprocess for higher accuracy.

---

## Test Circuits

The `test_cases/` directory contains 20 combinational Verilog designs of varying complexity:

| Circuit | Description |
|---------|-------------|
| `and2`, `or2`, `nor2`, `nand2`, `xor2` | Basic 2-input logic gates |
| `and3`, `or3`, `xor3` | 3-input logic gates |
| `andor4` | 4-input AND-OR compound gate |
| `half_adder`, `full_adder` | Arithmetic adder circuits |
| `adder2`, `mult2` | 2-bit adder and multiplier |
| `cmp2` | 2-bit comparator |
| `enc4to2` | 4-to-2 priority encoder |
| `dec2to4` | 2-to-4 decoder |
| `mux4` | 4-input multiplexer |
| `parity3` | 3-bit parity generator |
| `arbiter2` | 2-way arbiter |
| `shifter2` | 2-bit shifter |

Pre-converted AIG/AAG files for all 20 circuits are available in `test_cases_aig/`.

---

## Installation

### Prerequisites

| Tool | Purpose | Install |
|------|---------|---------|
| Python ≥ 3.8 | Core runtime | — |
| [Yosys](https://github.com/YosysHQ/yosys) | Verilog → AIG synthesis | `sudo apt install yosys` |
| [ABC](https://github.com/berkeley-abc/abc) | AIG → AAG conversion & optimization | Build from source or `sudo apt install abc` |

### Python Dependencies

```bash
pip install networkx numpy matplotlib
```

---

## Usage

### 1. Convert Verilog to Graphs

Run the converter on all Verilog test cases:

```bash
python rl_codes/ver2graph.py
```

This processes all `.v` files in the configured `input_dir`, converting each through the full pipeline and saving:
- Binary `.aig` files to `output/aig/`
- ASCII `.aag` files to `output/aag/`
- Graph visualizations (PNG) to `output/graphs/`
- All graphs serialized to `output/all_graphs.pkl`

> **Note:** Edit the `input_dir` and `output_dir` paths at the bottom of `ver2graph.py` to match your environment.

### 2. Apply Optimization Actions

Analyze a specific design by applying all 7 actions:

```bash
# Analyze all designs
python rl_codes/actions.py --graph_file output/all_graphs.pkl

# Analyze a specific design
python rl_codes/actions.py --graph_file output/all_graphs.pkl --design full_adder

# Use ABC backend (if installed)
python rl_codes/actions.py --graph_file output/all_graphs.pkl --use_abc
```

### 3. Programmatic API

```python
import pickle
from rl_codes.actions import Action, ActionDispatcher

# Load pre-built graphs
with open('output/all_graphs.pkl', 'rb') as f:
    graphs = pickle.load(f)

G = graphs['full_adder']

# Initialize dispatcher (manual or ABC-based)
dispatcher = ActionDispatcher(use_abc=False)

# Apply a single action
G_optimized = dispatcher.apply_action(G, Action.REWRITE)

# Inspect result
and_gates_before = sum(1 for n in G.nodes if G.nodes[n].get('type') == 'and')
and_gates_after  = sum(1 for n in G_optimized.nodes if G_optimized.nodes[n].get('type') == 'and')
print(f"AND gates: {and_gates_before} → {and_gates_after}")
```

---

## Output

After running the converter, `output/graphs/` contains AIG visualizations for all 20 circuits. Node colors:

| Color | Node Type |
|-------|-----------|
| 🔵 Light Blue | Primary Input |
| 🟢 Light Green | Primary Output |
| 🔴 Light Coral | AND Gate |
| 🟡 Light Yellow | Latch |

The `analyze_design()` function in `actions.py` prints a summary table for each action:

```
============================================================
Analyzing design: full_adder
============================================================

Original Design:
  Total nodes: 12
  Total edges: 15
  AND gates:   5

Action          Nodes    Edges    AND Gates  Reduction
------------------------------------------------------------
REWRITE         10       13       3           40.0%
REFACTOR        11       14       4           20.0%
...

✓ Best action: REWRITE (40.0% reduction in AND gates)
```

---

## References

- **DRiLLS**: [Deep Reinforcement Learning for Logic Synthesis Optimizations](https://github.com/scale-lab/DRiLLS), Hosny et al., ICCAD 2020.
- **ABC**: [Berkeley Logic Synthesis and Verification Tools](https://github.com/berkeley-abc/abc), UC Berkeley.
- **AIGER Format**: [AIGER 1.9 Format and Tool Set](https://fmv.jku.at/aiger/), A. Biere.
- **Yosys**: [Open Synthesis Suite](https://github.com/YosysHQ/yosys), C. Wolf.
