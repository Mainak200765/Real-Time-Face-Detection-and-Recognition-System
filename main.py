import sys, os, subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from PIL import Image, ImageTk
from engine import CFG, LOGS, PEOPLE, Journal, MODES, analyse, camera, cv2, encode, load_gallery, read, re

NAVY,BLUE,RED,GREEN = '#102b41','#1461bd','#af2d29','#00724d'

def open_folder(folder):
    if os.name=='nt':
        os.startfile(str(folder))
    else:
        subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(folder)])

class Console:
    def __init__(self,root):
        self.root = root
        self.cap = self.job = None
        self.log = Journal()
        root.title('Face Access Control  |  Local demonstration')
        root.configure(bg='#eef3f7',padx=16,pady=12)
        root.protocol('WM_DELETE_WINDOW',self.close)
        root.bind('<Escape>',lambda _: self.stop())
        tk.Label(root,text='Face Access Control',font=('Segoe UI',20,'bold'),fg=NAVY,
                 bg='#eef3f7').grid(row=0,column=0,sticky='w',pady=8)
        self.people = tk.Label(root,bg='#eef3f7',fg=NAVY)
        self.people.grid(row=0,column=1)
        self.screen = tk.Canvas(root,width=640,height=480,bg=NAVY,highlightthickness=0)
        self.screen.grid(row=1,column=0)
        panel = tk.Frame(root,bg='white',padx=14,pady=12)
        panel.grid(row=1,column=1,padx=(12,0),sticky='ns')
        for label in ['Preprocessing','Distance threshold']:
            tk.Label(panel,text=label,bg='white',fg=NAVY).pack(anchor='w')
            if label=='Preprocessing':
                self.mode = ttk.Combobox(panel,values=MODES,state='readonly',width=21)
                self.mode.set(CFG['mode'])
                self.mode.pack(pady=(3,12))
            else:
                self.tau = tk.DoubleVar(value=CFG['threshold'])
                tk.Scale(panel,variable=self.tau,from_=.3,to=.8,resolution=.01,
                         orient='horizontal',length=180,bg='white',highlightthickness=0).pack()
        self.buttons = []
        for title,fn in [('Start live recognition',self.start),('Stop camera',self.stop),
                         ('Register photo',self.register),('Open people folder',lambda:open_folder(PEOPLE)),
                         ('Reload people',self.reload),('Open daily logs',lambda:open_folder(LOGS))]:
            button = tk.Button(panel,text=title,command=fn,relief='flat',pady=7,
                               bg=BLUE if not self.buttons else '#e9f1f9',
                               fg='white' if not self.buttons else NAVY,font=('Segoe UI',10))
            button.pack(fill='x',pady=5)
            self.buttons.append(button)
        self.status = tk.Label(root,bg='#eef3f7',fg=NAVY,font=('Segoe UI',12,'bold'),wraplength=850)
        self.status.grid(row=2,column=0,columnspan=2,pady=9,sticky='w')
        self.stop()
        self.reload()

    def stop(self):
        if self.job is not None:
            self.root.after_cancel(self.job)
        if self.cap is not None:
            self.cap.release()
        self.cap = self.job = None
        for i,b in enumerate(self.buttons):
            b.config(state='disabled' if i==1 else 'normal')
        self.screen.delete('all')
        self.screen.create_text(320,240,text='Camera off',fill='white',font=('Segoe UI',18))
        self.status.configure(text='Ready  •  Press Escape to stop the camera',fg=NAVY)

    def close(self):
        self.stop()
        self.root.destroy()

    def reload(self):
        self.gallery = None
        try:
            self.gallery,warnings = load_gallery()
            self.people.configure(text=f'{len(self.gallery[0])} enrolled')
            if warnings:
                messagebox.showwarning('Skipped photos','\n'.join(warnings))
            self.status.config(text=', '.join(self.gallery[0]) or 'Register a clear photo of one consenting participant.',fg=NAVY)
            return bool(self.gallery[0])
        except Exception as exc:
            self.people.config(text='Gallery unavailable')
            messagebox.showerror('Check people folder',str(exc))
            return False

    def register(self):
        path = filedialog.askopenfilename(filetypes=[('Face photo','*.jpg *.jpeg *.png *.bmp')])
        if not path:
            return
        name = simpledialog.askstring('Enrolment','Unique name or ID, for example Mainak')
        if not name:
            return
        if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9 _-]{0,47}',name) or name.lower()=='unknown' or any(p.stem.lower()==name.lower() for p in PEOPLE.iterdir()):
            return messagebox.showerror('Invalid name','Choose a new ID beginning with a letter or digit.')
        if not messagebox.askyesno('Local storage','Does the person agree to save their photo and log recognition events?'):
            return
        try:
            img = read(path)
            if len(encode(img)[0])!=1:
                raise ValueError('Select a photo with exactly one clear face.')
            with (PEOPLE/(name+'.png')).open('xb') as f:
                f.write(cv2.imencode('.png',img)[1].tobytes())
            self.reload()
        except Exception as exc:
            messagebox.showerror('Registration failed',str(exc))

    def start(self):
        if not self.reload():
            return
        try:
            self.cap = camera()
            for i,b in enumerate(self.buttons):
                b.config(state='normal' if i in (1,5) else 'disabled')
            self.tick()
        except Exception as exc:
            self.stop()
            messagebox.showerror('Camera',str(exc))

    def tick(self):
        self.job = None
        try:
            ok,img = self.cap.read()
            if not ok:
                raise RuntimeError('Camera disconnected. Check permissions and camera index.')
            rows,mode = analyse(img,self.gallery,self.mode.get(),self.tau.get())
            labels = []
            for (t,r,b,l),name,decision,d in rows:
                color = (55,190,75) if decision=='GRANT' else (45,45,235)
                cv2.rectangle(img,(2*l,2*t),(2*r,2*b),color,2)
                cv2.putText(img,f'{name} {d:.3f}',(2*l,max(20,2*t-6)),0,.58,color,2)
                labels.append(f'{decision}  {name}')
                self.log.record(name,decision,d)
            text = '   |   '.join(labels) or 'Waiting for a face'
            ink = RED if any(row[2]=='DENY' for row in rows) else GREEN if rows else NAVY
            self.status.config(text=f'{text}    •    {mode.upper()}',fg=ink)
            picture = Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
            picture.thumbnail((640,480))
            self.image = ImageTk.PhotoImage(picture)
            self.screen.delete('all')
            self.screen.create_image(320,240,image=self.image)
            self.job = self.root.after(10,self.tick)
        except Exception as exc:
            self.stop()
            messagebox.showerror('Recognition stopped',str(exc))

if __name__=='__main__':
    if '--check' in sys.argv:
        Journal()
        gallery,warnings = load_gallery()
        print('Enrolled:',gallery[0], 'Warnings:',warnings)
        cap = camera()
        try:
            for _ in range(15):
                ok,img = cap.read()
            if not ok or img.mean()<3:
                sys.exit('Camera frame missing or dark.')
            print('Camera delivers frames:',img.shape)
        finally:
            cap.release()
    else:
        root = tk.Tk()
        Console(root)
        root.mainloop()
