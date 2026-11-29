"""V8 M1/M2 frozen hazards; finite-sample QQ Cox pilot. No R results invented.
The 2026-11-24 V8 equations are transcribed from prior conversation (not V7).
"""
import numpy as np, pandas as pd, json, hashlib, sys
from pathlib import Path
from statsmodels.duration.hazard_regression import PHReg
ROOT=Path(__file__).resolve().parent
L=3.; TAU1=.10; TAUALL=.50; DELTA=.25
BASE_SEED=42; TRAIN_SEED=2026112407; N_TEST=2000; N_TRAIN=2000; REPS=2

def hazards(z,m):
    z1,z2=z.T
    b1=.18*np.exp(.15*z1+.15*z2)
    b2=.15*np.exp(-.10*z1+.20*z2)
    n=len(z); h=np.empty((n,2,2,2),dtype=float)
    h[:,0,0,:]=b1[:,None];h[:,0,1,:]=b2[:,None]
    if m=='M1':
        t1=np.exp(np.log(.6)+.65*z1);t2=np.exp(np.log(2.)+.25*(2*z2-1))
        h[:,0,0,0]*=2.;h[:,0,0,1]*=.5
        h[:,0,1,0]*=.5;h[:,0,1,1]*=2.
        h[:,1,0,:]=h[:,0,0,:]*t1[:,None]
        h[:,1,1,:]=h[:,0,1,:]*t2[:,None]
    elif m=='M2':
        h[:,1,0,0]=b1*np.exp(np.log(.5)+.35*z1)
        h[:,1,0,1]=b1*np.exp(np.log(2.5)+.35*z1)
        h[:,1,1,:]=b2[:,None]*np.exp(np.log(.7)+.25*(2*z2-1))[:,None]
    else:raise ValueError(m)
    # M1 treatment-0 baseline risk is time varying; M2 treatment-0 baseline constant.
    return h

def truth(h):
    n=h.shape[0]; s=np.ones((n,2)); cif=np.zeros((n,2,2)); qa=np.full((n,2),L);q1=qa.copy(); rmet=np.zeros((n,2))
    for k in range(2):
        lam=h[:,:,:,k];total=lam.sum(axis=2); width=1. if k==0 else 2.
        mass=-np.expm1(-total*width); ss=s*np.exp(-total*width); new=cif+(s*mass/total)[...,None]*lam
        for out, prev, after, frac, threshold in [(qa,1-s,1-ss,np.ones_like(s),TAUALL),(q1,cif[:,:,0],new[:,:,0],lam[:,:,0]/total,TAU1)]:
            hit=(out==L)&(prev<threshold)&(after>=threshold)
            u=(threshold-prev[hit])/(s[hit]*frac[hit]);out[hit]=k-np.log1p(-u)/total[hit]
        rmet+=s*mass/total;s=ss;cif=new
    assert np.max(abs(s+cif.sum(axis=2)-1))<5e-14
    return dict(qall=qa,q1=q1,rmet=rmet,f1=cif[:,:,0],f2=cif[:,:,1],unreach_q1=cif[:,:,0]<TAU1)

def make_sample(rng,m,n,censor_rate=.08):
    z=np.column_stack([rng.uniform(-1,1,n),rng.binomial(1,.5,n)])
    a=rng.binomial(1,.5,n)
    rate=hazards(z,m)[np.arange(n),a]
    total=rate.sum(axis=1);E=rng.exponential(1.,n)
    h0=total[:,0];h1=total[:,1];early=E<=h0
    t=np.where(early,E/h0,1+(E-h0)/h1)
    eventsegment=np.where(early,0,1)
    prob1=rate[np.arange(n),0,eventsegment]/total[np.arange(n),eventsegment]
    j=np.where(rng.random(n)<prob1,1,2)
    cens=rng.exponential(1/censor_rate,n)
    x=np.minimum(t,cens);status=np.where(t<=cens,j,0)
    return z,a,x,status

def design(z,a):
    z1=z[:,0];z2=z[:,1];return np.column_stack([a,z1,z2,a*z1,a*z2]).astype(float)

def fit_cause(x,status,X,cause):
    ev=(status==cause).astype(int)
    fit=PHReg(x,X,status=ev,ties='breslow').fit(disp=0)
    if not np.all(np.isfinite(fit.params)): raise ValueError('Cox nonfinite params')
    # Independently construct baseline Breslow dN(t) / sum_{risk} exp(X beta).
    ix=np.argsort(x,kind='mergesort'); sx=x[ix]; ex=ev[ix]; risk=np.exp(X[ix] @ fit.params)
    unique, starts, counts=np.unique(sx,return_index=True,return_counts=True)
    nevents=np.add.reduceat(ex,starts)
    denom=np.cumsum(risk[::-1])[::-1][starts]
    sel=nevents>0
    tt=unique[sel]; dh=nevents[sel]/denom[sel]
    return fit.params,tt,dh,fit.llf

def fit_predict_qq(z,a,x,status,ztest):
    X=design(z,a); f1=fit_cause(x,status,X,1); f2=fit_cause(x,status,X,2)
    ts=np.unique(np.r_[f1[1][f1[1]<=L],f2[1][f2[1]<=L]])
    increments=[]
    for fit in [f1,f2]:
        increments.append(np.bincount(np.searchsorted(ts,fit[1][fit[1]<=L]),weights=fit[2][fit[1]<=L],minlength=len(ts)))
    # Two treatments and same ztest; schedule hits all events through L.
    Xtest=np.vstack([design(ztest,np.zeros(len(ztest))),design(ztest,np.ones(len(ztest)))])
    scales=[np.exp(Xtest@f[0]) for f in [f1,f2]]
    survive=np.ones(len(Xtest)); f1cif=np.zeros(len(Xtest));qall=np.full(len(Xtest),L); q1=np.full(len(Xtest),L)
    for j,t in enumerate(ts):
        d1=increments[0][j]*scales[0];d2=increments[1][j]*scales[1];tot=d1+d2
        oldall=1-survive;oldf1=f1cif.copy(); dm=survive*(-np.expm1(-tot)); frac=np.divide(d1,tot,out=np.zeros_like(d1),where=tot>0)
        f1cif+=dm*frac;survive*=np.exp(-tot)
        qal=(qall==L)&(1-survive>=TAUALL)&(oldall<TAUALL)
        qon=(q1==L)&(f1cif>=TAU1)&(oldf1<TAU1)
        qall[qal]=t;q1[qon]=t
    nt=len(ztest)
    qall=np.column_stack([qall[:nt],qall[nt:]])
    q1=np.column_stack([q1[:nt],q1[nt:]])
    eligible=qall>=qall.max(axis=1,keepdims=True)-DELTA-1e-12
    best=np.max(np.where(eligible,q1,-np.inf),axis=1)
    tie=eligible & (q1>=best[:,None]-1e-12)
    best_all=np.max(np.where(tie,qall,-np.inf),axis=1)
    tie &= qall>=best_all[:,None]-1e-12
    trt=np.where(tie[:,1]&~tie[:,0],1,0).astype(int)
    return trt, {'cox1_beta':f1[0].tolist(),'cox2_beta':f2[0].tolist(),'baseline_events1':len(f1[1]),'baseline_events2':len(f2[1]),'candidate_both_pct':float(100*np.mean(eligible.all(axis=1)))}

def main():
    rows=[];audits=[]
    substreams=np.random.SeedSequence(BASE_SEED).spawn(20)
    for rep in range(REPS):
        test_rng=np.random.default_rng(substreams[rep])
        ztest=np.column_stack([test_rng.uniform(-1,1,N_TEST),test_rng.binomial(1,.5,N_TEST)])
        _coin=test_rng.binomial(1,.5,N_TEST)
        for k,m in enumerate(['M1','M2']):
            rng=np.random.default_rng(np.random.SeedSequence([TRAIN_SEED,rep,k]))
            z,a,x,status=make_sample(rng,m,N_TRAIN)
            h=hazards(ztest,m);v=truth(h)
            d,diag=fit_predict_qq(z,a,x,status,ztest)
            def take(key):return v[key][np.arange(len(d)),d]
            row={'mechanism':m,'rep':rep+1,'method':'QQ_Cox','treat1_pct':float(100*d.mean()),'qall_month':float(12*take('qall').mean()),'q1_month':float(12*take('q1').mean()),'rmet_month':float(12*take('rmet').mean()),'f1_pct':float(100*take('f1').mean()),'f2_pct':float(100*take('f2').mean())}
            rows.append(row)
            audits.append({'mechanism':m,'rep':rep+1,'realized_censor_pct':float(100*np.mean(status==0)),'n1':int((status==1).sum()),'n2':int((status==2).sum()),'train_sha256':hashlib.sha256(np.column_stack([z,a,x,status]).tobytes()).hexdigest(),'eval_z_sha256':hashlib.sha256(ztest.tobytes()).hexdigest(),'recommended_q1_unreachable_pct':float(100*np.mean(take('unreach_q1'))),**diag})
            print(m,rep+1,'valid',row,flush=True)
    df=pd.DataFrame(rows);df.to_csv(ROOT/'qq_replicate_results.csv',index=False);(ROOT/'qq_fit_audit.json').write_text(json.dumps(audits,indent=2,ensure_ascii=False),encoding='utf8')
    summary=df.groupby('mechanism').agg({k:['mean','std'] for k in df.columns[-6:]}).round(5)
    print(summary.to_string())
    manifest={'source':'2026-11-24 V8 frozen M1/M2 coefficients from past conversation','note':'Original V8 Oracle had no training events; new independent train samples generated from identical hazards. Only QQ fitted because R native tools unavailable.','reps':REPS,'n_train':N_TRAIN,'n_test':N_TEST,'test_seed':BASE_SEED,'train_seed':TRAIN_SEED,'p_all':TAUALL,'p1':TAU1,'L':L,'delta':DELTA,'censor_rate':.08,'python':sys.version,'numpy':np.__version__}
    (ROOT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    REPS=int(sys.argv[1]) if len(sys.argv)>1 else 2
    main()
