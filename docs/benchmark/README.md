# Measurement notes

These are fresh runs of this project's scripts on Linux x64 with Python 3.12. The archived JSON joins the timing and sweep sections of a local still-photo run with the LFW section of a separate benchmark run. No reference-report values were used to populate the output.

The timing and sweep input was the bundled scikit-image sample astronaut.png cropped to its top 340 rows and leftmost 380 columns. To recreate that input with scikit-image installed separately, save the following crop as probe.png and pass that image to the photo experiment.

    import cv2
    from skimage import data
    cv2.imwrite('probe.png', cv2.cvtColor(data.astronaut()[:340,:380], cv2.COLOR_RGB2BGR))

The LFW run used scikit-learn's fetch_lfw_people. Only aggregate results are included. No face photos or embeddings are distributed. Runtime varies by machine and load. The stored-photo benchmark does not establish live-camera speed. A webcam and Windows display were unavailable in the test environment. The GUI frame update and disconnection paths used simulated camera and widget objects.

## Software used

- numpy 2.2.6
- opencv-python 4.11.0.86
- dlib-bin 19.24.6
- face-recognition 1.3.0
- face-recognition-models 0.3.0
- scikit-learn 1.7.2
- matplotlib 3.10.7
- Pillow 11.3.0
