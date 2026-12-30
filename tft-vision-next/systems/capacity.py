"""Illustrative steady-state model. Rates/latencies NOT measured; no network or service use."""
import argparse,json
def estimate(h,decoded_fps=30,sample_hz=1,burst_hz=8,burst_share=.1,score_share=.35,rois=8,decode_speed=12,cpu_ms=2,gpu_roi_ms=2,util=.65,cpu_rate=.15,gpu_rate=.8,review_share=.001,review_s=10,bytes_obs=420):
    sampled=h*3600*((1-burst_share)*sample_hz+burst_share*burst_hz); attempts=sampled*score_share*rois
    decode_h=h/decode_speed; prep_h=sampled*cpu_ms/3.6e6; gpu_busy=attempts*gpu_roi_ms/3.6e6; gpu_reserved=gpu_busy/util
    return dict(video_hours=h,decoded_frames=round(h*3600*decoded_fps),sampled_frames=round(sampled),scored_rois=round(attempts),cpu_worker_h=round(decode_h+prep_h,3),gpu_busy_h=round(gpu_busy,3),gpu_provisioned_h=round(gpu_reserved,3),optimistic_overlapped_wall_h=round(max(decode_h+prep_h,gpu_reserved),3),serial_wall_h=round(decode_h+prep_h+gpu_reserved,3),marginal_compute_usd=round((decode_h+prep_h)*cpu_rate+gpu_reserved*gpu_rate,3),hypothetical_review_cases=round(attempts*review_share),hypothetical_review_person_h=round(attempts*review_share*review_s/3600,3),scored_row_GB_decimal=round(attempts*bytes_obs/1e9,3))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--hours',type=float,nargs='+',default=[1,250,1000,10000]); p.add_argument('--override',action='append',default=[],metavar='KEY=VALUE'); a=p.parse_args(); overrides={k:float(v) for k,v in (s.split('=',1) for s in a.override)}
    import inspect,math
    params={k:v.default for k,v in inspect.signature(estimate).parameters.items() if k!='h'}
    if set(overrides)-params.keys():p.error('unknown parameter')
    params.update(overrides)
    if any(not math.isfinite(x) or x<=0 for x in a.hours) or any(not math.isfinite(x) or x<0 for x in params.values()) or any(params[k]<=0 for k in ['decode_speed','util']) or any(params[k]>1 for k in ['util','review_share','burst_share','score_share']) or any(params[k]>params['decoded_fps'] for k in ['sample_hz','burst_hz']):p.error('invalid hours/rates/shares')
    print(json.dumps(dict(kind='hypothetical; not measured or quoted',units='USD, decimal GB, hours',assumptions=params,rows=[estimate(h,**params) for h in a.hours]),indent=2))
