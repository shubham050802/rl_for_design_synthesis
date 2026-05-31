import os
import subprocess
import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path
import re

class VerilogToAIGConverter:
    def __init__(self, input_dir="verilog_files", output_dir="output"):
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.aig_dir = os.path.join(output_dir, "aig")
        self.aag_dir = os.path.join(output_dir, "aag")
        self.graph_dir = os.path.join(output_dir, "graphs")
        
        # Create output directories
        for dir_path in [self.output_dir, self.aig_dir, self.aag_dir, self.graph_dir]:
            os.makedirs(dir_path, exist_ok=True)
    
    def verilog_to_aig(self, verilog_file, aig_file, aag_file=None):
        """Convert Verilog to AIG (and optionally AAG) using Yosys"""
        # If aag_file is provided, write AAG directly; otherwise write binary AIG
        if aag_file:
            write_cmd = f"write_aiger -ascii {aag_file}"
        else:
            write_cmd = f"write_aiger {aig_file}"
            
        yosys_script = f"""
read_verilog {verilog_file}
hierarchy -check
proc; opt; memory; opt; fsm; opt
techmap; opt
abc -g AND
{write_cmd}
"""
        script_file = os.path.join(self.output_dir, "temp_yosys.ys")
        with open(script_file, 'w') as f:
            f.write(yosys_script)
        
        try:
            result = subprocess.run(
                ['yosys', '-s', script_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode != 0:
                print(f"Error converting {verilog_file}:")
                print(result.stderr)
                return False
            
            if aag_file:
                print(f"✓ Converted {verilog_file} directly to {aag_file}")
            else:
                print(f"✓ Converted {verilog_file} to {aig_file}")
            return True
        except subprocess.TimeoutExpired:
            print(f"Timeout converting {verilog_file}")
            return False
        except FileNotFoundError:
            print("Error: Yosys not found. Please install Yosys.")
            return False
        finally:
            if os.path.exists(script_file):
                os.remove(script_file)
    
    def find_abc_executable(self):
        """Find ABC executable in common locations"""
        possible_names = ['abc', 'ABC', './abc', '/usr/local/bin/abc', 
                         os.path.expanduser('~/abc/abc')]
        
        for abc_path in possible_names:
            try:
                result = subprocess.run(
                    [abc_path, '-h'],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode in [0, 1]:  # ABC returns 1 for help
                    return abc_path
            except (FileNotFoundError, subprocess.TimeoutExpired):
                continue
        return None
    
    def aig_to_aag(self, aig_file, aag_file):
        """Convert binary AIG to ASCII AAG using ABC"""
        # First, try to find ABC
        abc_path = self.find_abc_executable()
        
        if abc_path:
            print(f"Using ABC from: {abc_path}")
            abc_script = f"read {aig_file}; write {aag_file}"
            
            try:
                result = subprocess.run(
                    [abc_path, '-c', abc_script],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if os.path.exists(aag_file):
                    print(f"✓ Converted {aig_file} to {aag_file}")
                    return True
                else:
                    print(f"ABC ran but did not create output file")
                    print(f"ABC output: {result.stdout}")
                    print(f"ABC error: {result.stderr}")
                    return False
            except subprocess.TimeoutExpired:
                print(f"Timeout converting {aig_file}")
                return False
        
        # If ABC not found, use Yosys to write AAG directly
        print("ABC not found, using Yosys to write AAG directly...")
        return self.yosys_to_aag(os.path.dirname(aig_file).replace('aig', ''), 
                                 os.path.basename(aig_file).replace('.aig', '.v'),
                                 aag_file)
    

    
    def parse_aag(self, aag_file):
        """Parse AAG file and create NetworkX graph"""
        try:
            with open(aag_file, 'r') as f:
                lines = [line.strip() for line in f if line.strip()]
            
            if not lines or not lines[0].startswith('aag'):
                print(f"Invalid AAG format in {aag_file}")
                return None
            
            # Parse header: aag M I L O A
            header = lines[0].split()
            if len(header) < 6:
                print(f"Invalid AAG header in {aag_file}")
                return None
            
            M = int(header[1])  # Maximum variable index
            I = int(header[2])  # Number of inputs
            L = int(header[3])  # Number of latches
            O = int(header[4])  # Number of outputs
            A = int(header[5])  # Number of AND gates
            
            G = nx.DiGraph()
            
            # Add metadata
            G.graph['name'] = os.path.basename(aag_file)
            G.graph['num_inputs'] = I
            G.graph['num_outputs'] = O
            G.graph['num_ands'] = A
            G.graph['num_latches'] = L
            
            idx = 1
            
            # Parse inputs
            for i in range(I):
                if idx >= len(lines):
                    break
                input_lit = int(lines[idx])
                G.add_node(input_lit, type='input', label=f'i{i}')
                idx += 1
            
            # Parse latches (if any)
            for i in range(L):
                if idx >= len(lines):
                    break
                latch_info = lines[idx].split()
                if len(latch_info) >= 2:
                    latch_out = int(latch_info[0])
                    latch_in = int(latch_info[1])
                    G.add_node(latch_out, type='latch', label=f'l{i}')
                    G.add_edge(latch_in, latch_out)
                idx += 1
            
            # Parse outputs
            for i in range(O):
                if idx >= len(lines):
                    break
                output_lit = int(lines[idx])
                output_node = f'o{i}'
                G.add_node(output_node, type='output', label=f'o{i}')
                G.add_edge(output_lit, output_node)
                idx += 1
            
            # Parse AND gates
            for i in range(A):
                if idx >= len(lines):
                    break
                and_info = lines[idx].split()
                if len(and_info) >= 3:
                    lhs = int(and_info[0])
                    rhs0 = int(and_info[1])
                    rhs1 = int(and_info[2])
                    
                    G.add_node(lhs, type='and', label=f'and_{lhs}')
                    G.add_edge(rhs0, lhs, gate_input=0)
                    G.add_edge(rhs1, lhs, gate_input=1)
                idx += 1
            
            print(f"✓ Created graph from {aag_file}: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            return G
            
        except Exception as e:
            print(f"Error parsing {aag_file}: {str(e)}")
            return None
    
    def visualize_graph(self, G, output_file):
        """Visualize and save the graph"""
        plt.figure(figsize=(12, 8))
        
        # Color nodes by type
        color_map = {
            'input': 'lightblue',
            'output': 'lightgreen',
            'and': 'lightcoral',
            'latch': 'lightyellow'
        }
        
        node_colors = [color_map.get(G.nodes[node].get('type', 'and'), 'lightgray') 
                      for node in G.nodes()]
        
        pos = nx.spring_layout(G, k=1, iterations=50)
        nx.draw(G, pos, node_color=node_colors, with_labels=True, 
                node_size=500, font_size=8, arrows=True, 
                edge_color='gray', arrowsize=10)
        
        plt.title(f"AIG Graph: {G.graph.get('name', 'Unknown')}")
        plt.tight_layout()
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ Saved visualization to {output_file}")
    
    def process_all_files(self, visualize=True):
        """Process all Verilog files in the input directory"""
        verilog_files = list(Path(self.input_dir).glob("*.v"))
        
        if not verilog_files:
            print(f"No .v files found in {self.input_dir}")
            return []
        
        print(f"Found {len(verilog_files)} Verilog files")
        
        # Check if ABC is available
        abc_path = self.find_abc_executable()
        use_abc = abc_path is not None
        
        if use_abc:
            print(f"✓ ABC found at: {abc_path}")
            print("Will use: Verilog → AIG → AAG → Graph\n")
        else:
            print("⚠ ABC not found in PATH")
            print("Will use: Verilog → AAG (direct) → Graph\n")
        
        graphs = {}
        
        for verilog_file in verilog_files:
            base_name = verilog_file.stem
            print(f"\n--- Processing {base_name}.v ---")
            
            aig_file = os.path.join(self.aig_dir, f"{base_name}.aig")
            aag_file = os.path.join(self.aag_dir, f"{base_name}.aag")
            graph_file = os.path.join(self.graph_dir, f"{base_name}.png")
            
            success = False
            
            if use_abc:
                # Method 1: Verilog → AIG → AAG (using ABC)
                if self.verilog_to_aig(str(verilog_file), aig_file):
                    if self.aig_to_aag(aig_file, aag_file):
                        success = True
            
            if not success:
                # Method 2: Verilog → AAG directly (using Yosys)
                print("Trying direct AAG generation with Yosys...")
                if self.verilog_to_aig(str(verilog_file), aig_file, aag_file):
                    success = True
            
            if not success:
                print(f"✗ Failed to process {base_name}.v")
                continue
            
            # Step 3: AAG to NetworkX graph
            G = self.parse_aag(aag_file)
            if G is None:
                continue
            
            graphs[base_name] = G
            
            # Step 4: Visualize (optional)
            if visualize:
                self.visualize_graph(G, graph_file)
        
        print(f"\n{'='*50}")
        print(f"Successfully processed {len(graphs)}/{len(verilog_files)} files")
        return graphs

def main():
    # Initialize converter
    converter = VerilogToAIGConverter(
        input_dir="/home/salla-kaushik/Documents/Semester_7/ai4eda/assignment1/question1/test_cases",  # Change this to your input directory
        output_dir="/home/salla-kaushik/Documents/Semester_7/ai4eda/assignment1/question1/output"
    )
    
    # Process all files
    graphs = converter.process_all_files(visualize=True)
    
    # Print summary statistics
    if graphs:
        print(f"\n{'='*50}")
        print("Summary Statistics:")
        print(f"{'='*50}")
        for name, G in graphs.items():
            print(f"{name}:")
            print(f"  Inputs: {G.graph.get('num_inputs', 0)}")
            print(f"  Outputs: {G.graph.get('num_outputs', 0)}")
            print(f"  AND gates: {G.graph.get('num_ands', 0)}")
            print(f"  Total nodes: {G.number_of_nodes()}")
            print(f"  Total edges: {G.number_of_edges()}")
            print()
    
    # Example: Save graphs to pickle for later use
    import pickle
    if graphs:
        with open('output/all_graphs.pkl', 'wb') as f:
            pickle.dump(graphs, f)
        print("✓ Saved all graphs to output/all_graphs.pkl")

if __name__ == "__main__":
    main()