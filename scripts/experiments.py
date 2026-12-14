"""Chapter 7 evaluation. No live biometric data is transmitted."""
import sys, json, argparse, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import RESULTS, encode, best, read, fr, np, cv2, preprocess, clahe, denoise

def summary(data):
    return {'mean':float(np.mean(data)) if data else None,
            'std':float(np.std(data)) if data else None}

def one(img):
    vectors = encode(img)[1]
    return vectors[0] if len(vectors)==1 else None

def sweep(img,quick=False):
    small = cv2.resize(img,(0,0),fx=.5,fy=.5)
    ref = one(small)
    if ref is None:
        raise ValueError('Need exactly one visible face at half size.')
    rows = []
    for beta in ([1] if quick else [1,.5,.3,.15,.08]):
        for sigma in ([0] if quick else [0,10,25,40]):
            trials = 5 if sigma else 1
            for mode in ('raw','clahe','nlm','both'):
                ds = []
                for seed in range(trials):
                    noise = np.random.default_rng(seed).normal(0,sigma,small.shape)
                    degraded = np.clip(small*beta+noise,0,255).astype('uint8')
                    e = one(preprocess(degraded,mode)[0])
                    if e is not None:
                        ds.append(float(np.linalg.norm(ref-e)))
                rows.append(dict(beta=beta,sigma=sigma,mode=mode,trials=trials,detected=len(ds),**summary(ds)))
            print('Finished brightness',beta,'noise',sigma,flush=True)
    return rows

def timing(img,n=20):
    frame = cv2.resize(img,(640,480))
    img = cv2.resize(frame,(320,240))
    rgb = cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
    boxes = fr.face_locations(rgb)
    if len(boxes)!=1:
        raise ValueError('Timing needs one detectable face at 320 x 240. Choose a closer portrait.')
    tasks = {'clahe':lambda:clahe(img),'nlm':lambda:denoise(img),
             'hog':lambda:fr.face_locations(rgb),'encoder':lambda:fr.face_encodings(rgb,boxes),
             'raw':lambda:encode(img),'both':lambda:encode(denoise(clahe(img)))}
    times = {}
    for key,task in tasks.items():
        samples = []
        for _ in range(n):
            start = time.perf_counter()
            task()
            samples.append(1000*(time.perf_counter()-start))
        times[key] = summary(samples)
        times[key]['fps'] = 1000/times[key]['mean']
    return {'repetitions':n,'units':'ms','stages':times}

def curve(genuine,impostors):
    rows = []
    for i in range(6,17):
        tau = i/20
        frr = sum(k!=truth or d>tau for truth,k,d in genuine)/len(genuine)
        far = sum(d<=tau for d in impostors)/len(impostors)
        rows.append(dict(threshold=tau,frr=frr,far=far))
    eer = None
    for a,b in zip(rows,rows[1:]):
        u,v = a['frr']-a['far'],b['frr']-b['far']
        if u>=0>=v:
            weight = u/(u-v) if u!=v else 0
            eer = dict(threshold=a['threshold']+.05*weight,rate=a['far']+weight*(b['far']-a['far']))
            break
    return rows,eer

def lfw():
    from sklearn.datasets import fetch_lfw_people
    data = fetch_lfw_people(min_faces_per_person=20,resize=1.0,color=True,funneled=True)
    rng = np.random.default_rng(0)
    ids = rng.permutation(np.unique(data.target))[:50]
    if len(ids)<50:
        raise ValueError('Need at least 50 eligible identities')
    train,probes = [],[]
    for k,label in enumerate(ids):
        idx = rng.permutation(np.flatnonzero(data.target==label))
        if k<30:
            train.append((k,idx[0]))
            probes.extend((k,i) for i in idx[1:11])
        else:
            probes.extend((k,i) for i in idx[:5])
    def vector(i,mode):
        img = data.images[i]
        img = np.clip(img*(255 if img.max()<=1 else 1),0,255).astype('uint8')
        img = cv2.resize(cv2.cvtColor(img,cv2.COLOR_RGB2BGR),(0,0),fx=2,fy=2)
        boxes,vec,hit = encode(preprocess(img,mode)[0],fallback=True)
        largest = max(range(len(boxes)),key=lambda j:(boxes[j][2]-boxes[j][0])*(boxes[j][1]-boxes[j][3]))
        return vec[largest],hit
    gallery = ([k for k,_ in train],np.array([vector(i,'raw')[0] for _,i in train]))
    output = {}
    for mode in ('raw','both'):
        genuine,impostors,hits = [],[],0
        for j,(key,i) in enumerate(probes):
            e,hit = vector(i,mode)
            hits += int(hit)
            k,d = best(gallery,e)
            if key<30:
                genuine.append((key,k,d))
            else:
                impostors.append(d)
            if (j+1)%50==0:
                print(mode,j+1,'of',len(probes),flush=True)
        rows,eer = curve(genuine,impostors)
        output[mode] = dict(seed=0,identities=len(data.target_names),images=len(data.target),
                            gallery=len(train),genuine=len(genuine),impostors=len(impostors),
                            detector_hit_rate=hits/len(probes),mean_genuine=float(np.mean([g[2] for g in genuine])),
                            mean_impostor=float(np.mean(impostors)),curve=rows,eer=eer)
    return output

def plot(output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax = plt.subplots(figsize=(8,5))
    for mode,style in [('raw','-'),('both','--')]:
        rows = output[mode]['curve']
        for metric,color in [('far','#bf422c'),('frr','#145597')]:
            ax.plot([r['threshold'] for r in rows],[r[metric]*100 for r in rows],style,
                    color=color,label=f'{mode} {metric.upper()}')
    ax.set(xlabel='Distance threshold',ylabel='Error rate (%)',title='LFW open-set identification')
    ax.legend()
    ax.grid(alpha=.2)
    fig.tight_layout()
    fig.savefig(RESULTS/'error_rates.png',dpi=160)
    plt.close(fig)

if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--photo',type=Path)
    p.add_argument('--lfw',action='store_true')
    p.add_argument('--quick',action='store_true')
    args = p.parse_args()
    if not args.photo and not args.lfw:
        p.error('Supply --photo PATH and/or --lfw')
    RESULTS.mkdir(exist_ok=True,parents=True)
    dest = RESULTS/('quick.json' if args.quick else 'results.json')
    result = {}
    def save():
        dest.write_text(json.dumps(result,indent=2,allow_nan=False))
        print('Saved',dest,flush=True)
    if args.photo:
        img = read(args.photo)
        result['timing'] = timing(img,1 if args.quick else 20)
        save()
        result['sweep'] = sweep(img,args.quick)
        save()
    if args.lfw:
        result['lfw'] = lfw()
        save()
        plot(result['lfw'])
