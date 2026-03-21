def select_every_n_cfg(input_cfg="./mlip_input_KO.cfg", output_cfg="selected.cfg", N=3):
    """
    Select first CFG, every N-th CFG, and last CFG
    from input_cfg and write them to output_cfg.
    select_every_n_cfg(input_cfg="trajectory.cfg", output_cfg="trajectory_stride10.cfg",N=10)
    """

    with open(input_cfg, "r") as f:
        lines = f.readlines()

    cfg_blocks = []
    current_block = []
    inside_cfg = False

    for line in lines:
        if line.strip() == "BEGIN_CFG":
            inside_cfg = True
            current_block = [line]
        elif line.strip() == "END_CFG":
            current_block.append(line)
            cfg_blocks.append("".join(current_block))
            inside_cfg = False
        elif inside_cfg:
            current_block.append(line)

    n_cfg = len(cfg_blocks)
    if n_cfg == 0:
        raise RuntimeError("No CFG blocks found.")

    # Indices to keep
    indices = set(range(0, n_cfg, N))
    indices.add(0)            # first
    indices.add(n_cfg - 1)    # last

    selected_blocks = [cfg_blocks[i] for i in sorted(indices)]

    with open(output_cfg, "w") as f:
        for block in selected_blocks:
            f.write(block)

    print(f"Total CFGs found     : {n_cfg}")
    print(f"CFGs written to file : {len(selected_blocks)}")
    print(f"Indices kept         : {sorted(indices)}")
    
select_every_n_cfg()
