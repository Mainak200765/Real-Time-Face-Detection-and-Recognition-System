# Mainak • Real-time face detection and recognition for access control

A local classroom demonstration based on the supplied project report. It makes an on-screen decision for each detected face. No lock, relay or physical door is connected.

## Start on Windows 11

1. Install 64-bit Python 3.12 including pip, Tcl/Tk and the Python launcher. Extract the ZIP to a new writable folder, for example D:\Mainak. Leave the previous FaceAccess project separate.
2. Double-click run.bat in the folder containing setup_check.py. The first launch needs internet for dependencies and the pretrained models. Leave the terminal open while installation runs.
3. Click Register photo. Choose a clear, front-facing photograph with exactly one face. Enter Mainak or another unique ID and confirm consent. Alternatively place Mainak.jpg in upstream/people and click Reload people. Use one photo per person. Do not put notes or subfolders there.
4. Click Start live recognition. A green box means GRANT. Red means DENY. A smaller distance means a closer match. Every face is considered independently. A blank scene produces no grant.
5. Press Escape or Stop camera. Open daily logs to inspect the CSV. To remove a user, delete their photo from the people folder and reload. Historical events remain until you delete the CSV files.

From PowerShell in the extracted folder you can also run

    .\run.bat

If the terminal opens one level above Mainak, use

    .\Mainak\run.bat

### Controls

The default threshold is 0.60, as in the report. A lower threshold is stricter. The on-screen slider changes only the current session. Edit settings.json while closed to persist defaults. Camera index 0 selects the default camera. Try 1 for a second webcam. Logs use local time, a five-second cooldown per displayed name, and one daily CSV. All unknown faces share the Unknown cooldown.

| Mode | What happens after resizing the frame to half width and height |
|---|---|
| raw | No filters |
| clahe | Local contrast enhancement in LAB, clip limit 3, grid 8 by 8 |
| nlm | OpenCV coloured non-local means, strengths 7 and 7, windows 7 and 21 |
| both | CLAHE followed by NLM |
| auto | Estimate mean LAB lightness and high-pass noise. Apply CLAHE for dark clean frames, NLM for noisy bright frames, otherwise raw |

The automatic defaults of 80 for lightness and 12 for noise are implementation choices. These values and the five-second cooldown are adjustable. Choose raw to compare directly with the report's baseline. NLM can reduce frame rate considerably.

## Checks and experiments

Use the commands below one at a time in the same folder. Close the desktop window before running a camera check. The test runner and camera diagnostics are separate.

    .\run.bat --test
    .\run.bat --check

The first runs automated tests. The second loads the gallery and tests the camera. On normal launch the camera is opened on demand so that registration works without it. Invalid photos are reported and skipped. A non-image in people blocks recognition until removed.

### Webcam test, section 7.6

Register one person and run the following while looking at the camera. There is a 60-frame exposure warm-up before the 25-second measurement. The script prints statistics and saves docs/results/live.json. It does not save video.

    .\.venv\Scripts\python.exe scripts\live_test.py --seconds 25 --mode raw

### Chapter 7 research

For a quick test substitute your own file name if needed. This writes quick.json. The face must be detectable both at half size and in the resized timing frame.

    .\.venv\Scripts\python.exe scripts\experiments.py --photo upstream\people\Mainak.png --quick

For the complete study install the optional research packages once, then run the experiment. The first LFW request downloads the public dataset into scikit-learn's local cache. Allow time and disk space for the download and CPU processing. No enrolled photos are sent to the dataset server.

    .\run.bat --research
    .\.venv\Scripts\python.exe scripts\experiments.py --photo upstream\people\Mainak.png --lfw

To run only the local photo study omit --lfw. For LFW alone omit --photo and the photo path. Each run replaces results.json with that run's measurements. Copy previous results first if needed. LFW also produces error_rates.png. The scripts never copy published numbers into new outputs.

- Timing uses 20 repetitions per stage on a 320 by 240 frame derived from a resized photo.
- The sweep evaluates 5 brightness factors, 4 noise levels and 4 preprocessing modes. Noise-free cases use one trial and noisy cases use five. Null means no usable detection. These are variations of one photo, not accuracy estimates.
- LFW uses the funneled colour crops, at least 20 images per identity, seed 0, 30 gallery identities, 300 genuine and 100 stranger probes. Each crop is enlarged twofold. The largest detected face is used. Only this cropped benchmark uses the entire image box if detection fails. Raw gallery embeddings remain fixed across probe modes.
- FRR includes an incorrect identity or a distance above threshold for a genuine probe. FAR counts stranger probes accepted at or below threshold. Rates in JSON are fractions. EER uses linear interpolation between grid points if a crossing exists.

## Files

| Path | Purpose |
|---|---|
| run.bat and setup_check.py | Create .venv, install packages, check imports and four model files |
| requirements.txt | Base dependency pins. The launcher installs face-recognition 1.3.0 separately with --no-deps to use the dlib-bin wheel |
| main.py | Tkinter dashboard, enrollment and live display |
| engine.py | Photo loading, detection, encoding, preprocessing, decision rule and daily logs |
| settings.json | Startup defaults |
| upstream/people and upstream/logs | Local enrollment photos and CSV files |
| scripts/experiments.py and scripts/live_test.py | Stored image and live evaluations |
| test_project.py | Automated tests |
| docs/results | Local experimental outputs |
| docs/REPORT_ALIGNMENT.md | Differences and submission guidance |

## Troubleshooting

- If Python is missing or the wrong version launches, check py -3.12 -V. Use a fresh folder without an old .venv.
- A pkg_resources deprecation warning from face_recognition_models is expected. The setup pins setuptools below 81.
- For an unavailable camera, close other camera programs, allow Windows desktop camera access and check the index in settings.json.
- On Linux with Python 3.12, Tk and venv installed, launch with python3.12 setup_check.py. Replace .venv\Scripts\python.exe with .venv/bin/python in research commands. This build targets Windows x64 and Linux x64. Other platforms may need different dlib packages.
- The first startup may download more than 100 MB. If a download fails, restore the connection and rerun the launcher.

## Privacy and limitations

Use consenting participants only. Photos and event logs are unencrypted. There is no admin login or liveness detection. A photo can be accepted. A single mistaken frame can produce a grant. No face is a waiting state. There is no collective door decision for a group. Do not use for physical access or submit personal photos, logs or the virtual environment. Delete local photos, logs and any copies when no longer needed.

## Included measurements

See docs/benchmark/results.md for the supplied measured run and docs/REPORT_ALIGNMENT.md for report changes. The archived benchmark is separate from the docs/results folder used by your own experiments. After running a new experiment, produce a Markdown table with this command.

    .\.venv\Scripts\python.exe scripts\summary.py
