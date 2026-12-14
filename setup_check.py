"""One-command installation and checks. Keep all packages local."""
import os, sys, subprocess, shutil, venv
from pathlib import Path

root = Path(__file__).resolve().parent
env = root/'.venv'
exe = env/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
os.chdir(root)
if sys.version_info[:2] != (3,12) or sys.maxsize < 2**32:
    sys.exit('Install 64-bit Python 3.12 including Tcl/Tk, then restart.')
try:
    import tkinter
except ImportError:
    sys.exit('Install Tcl/Tk with Python. Ubuntu: sudo apt install python3-tk python3-venv')
for folder in ['upstream/people','upstream/logs','docs/results']:
    Path(folder).mkdir(parents=True,exist_ok=True)
for tool in ['git','cmake','gcc']:
    print(tool, shutil.which(tool) or 'optional, using binary dependencies')
if not exe.exists():
    venv.create(env,with_pip=True)

def run(*args):
    subprocess.check_call([str(exe),*args])

probe = """import cv2, numpy, PIL, tkinter, face_recognition, face_recognition_models as m
from pathlib import Path
assert len(list((Path(m.__file__).parent/'models').glob('*.dat'))) >= 4
"""
if subprocess.call([str(exe),'-c',probe],stderr=subprocess.DEVNULL):
    run('-m','pip','install','-r','requirements.txt')
    # dlib-bin supplies the dlib import. Avoid pip building a second dlib.
    run('-m','pip','install','--no-deps','face-recognition==1.3.0')
    run('-c',probe)
print('Imports and four dlib model files checked.',flush=True)
if '--research' in sys.argv:
    run('-m','pip','install','scikit-learn==1.7.2','matplotlib==3.10.7')
elif '--test' in sys.argv:
    run('-m','unittest','-v')
else:
    run('main.py',*sys.argv[1:])
