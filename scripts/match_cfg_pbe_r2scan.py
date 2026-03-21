import sys
import os
import numpy as np

# ----------------- READ CFG -----------------
def read_cfg(file_path):
    """Read CFG file and return list of dictionaries with all attributes."""
    cfgs = []
    with open(file_path, 'r') as f:
        lines = [l.rstrip() for l in f if l.strip()]

    i = 0
    while i < len(lines):
        if lines[i].strip() == "BEGIN_CFG":
            cfg = {}
            i += 1
            while i < len(lines) and lines[i].strip() != "END_CFG":
                line = lines[i].strip()
                if line == "Size":
                    cfg['natoms'] = int(lines[i+1].strip())
                    i += 2
                elif line == "Supercell":
                    cell = []
                    for j in range(3):
                        cell.append([float(x) for x in lines[i+1+j].split()])
                    cfg['cell'] = np.array(cell)
                    i += 4
                elif line.startswith("AtomData"):
                    cfg['atomdata_header'] = line
                    i += 1
                    ids, types, positions, forces = [], [], [], []
                    for _ in range(cfg['natoms']):
                        parts = lines[i].split()
                        ids.append(int(parts[0]))
                        types.append(int(parts[1]))
                        positions.append([float(x) for x in parts[2:5]])
                        if len(parts) >= 8:
                            forces.append([float(x) for x in parts[5:8]])
                        else:
                            forces.append([0.0, 0.0, 0.0])
                        i += 1
                    cfg['ids'] = np.array(ids)
                    cfg['types'] = np.array(types)
                    cfg['positions'] = np.array(positions)
                    cfg['forces'] = np.array(forces)
                elif line == "Energy":
                    cfg['energy'] = float(lines[i+1].strip())
                    i += 2
                elif line.startswith("PlusStress"):
                    cfg['stress'] = np.array([float(x) for x in lines[i+1].split()])
                    i += 2
                else:
                    i += 1
            cfgs.append(cfg)
            i += 1
        else:
            i += 1
    return cfgs

# ----------------- DELTA MATCH -----------------
def delta_is_match(a, b, tol=1e-4):
    """
    Compute delta = a - b
    Return True if all elements <= tol, and delta array
    """
    delta = a - b
    match = np.all(np.abs(delta) <= tol)
    return match, delta

# ----------------- FIND MATCHES -----------------
def find_matching_pbe(r2scan_cfgs, pbe_cfgs, tol=1e-4):
    """
    Compare each R2SCAN cfg with all PBE cfgs.
    Prints delta for lattice and positions for debugging.
    Saves PBE cfg if match is within tolerance.
    """
    matched_cfgs = []
    for idx_r, r_cfg in enumerate(r2scan_cfgs):
        found_match = False
        print(f"\n--- Comparing R2SCAN cfg {idx_r+1} ---")
        for idx_p, p_cfg in enumerate(pbe_cfgs):
            if r_cfg['natoms'] != p_cfg['natoms']:
                continue

            # Delta for lattice vectors
            cell_match, cell_delta = delta_is_match(r_cfg['cell'], p_cfg['cell'], tol)
            # Delta for positions
            pos_match, pos_delta = delta_is_match(r_cfg['positions'], p_cfg['positions'], tol)

            # Print deltas for debugging
            print(f"PBE cfg {idx_p+1}:")
            print(f"  Cell delta:\n{cell_delta}")
            print(f"  Positions delta:\n{pos_delta}")

            if cell_match and pos_match:
                matched_cfgs.append(p_cfg)
                print(f"  --> MATCHED!")
                found_match = True
                break
        if not found_match:
            print(f"R2SCAN cfg {idx_r+1} did NOT match any PBE cfg")
    return matched_cfgs

# ----------------- SAVE MATCHED CFG -----------------
def save_cfg(cfgs, out_file):
    """Save matched PBE cfgs with all attributes: positions, forces, energy, stress."""
    with open(out_file, 'w') as f:
        for cfg in cfgs:
            f.write("BEGIN_CFG\n")
            f.write(" Size\n")
            f.write(f"   {cfg['natoms']}\n")
            f.write(" Supercell\n")
            for row in cfg['cell']:
                f.write("   " + " ".join(f"{x:.10f}" for x in row) + "\n")
            # AtomData with header
            header = cfg.get('atomdata_header', "AtomData: id type cartes_x cartes_y cartes_z fx fy fz")
            f.write(header + "\n")
            for i in range(cfg['natoms']):
                line = f" {cfg['ids'][i]} {cfg['types'][i]} "
                line += " ".join(f"{x:.10f}" for x in cfg['positions'][i])
                if 'forces' in cfg:
                    line += " " + " ".join(f"{x:.10f}" for x in cfg['forces'][i])
                f.write(line + "\n")
            # Energy
            if 'energy' in cfg:
                f.write("Energy\n")
                f.write(f"  {cfg['energy']:.12f}\n")
            # Stress
            if 'stress' in cfg:
                f.write("PlusStress: xx yy zz yz xz xy\n")
                f.write("  " + " ".join(f"{x:.5f}" for x in cfg['stress']) + "\n")
            f.write("END_CFG\n")

# ----------------- MAIN -----------------
if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python match_cfg_pbe_r2scan.py R2SCAN_dir PBE_dir output.cfg")
        sys.exit(1)

    r2scan_dir = sys.argv[1]
    pbe_dir = sys.argv[2]
    output_file = sys.argv[3]

    # Read CFGs
    r2scan_cfgs = []
    for f in sorted(os.listdir(r2scan_dir)):
        if f.endswith('.cfg'):
            r2scan_cfgs.extend(read_cfg(os.path.join(r2scan_dir, f)))

    pbe_cfgs = []
    for f in sorted(os.listdir(pbe_dir)):
        if f.endswith('.cfg'):
            pbe_cfgs.extend(read_cfg(os.path.join(pbe_dir, f)))

    print(f"R2SCAN cfgs: {len(r2scan_cfgs)}, PBE cfgs: {len(pbe_cfgs)}")

    # Find matches
    matched = find_matching_pbe(r2scan_cfgs, pbe_cfgs, tol=1e-4)
    print(f"\nMatched cfgs: {len(matched)}")

    # Save matched CFGs
    save_cfg(matched, output_file)
    print(f"Saved matched PBE cfgs to {output_file}")

