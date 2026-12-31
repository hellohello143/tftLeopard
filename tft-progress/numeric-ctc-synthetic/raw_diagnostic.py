"""Interpret synthetic head collapse after frozen evaluation, no refitting."""
from evaluate import *
def main():
    setup();m=restore(P/'private/head.npz');generic=CompactPPReader(Reader());counts=collections.defaultdict(collections.Counter)
    for role,n,seed in [('calibration',600,373921),('test',900,482679)]:
        for im,f,truth,tokens,font,style in dataset(role,n,seed):
            target=''.join(VOCAB[i] for i in tokens) if truth is not None else None
            crops=[im.resize((im.width*2,im.height*2),r) for r in (Image.Resampling.BILINEAR,Image.Resampling.BICUBIC)]
            for name,fn in [('generic',generic.read),('head',lambda z:head_raw(m,z))]:
                z=[fn(c)[0] for c in crops];p=[parse(f,x) for x in z]
                for k in (role+'/'+f+'/'+name,role+'/all/'+name):
                    c=counts[k];c['crops']+=1;c['blank_views']+=sum(not t for t in z);c['unknown_marker_views']+=sum('?' in t for t in z);c['hyphen_views']+=sum('-' in t for t in z);c['strict_grammar_views']+=sum(v is not None for v in p)
                    if target is not None:c['visible']+=1;c['exact_literal_views']+=sum(t==target for t in z);c['both_exact_literal']+=int(all(t==target for t in z))
                    if p[0] is not None and p[0]==p[1]:
                        c['both_same_grammar']+=1;c['both_same_grammar_correct']+=int(p[0]==truth);c['both_same_grammar_negative_false']+=int(truth is None)
    print(json.dumps({'scope':'Post-study explanatory raw literal categories on previously fixed generated split only. No raw strings, no refit or selection change.','counts':dict(counts)},indent=2))
if __name__=='__main__':main()
