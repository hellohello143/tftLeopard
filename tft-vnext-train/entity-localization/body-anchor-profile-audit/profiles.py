"""Predeclared static anchor profiles. No detector model choice or training."""
from collections import OrderedDict
def repeated(sizes,ratios):
    return (tuple(tuple(sizes) for _ in range(3)),tuple(tuple(ratios) for _ in range(3)))
PROFILES=OrderedDict([
 ('original',repeated((32,64,128,256,512),(.5,1.,2.))),
 ('shifted_octave',repeated((16,32,64,128,256),(.5,1.,2.))),
 ('dense_half_octave',repeated((16,23,32,45,64,91,128,181,256),(.5,1.,2.))),
 ('compact_level_half_octave',(((16,23,32),(32,45,64),(64,91,128)),((.5,1.,2.),)*3)),
 ('ratio_dense',repeated((16,32,64,128,256),(.5,.75,1.,1.5,2.))),
])
def expected_count(shapes,profile):
    sizes,ratios=profile
    if len(shapes)!=len(sizes) or len(sizes)!=len(ratios):raise ValueError('feature levels mismatch')
    per=[len(s)*len(r) for s,r in zip(sizes,ratios)]
    if len(set(per))!=1 or not per[0]:raise ValueError('shared RPN head requires equal nonzero anchors per location')
    return sum(h*w*n for (h,w),n in zip(shapes,per)),per[0]
