"""Safe numeric-only NPZ representation of ExtraTrees forests; no pickle loading."""
import numpy as np
def encode(model,prefix):
    trees=[e.tree_ for e in model.estimators_]
    ptr=np.r_[0,np.cumsum([t.node_count for t in trees])]
    val=np.concatenate([t.value.reshape(t.node_count,-1) for t in trees])
    return {prefix+'_'+k:v for k,v in dict(ptr=ptr,feature=np.concatenate([t.feature for t in trees]),threshold=np.concatenate([t.threshold for t in trees]),left=np.concatenate([t.children_left for t in trees]),right=np.concatenate([t.children_right for t in trees]),value=val).items()}

class FrozenForest:
    def __init__(self,data,prefix):
        self.ptr,self.feature,self.threshold,self.left,self.right,self.value=[data[prefix+'_'+k] for k in ('ptr','feature','threshold','left','right','value')]
    def predict(self,X):
        arr=np.zeros((len(X),self.value.shape[1]),float)
        rows=np.arange(len(X))
        for start,end in zip(self.ptr[:-1],self.ptr[1:]):
            node=np.full(len(X),start,dtype=np.int64)
            alive=self.left[node]>=0
            while alive.any():
                n=node[alive]; r=rows[alive]
                node[alive]=start+np.where(X[r,self.feature[n]]<=self.threshold[n],self.left[n],self.right[n])
                alive=self.left[node]>=0
            arr+=self.value[node]
        return arr/(len(self.ptr)-1)
    def predict_proba(self,X):
        return self.predict(X)

def load(path):
    with np.load(path,allow_pickle=False) as data:
        model={k:FrozenForest(data,k) for k in ('classifier','regressor')}
        cutoff=float(data['cutoff'])
    return model,cutoff
