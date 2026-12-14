import unittest, tempfile, csv
from unittest.mock import patch
from pathlib import Path
from engine import Journal, analyse, encode, np, decide, load_gallery, preprocess, CFG
from scripts.experiments import curve
from scripts.live_test import run

class Tests(unittest.TestCase):
    def setUp(self):
        self.gallery = (['a','b'],np.array([np.zeros(128),np.ones(128)]))

    def test_threshold(self):
        e = np.zeros(128)
        e[0] = .6
        self.assertEqual(decide(self.gallery,e,.6)[:2],('a','GRANT'))
        self.assertEqual(decide(self.gallery,e,.55)[:2],('Unknown','DENY'))

    def test_blank(self):
        self.assertEqual(encode(np.zeros((180,200,3),np.uint8))[0],[])

    def test_dark(self):
        self.assertEqual(preprocess(np.zeros((64,64,3),np.uint8),'auto')[1],'clahe')

    def test_noisy(self):
        img = np.random.default_rng(1).integers(30,255,(64,64,3),dtype=np.uint8)
        self.assertEqual(preprocess(img,'auto')[1],'nlm')

    def test_two_faces(self):
        with patch('engine.encode',return_value=([(2,3,4,1)]*2,[np.zeros(128),np.full(128,.5)],True)):
            rows,_ = analyse(np.zeros((120,160,3),np.uint8),self.gallery,'raw',.6)
            self.assertEqual([r[2] for r in rows],['GRANT','DENY'])

    def test_nonimage(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'README.md').touch()
            with self.assertRaises(ValueError):
                load_gallery(Path(folder))

    def test_cooldown(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(CFG,cooldown_seconds=5):
            log = Journal(Path(folder)/'logs')
            with patch('engine.time.monotonic',side_effect=[1,2,7]):
                for _ in range(3):
                    log.record('a','GRANT',.32)
            with next(log.folder.glob('*.csv')).open() as f:
                self.assertEqual(len(list(csv.reader(f))),3)

    def test_rates(self):
        rows,_ = curve([(0,0,.45),(1,0,.3)],[.61,.48])
        row = next(r for r in rows if r['threshold']==.6)
        self.assertEqual((row['far'],row['frr']),(.5,.5))

    @patch('scripts.live_test.time.sleep')
    @patch('scripts.live_test.camera')
    @patch('scripts.live_test.load_gallery')
    def test_live_black(self,load,cam,sleep):
        load.return_value = self.gallery,[]
        cam.return_value.read.return_value = True,np.zeros((240,320,3),np.uint8)
        result = run(.03,'raw',.6)
        self.assertEqual(result['granted_frames'],0)
        cam.return_value.release.assert_called_once()

class DashboardTests(unittest.TestCase):
    def test_frame_display_and_disconnect(self):
        from main import Console
        from unittest.mock import Mock
        ui = Console.__new__(Console)
        ui.root,ui.screen,ui.status,ui.log = Mock(),Mock(),Mock(),Mock()
        ui.buttons = []
        ui.cap = Mock()
        cam = ui.cap
        cam.read.side_effect = [(True,np.zeros((240,320,3),np.uint8)),(False,None)]
        ui.mode,ui.tau = Mock(),Mock()
        ui.mode.get.return_value='raw'
        ui.tau.get.return_value=.6
        ui.gallery = (['student'],np.zeros((1,128)))
        with patch('main.ImageTk.PhotoImage'),patch('main.messagebox.showerror') as err:
            ui.tick()
            err.assert_not_called()
            ui.screen.create_image.assert_called_once()
            ui.log.record.assert_not_called()
            ui.tick()
            err.assert_called_once()
            cam.release.assert_called_once()
            self.assertIsNone(ui.cap)
