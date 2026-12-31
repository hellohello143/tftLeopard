"""Hand-authored artificial geometry stress controls; not game annotations."""
CASES={
 'normal_integer':[[100,100,125,132]],
 'tiny_integer':[[10,10,11,11]],
 'subpixel_nonadmissible':[[100.2,100.3,100.4,100.5]],
 'extreme_subpixel_nonadmissible':[[100.201,100.301,100.206,100.307]],
 'border_small':[[0,0,2,2],[638,358,640,360]],
 'border_subpixel_nonadmissible':[[639.7,359.7,639.9,359.9]],
 'same_cell_distinct':[[96,96,98,98],[100,100,102,102]],
 'different_cells_close_tiny':[[100,100,101,101],[108,100,109,101]],
 'nested_same_center':[[100,100,104,104],[96,96,108,108]],
 'identical_nonadmissible':[[120,120,124,124],[120,120,124,124]],
 'crowded_tiny_integer':[[192+x,192+y,194+x,194+y] for y in (0,4,8) for x in (0,4,8,12)],
 'empty_control':[],
}
SAMPLER_SEEDS=(11,23,41,59,73)
