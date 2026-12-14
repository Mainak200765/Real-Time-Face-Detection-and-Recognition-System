import sys, time, json, argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import CFG, RESULTS, MODES, analyse, camera, load_gallery, np

def run(seconds,mode,tau):
    gallery,warnings = load_gallery()
    print(warnings)
    if not gallery[0]:
        sys.exit('Register a photo first.')
    cap = camera()
    frames = detected = granted = 0
    distances = []
    try:
        for _ in range(60):
            cap.read()
            time.sleep(.03)
        start = time.monotonic()
        while time.monotonic()-start < seconds:
            ok,img = cap.read()
            if not ok:
                raise RuntimeError('Camera read failed')
            rows,_ = analyse(img,gallery,mode,tau)
            frames += 1
            detected += bool(rows)
            granted += any(r[2]=='GRANT' for r in rows)
            distances.extend(r[3] for r in rows)
        elapsed = time.monotonic()-start
    finally:
        cap.release()
    return dict(frames=frames,frames_with_face=detected,granted_frames=granted,
                min_distance=min(distances,default=None),max_distance=max(distances,default=None),
                mean_distance=float(np.mean(distances)) if distances else None,
                ms_per_frame=1000*elapsed/frames,fps=frames/elapsed,mode=mode,threshold=tau)

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds',type=float,default=25)
    parser.add_argument('--mode',choices=MODES,default='raw')
    parser.add_argument('--threshold',type=float,default=CFG['threshold'])
    args = parser.parse_args()
    if args.seconds<=0:
        parser.error('Duration must be positive')
    output = json.dumps(run(args.seconds,args.mode,args.threshold),indent=2)
    RESULTS.mkdir(parents=True,exist_ok=True)
    (RESULTS/'live.json').write_text(output)
    print(output)
