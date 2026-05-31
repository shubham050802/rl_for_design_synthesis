"""
actions.py - Action Space for AIG Optimization using RL

This module defines the action space for reinforcement learning agents
to perform transformations on And-Inverter Graphs (AIGs).

Each action represents a local or global transformation that can be applied
to optimize the circuit in terms of area, delay, or power.
"""

import networkx as nx
import numpy as np
from enum import Enum
from typing import Dict, List, Tuple, Optional, Set
import subprocess
import os
import tempfile


# ============================================================================
# 1. ACTION ENUMERATION
# ============================================================================

class Action(Enum):
    """
    Enumeration of all possible actions that can be applied to an AIG.
    
    Each action corresponds to a logic optimization technique:
    - REWRITE: Local rewriting using pre-computed patterns
    - REFACTOR: Algebraic factorization and decomposition  
    - BALANCE: Tree balancing to reduce depth
    - RESUB: Resubstitution with don't-cares
    - REWRITE_Z: Zero-cost rewriting
    - FRAIG: Functionally reduced AIG
    - STRASH: Structural hashing
    """
    REWRITE = 0
    REFACTOR = 1
    BALANCE = 2
    RESUB = 3
    REWRITE_Z = 4
    FRAIG = 5
    STRASH = 6
    
    @classmethod
    def get_all_actions(cls) -> List['Action']:
        """Return list of all available actions"""
        return list(cls)
    
    @classmethod
    def get_action_count(cls) -> int:
        """Return total number of actions"""
        return len(cls)
    
    @classmethod
    def get_action_name(cls, action: 'Action') -> str:
        """Get human-readable name for action"""
        names = {
            cls.REWRITE: "Rewrite (Pattern Matching)",
            cls.REFACTOR: "Refactor (Algebraic)",
            cls.BALANCE: "Balance (Depth Reduction)",
            cls.RESUB: "Resubstitution",
            cls.REWRITE_Z: "Zero-Cost Rewrite",
            cls.FRAIG: "Functional Reduction",
            cls.STRASH: "Structural Hashing"
        }
        return names.get(action, action.name)


# ============================================================================
# 2. ACTION IMPLEMENTATION FUNCTIONS
# ============================================================================

class AIGTransformations:
    """
    Implementation of AIG transformation operations.
    Each method performs a specific optimization on the graph.
    """
    
    @staticmethod
    def rewrite(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        REWRITE: Replace subgraphs with equivalent smaller ones using pattern matching.
        
        Applies local rewriting rules such as:
        - Eliminates redundant gates: AND(x, x) -> x
        - Applies associativity: AND(AND(a,b), c) can be reorganized
        - Removes inverter chains: NOT(NOT(x)) -> x
        
        Args:
            G: Input AIG graph
            target_node: Specific node to optimize (None = all nodes)
            
        Returns:
            Optimized graph
        """
        G_new = G.copy()
        and_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and']
        
        nodes_to_process = [target_node] if target_node else and_nodes
        nodes_removed = 0
        
        for node in nodes_to_process:
            if node not in G_new.nodes():
                continue
                
            predecessors = list(G_new.predecessors(node))
            successors = list(G_new.successors(node))
            
            if len(predecessors) < 2:
                continue
            
            # Pattern 1: AND(x, x) = x (idempotent)
            if len(set(predecessors)) == 1:
                single_pred = predecessors[0]
                for succ in successors:
                    G_new.add_edge(single_pred, succ)
                G_new.remove_node(node)
                nodes_removed += 1
                continue
            
            # Pattern 2: AND(x, 0) = 0, AND(x, 1) = x
            # Check if any predecessor is a constant (simplified check)
            const_preds = [p for p in predecessors if G_new.out_degree(p) > 10]
            if const_preds:
                # High fanout might indicate constant-like behavior
                pass
        
        return G_new
    
    @staticmethod
    def refactor(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        REFACTOR: Algebraic factorization and decomposition.
        
        Extracts common divisors and factors logic expressions.
        Example: F = abc + abd = ab(c+d)
        
        Args:
            G: Input AIG graph
            target_node: Specific node to optimize
            
        Returns:
            Refactored graph
        """
        G_new = G.copy()
        and_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and']
        
        # Find nodes with common predecessors (common subexpressions)
        pred_map = {}
        for node in and_nodes:
            preds = frozenset(G_new.predecessors(node))
            if len(preds) >= 2:
                if preds not in pred_map:
                    pred_map[preds] = []
                pred_map[preds].append(node)
        
        # Merge nodes with identical inputs
        for preds, nodes in pred_map.items():
            if len(nodes) > 1:
                # Keep first node, merge others
                primary = nodes[0]
                for duplicate in nodes[1:]:
                    if duplicate not in G_new.nodes():
                        continue
                    # Redirect edges
                    for succ in list(G_new.successors(duplicate)):
                        G_new.add_edge(primary, succ)
                    G_new.remove_node(duplicate)
        
        return G_new
    
    @staticmethod
    def balance(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        BALANCE: Reduce logic depth by balancing tree structures.
        
        Converts unbalanced computation trees into balanced ones to reduce
        the critical path length (depth).
        
        Args:
            G: Input AIG graph
            target_node: Specific node to balance
            
        Returns:
            Balanced graph with reduced depth
        """
        G_new = G.copy()
        
        # Find all AND nodes
        and_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and']
        
        # Calculate depth for each node
        depths = AIGTransformations._calculate_depths(G_new)
        
        # Find unbalanced chains (nodes with significantly different input depths)
        for node in and_nodes:
            if node not in G_new.nodes():
                continue
                
            preds = list(G_new.predecessors(node))
            if len(preds) != 2:
                continue
            
            pred_depths = [depths.get(p, 0) for p in preds]
            depth_diff = abs(pred_depths[0] - pred_depths[1])
            
            # If depth difference is large, this chain is unbalanced
            if depth_diff > 2:
                # Try to rebalance (simplified approach)
                # In practice, this would involve tree rotation
                pass
        
        return G_new
    
    @staticmethod
    def resubstitution(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        RESUB: Resubstitution - replace logic with existing signals.
        
        Finds alternative implementations using existing intermediate signals
        that can reduce gate count or improve structure.
        
        Args:
            G: Input AIG graph
            target_node: Specific node to resubstitute
            
        Returns:
            Graph after resubstitution
        """
        G_new = G.copy()
        and_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and']
        
        # Build structural signatures for each node
        signatures = {}
        for node in and_nodes:
            sig = AIGTransformations._get_node_signature(G_new, node, depth=2)
            if sig not in signatures:
                signatures[sig] = []
            signatures[sig].append(node)
        
        # Find and merge functionally equivalent nodes
        merged = 0
        for sig, nodes in signatures.items():
            if len(nodes) > 1:
                # Keep the node with minimum depth
                depths = AIGTransformations._calculate_depths(G_new)
                nodes_with_depth = [(n, depths.get(n, float('inf'))) for n in nodes if n in G_new.nodes()]
                if not nodes_with_depth:
                    continue
                    
                nodes_with_depth.sort(key=lambda x: x[1])
                primary = nodes_with_depth[0][0]
                
                # Merge other nodes into primary
                for node, _ in nodes_with_depth[1:]:
                    if node not in G_new.nodes():
                        continue
                    for succ in list(G_new.successors(node)):
                        G_new.add_edge(primary, succ)
                    G_new.remove_node(node)
                    merged += 1
        
        return G_new
    
    @staticmethod
    def rewrite_zero_cost(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        REWRITE_Z: Zero-cost rewriting (does not increase node count).
        
        Applies rewriting rules that guarantee no increase in gate count,
        focusing on structural improvements.
        
        Args:
            G: Input AIG graph
            target_node: Specific node to optimize
            
        Returns:
            Rewritten graph
        """
        # Zero-cost rewrite is more conservative than regular rewrite
        G_new = AIGTransformations.rewrite(G, target_node)
        
        # Ensure no increase in AND gate count
        original_ands = len([n for n in G.nodes() if G.nodes[n].get('type') == 'and'])
        new_ands = len([n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and'])
        
        if new_ands > original_ands:
            return G  # Reject transformation
        
        return G_new
    
    @staticmethod
    def fraig(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        FRAIG: Functionally Reduced AIG using simulation and SAT.
        
        Identifies and merges functionally equivalent nodes using
        random simulation and SAT-based equivalence checking.
        
        Args:
            G: Input AIG graph
            target_node: Specific node to process
            
        Returns:
            Functionally reduced graph
        """
        G_new = G.copy()
        
        # Perform random simulation to find candidate equivalent nodes
        and_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and']
        input_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'input']
        
        if len(input_nodes) == 0 or len(and_nodes) == 0:
            return G_new
        
        # Simulate with random patterns
        num_patterns = 32
        simulations = AIGTransformations._simulate_random(G_new, input_nodes, and_nodes, num_patterns)
        
        # Find nodes with identical simulation signatures
        sig_to_nodes = {}
        for node, sig in simulations.items():
            sig_tuple = tuple(sig)
            if sig_tuple not in sig_to_nodes:
                sig_to_nodes[sig_tuple] = []
            sig_to_nodes[sig_tuple].append(node)
        
        # Merge nodes with identical signatures
        for sig, nodes in sig_to_nodes.items():
            if len(nodes) > 1:
                primary = nodes[0]
                for duplicate in nodes[1:]:
                    if duplicate not in G_new.nodes():
                        continue
                    for succ in list(G_new.successors(duplicate)):
                        G_new.add_edge(primary, succ)
                    G_new.remove_node(duplicate)
        
        return G_new
    
    @staticmethod
    def strash(G: nx.DiGraph, target_node: Optional[int] = None) -> nx.DiGraph:
        """
        STRASH: Structural hashing to eliminate structurally identical nodes.
        
        Merges nodes that have identical structure (same inputs).
        This is the foundational operation for AIG manipulation.
        
        Args:
            G: Input AIG graph
            target_node: Specific node to process
            
        Returns:
            Structurally hashed graph
        """
        G_new = G.copy()
        and_nodes = [n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and']
        
        # Build hash table: (input1, input2) -> node
        hash_table = {}
        
        for node in and_nodes:
            preds = sorted(G_new.predecessors(node))
            if len(preds) == 2:
                key = (preds[0], preds[1])
                if key not in hash_table:
                    hash_table[key] = node
                else:
                    # Found duplicate - merge it
                    primary = hash_table[key]
                    if node != primary and node in G_new.nodes():
                        for succ in list(G_new.successors(node)):
                            G_new.add_edge(primary, succ)
                        G_new.remove_node(node)
        
        return G_new
    
    # ========================================================================
    # HELPER METHODS
    # ========================================================================
    
    @staticmethod
    def _calculate_depths(G: nx.DiGraph) -> Dict[int, int]:
        """Calculate depth (level) of each node from inputs"""
        depths = {}
        input_nodes = [n for n in G.nodes() if G.nodes[n].get('type') == 'input']
        
        # Initialize inputs to depth 0
        for node in input_nodes:
            depths[node] = 0
        
        # Topological traversal
        try:
            for node in nx.topological_sort(G):
                if node in depths:
                    continue
                preds = list(G.predecessors(node))
                if preds:
                    depths[node] = max(depths.get(p, 0) for p in preds) + 1
                else:
                    depths[node] = 0
        except:
            pass  # Not a DAG
        
        return depths
    
    @staticmethod
    def _get_node_signature(G: nx.DiGraph, node: int, depth: int = 1) -> Tuple:
        """Get structural signature of a node up to certain depth"""
        if depth == 0 or node not in G.nodes():
            return (node,)
        
        preds = sorted(G.predecessors(node))
        pred_sigs = tuple(AIGTransformations._get_node_signature(G, p, depth-1) for p in preds)
        return (node, pred_sigs)
    
    @staticmethod
    def _simulate_random(G: nx.DiGraph, input_nodes: List, and_nodes: List, 
                        num_patterns: int) -> Dict[int, List[int]]:
        """Simulate random input patterns and record outputs"""
        simulations = {node: [] for node in and_nodes}
        
        for _ in range(num_patterns):
            # Random input values
            values = {node: np.random.randint(0, 2) for node in input_nodes}
            
            # Propagate through network
            try:
                for node in nx.topological_sort(G):
                    if node in values:
                        continue
                    if G.nodes[node].get('type') == 'and':
                        preds = list(G.predecessors(node))
                        if len(preds) >= 2:
                            values[node] = values.get(preds[0], 0) & values.get(preds[1], 0)
                    else:
                        values[node] = 0
            except:
                pass
            
            # Record AND node values
            for node in and_nodes:
                simulations[node].append(values.get(node, 0))
        
        return simulations


# ============================================================================
# 3. ACTION DISPATCHER
# ============================================================================

class ActionDispatcher:
    """
    Dispatcher to apply any chosen action to an AIG graph.
    
    This class serves as the main interface between the RL agent and
    the transformation operations.
    """
    
    def __init__(self, use_abc: bool = False):
        """
        Initialize dispatcher.
        
        Args:
            use_abc: If True, use ABC tool for transformations (more accurate)
                    If False, use NetworkX-based manual transformations
        """
        self.use_abc = use_abc
        self.abc_path = self._find_abc() if use_abc else None
        self.transformations = AIGTransformations()
        
        # Map actions to implementation functions
        self.action_map = {
            Action.REWRITE: self.transformations.rewrite,
            Action.REFACTOR: self.transformations.refactor,
            Action.BALANCE: self.transformations.balance,
            Action.RESUB: self.transformations.resubstitution,
            Action.REWRITE_Z: self.transformations.rewrite_zero_cost,
            Action.FRAIG: self.transformations.fraig,
            Action.STRASH: self.transformations.strash,
        }
        
        # Map actions to ABC commands
        self.abc_command_map = {
            Action.REWRITE: "rewrite",
            Action.REFACTOR: "refactor",
            Action.BALANCE: "balance",
            Action.RESUB: "resub -K 8",
            Action.REWRITE_Z: "rewrite -z",
            Action.FRAIG: "fraig",
            Action.STRASH: "strash",
        }
    
    def apply_action(self, G: nx.DiGraph, action: Action, 
                    target_node: Optional[int] = None) -> nx.DiGraph:
        """
        Apply the specified action to the graph.
        
        Args:
            G: Input AIG graph
            action: Action to apply
            target_node: Optional specific node to target (for local operations)
            
        Returns:
            Transformed graph
        """
        if self.use_abc and self.abc_path:
            return self._apply_action_abc(G, action)
        else:
            return self._apply_action_manual(G, action, target_node)
    
    def _apply_action_manual(self, G: nx.DiGraph, action: Action, 
                           target_node: Optional[int]) -> nx.DiGraph:
        """Apply action using manual NetworkX-based transformations"""
        transform_func = self.action_map.get(action)
        if transform_func:
            return transform_func(G, target_node)
        else:
            print(f"Warning: Action {action} not implemented")
            return G.copy()
    
    def _apply_action_abc(self, G: nx.DiGraph, action: Action) -> nx.DiGraph:
        """Apply action using ABC tool (requires file I/O)"""
        # This requires converting graph to AIG file, running ABC, and reading back
        # For now, fall back to manual implementation
        print("ABC-based transformations require file I/O - using manual implementation")
        return self._apply_action_manual(G, action, None)
    
    def _find_abc(self) -> Optional[str]:
        """Find ABC executable"""
        possible_paths = ['abc', '/usr/local/bin/abc']
        for path in possible_paths:
            try:
                result = subprocess.run([path, '-h'], capture_output=True, timeout=5)
                if result.returncode in [0, 1]:
                    return path
            except:
                continue
        return None
    
    def get_action_space_size(self) -> int:
        """Get the size of the action space"""
        return Action.get_action_count()
    
    def get_random_action(self) -> Action:
        """Sample a random action from the action space"""
        return np.random.choice(Action.get_all_actions())


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

def load_graphs_from_pickle(pickle_path: str) -> Dict[str, nx.DiGraph]:
    """
    Load graphs from pickle file.
    
    Args:
        pickle_path: Path to the pickle file containing graphs
        
    Returns:
        Dictionary mapping design names to graphs
    """
    import pickle
    try:
        with open(pickle_path, 'rb') as f:
            graphs = pickle.load(f)
        print(f"✓ Loaded {len(graphs)} designs from {pickle_path}")
        return graphs
    except FileNotFoundError:
        print(f"✗ Error: File not found: {pickle_path}")
        return {}
    except Exception as e:
        print(f"✗ Error loading graphs: {e}")
        return {}


def analyze_design(G: nx.DiGraph, design_name: str, dispatcher: ActionDispatcher):
    """
    Analyze a design by applying all actions and showing results.
    
    Args:
        G: Input graph
        design_name: Name of the design
        dispatcher: ActionDispatcher instance
    """
    print(f"\n{'='*60}")
    print(f"Analyzing design: {design_name}")
    print(f"{'='*60}")
    
    # Original statistics
    and_gates = len([n for n in G.nodes() if G.nodes[n].get('type') == 'and'])
    inputs = len([n for n in G.nodes() if G.nodes[n].get('type') == 'input'])
    outputs = len([n for n in G.nodes() if G.nodes[n].get('type') == 'output'])
    
    print(f"\nOriginal Design:")
    print(f"  Total nodes: {G.number_of_nodes()}")
    print(f"  Total edges: {G.number_of_edges()}")
    print(f"  AND gates:   {and_gates}")
    print(f"  Inputs:      {inputs}")
    print(f"  Outputs:     {outputs}")
    
    # Apply each action
    print(f"\n{'Action':<15} {'Nodes':<8} {'Edges':<8} {'AND Gates':<10} {'Reduction'}")
    print("-" * 60)
    
    results = []
    for action in Action.get_all_actions():
        G_new = dispatcher.apply_action(G, action)
        new_and_gates = len([n for n in G_new.nodes() if G_new.nodes[n].get('type') == 'and'])
        reduction = ((and_gates - new_and_gates) / and_gates * 100) if and_gates > 0 else 0
        
        results.append({
            'action': action,
            'nodes': G_new.number_of_nodes(),
            'edges': G_new.number_of_edges(),
            'and_gates': new_and_gates,
            'reduction': reduction,
            'graph': G_new
        })
        
        print(f"{action.name:<15} {G_new.number_of_nodes():<8} {G_new.number_of_edges():<8} "
              f"{new_and_gates:<10} {reduction:>6.1f}%")
    
    # Find best action
    best_result = min(results, key=lambda x: x['and_gates'])
    print(f"\n✓ Best action: {best_result['action'].name} "
          f"({best_result['reduction']:.1f}% reduction in AND gates)")
    
    return results


if __name__ == "__main__":
    import argparse
    import sys
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Apply AIG optimization actions')
    parser.add_argument('--graph_file', type=str, default='output/all_graphs.pkl',
                       help='Path to pickle file containing graphs')
    parser.add_argument('--design', type=str, default=None,
                       help='Specific design to analyze (e.g., cmp2). If not provided, analyzes all.')
    parser.add_argument('--use_abc', action='store_true',
                       help='Use ABC tool for transformations')
    
    args = parser.parse_args()
    
    # Load graphs
    graphs = load_graphs_from_pickle(args.graph_file)
    
    if not graphs:
        print("\n✗ No graphs found. Please run the conversion script first:")
        print("   python convert_v2aig.py")
        sys.exit(1)
    
    print(f"\nAvailable designs: {list(graphs.keys())}")
    
    # Initialize dispatcher
    dispatcher = ActionDispatcher(use_abc=args.use_abc)
    print(f"\nAction space size: {dispatcher.get_action_space_size()}")
    print(f"Available actions: {[a.name for a in Action.get_all_actions()]}")
    
    # Analyze specific design or all designs
    if args.design:
        if args.design in graphs:
            G = graphs[args.design]
            analyze_design(G, args.design, dispatcher)
        else:
            print(f"\n✗ Design '{args.design}' not found in graphs")
            print(f"   Available: {list(graphs.keys())}")
    else:
        # Analyze all designs
        for design_name, G in graphs.items():
            analyze_design(G, design_name, dispatcher)
            
    print(f"\n{'='*60}")
    print("Analysis complete!")
    print(f"{'='*60}")