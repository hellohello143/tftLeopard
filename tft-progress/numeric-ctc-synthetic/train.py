"""Fixed generated-only CTC training; no actual source reads."""
from pathlib import Path
import json,time,hashlib
import numpy as np
from generator import dataset,prep,FONTS,VOCAB
from model import setup,Head,save_npz,torch
P=Path(__file__).resolve().parent
def main():
    setup();t=time.perf_counter();data=dataset('train',4800,172935);x=torch.from_numpy(np.stack([prep(r[0]) for r in data]));labels=[r[3] for r in data]
    m=Head();opt=torch.optim.Adam(m.parameters(),lr=.003);schedule=torch.optim.lr_scheduler.StepLR(opt,step_size=5,gamma=.5)
    criterion=torch.nn.CTCLoss(blank=0,reduction='mean',zero_infinity=False)
    order=np.random.default_rng(284783);epochs=[]
    for ep in range(10):
        losses=[];m.train()
        for ii in np.array_split(order.permutation(len(x)),75):
            ids=ii.tolist();xx=x[ids];y=[labels[i] for i in ids];ll=torch.tensor([len(z) for z in y],dtype=torch.long);yy=torch.tensor([j for z in y for j in z],dtype=torch.long)
            logits=m(xx).log_softmax(-1).transpose(0,1);lens=torch.full((len(ids),),logits.shape[0],dtype=torch.long)
            loss=criterion(logits,yy,lens,ll)
            if not torch.isfinite(loss):raise ValueError('nonfinite CTC loss')
            opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),5);opt.step();losses.append(float(loss))
        schedule.step();epochs.append(round(float(np.mean(losses)),6));print('epoch',ep+1,epochs[-1],flush=True)
    p=P/'private'/'head.npz';save_npz(m.eval(),p)
    info={'scope':'4800 purely generated training glyph crops, no actual images, fixed epochs, no test-driven weight selection.','seed':172935,'order_seed':284783,'weight_seed':5155,'epochs':10,'parameter_count':sum(p.numel() for p in m.parameters()),'alphabet':VOCAB,'epoch_loss':epochs,'elapsed_seconds':round(time.perf_counter()-t,3),'weights_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'weights_bytes':p.stat().st_size,'weights_distributed':False,'font_hashes':{k:{Path(f).name:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in v} for k,v in FONTS.items()}}
    (P/'train.json').write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':main()
