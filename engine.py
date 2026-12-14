"""Shared steps for the GUI, live benchmark and stored-image experiments."""
import csv, json, time, re
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np
import face_recognition as fr

ROOT = Path(__file__).resolve().parent
PEOPLE = ROOT/'upstream/people'
LOGS = ROOT/'upstream/logs'
RESULTS = ROOT/'docs/results'
CFG = json.loads((ROOT/'settings.json').read_text())
MODES = ('raw','clahe','nlm','both','auto')
if CFG['mode'] not in MODES or not 0 < CFG['threshold'] <= 1 or CFG['cooldown_seconds'] < 0:
    raise ValueError('Check settings.json')

def clahe(img):
    lab = cv2.cvtColor(img,cv2.COLOR_BGR2LAB)
    lab[:,:,0] = cv2.createCLAHE(3.0,(8,8)).apply(lab[:,:,0])
    return cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)

def denoise(img):
    return cv2.fastNlMeansDenoisingColored(img,None,7,7,7,21)

def preprocess(img, mode):
    if mode == 'auto':
        light = cv2.cvtColor(img,cv2.COLOR_BGR2LAB)[:,:,0]
        hp = cv2.Laplacian(light,cv2.CV_32F)
        noise = np.median(np.abs(hp-np.median(hp))) / (0.67449*np.sqrt(20))
        dark = light.mean() < CFG['dark_below']
        noisy = noise >= CFG['noise_above']
        mode = 'clahe' if dark and not noisy else 'nlm' if noisy and not dark else 'raw'
    if mode in ('clahe','both'):
        img = clahe(img)
    if mode in ('nlm','both'):
        img = denoise(img)
    return img, mode

def encode(img, fallback=False):
    rgb = cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
    boxes = fr.face_locations(rgb,model='hog')
    detected = bool(boxes)
    if fallback and not boxes:  # Only for already cropped LFW faces
        h,w = img.shape[:2]
        boxes = [(0,w-1,h-1,0)]
    return boxes, fr.face_encodings(rgb,boxes), detected

def read(path):
    return cv2.cvtColor(fr.load_image_file(str(path)),cv2.COLOR_RGB2BGR)

def load_gallery(folder=PEOPLE):
    folder.mkdir(parents=True,exist_ok=True)
    names, vectors, warnings = [], [], []
    for p in sorted(folder.iterdir()):
        if p.suffix.lower() not in ('.jpg','.jpeg','.png','.bmp') or not p.is_file():
            raise ValueError(f'Move non-image file out of people: {p.name}')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,47}',p.stem) or p.stem.lower() in ['unknown']+[n.lower() for n in names]:
            raise ValueError('Use one unique ID per file, e.g. Mainak.jpg. Check '+p.name)
        try:
            _,vec,_ = encode(read(p))
            if len(vec)!=1:
                raise ValueError(f'{len(vec)} faces, need one')
        except Exception as exc:
            warnings.append(f'{p.name}: {exc}')
            continue
        names.append(p.stem)
        vectors.append(vec[0])
    return (names,np.asarray(vectors)),warnings

def best(gallery,e):
    names, vectors = gallery
    if not names:
        return 'Unknown',float('inf')
    distances = np.linalg.norm(vectors-e,axis=1)
    k = int(np.argmin(distances))
    return names[k],float(distances[k])

def decide(gallery,e,tau):
    name,d = best(gallery,e)
    return (name,'GRANT',d) if d<=tau else ('Unknown','DENY',d)

def analyse(frame,gallery,mode,tau):
    small = cv2.resize(frame,(0,0),fx=.5,fy=.5)
    img,used = preprocess(small,mode)
    boxes,vectors,_ = encode(img)
    rows = [(box,*decide(gallery,e,tau)) for box,e in zip(boxes,vectors)]
    return rows,used

class Journal:
    def __init__(self,folder=LOGS):
        self.folder = folder
        folder.mkdir(parents=True,exist_ok=True)
        self.last = {}

    def record(self,name,decision,d):
        now = time.monotonic()
        if now-self.last.get(name,float('-inf')) < CFG['cooldown_seconds']:
            return
        dt = datetime.now()
        file = self.folder/f'{dt:%Y-%m-%d}.csv'
        with file.open('a',encoding='utf8',newline='') as f:
            writer = csv.writer(f)
            if not f.tell():
                writer.writerow(['timestamp','name','decision','distance'])
            writer.writerow([dt.isoformat(timespec='seconds'),name,decision,f'{d:.4f}'])
        self.last[name] = now

def camera():
    cap = cv2.VideoCapture(CFG['camera'])
    if not cap.isOpened():
        cap.release()
        raise RuntimeError('Camera unavailable. Close other camera apps or edit camera in settings.json.')
    cap.set(3,640)
    cap.set(4,480)
    return cap
