# Computer vision in the active pipeline

A digital RGB image is an array of pixel intensities. Pillow decodes bytes, checks dimensions and type, applies EXIF orientation and converts RGB. NumPy supplies the array for dlib and the vector arithmetic for matching. `extract_faces` uses dlib indirectly through `face_recognition`. OpenCV appears in the legacy `utils.py:119–169` quality helper for grayscale and Laplacian variance, outside the canonical pipeline. Old MediaPipe browser templates remain historical. The new browser camera collects a frame for the server.

1. Detection finds bounding boxes. dlib's HOG method summarizes edge directions in small windows and scores them with a linear classifier over scales. One can detect a face without knowing the person.
2. The small five-landmark default locates stable eye/nose geometry. dlib uses those points to align the crop to a standard orientation. The code does not calculate landmarks manually.
3. A pretrained ResNet-style metric network turns the crop into 128 numbers. A descriptor is the network's inference output. Enrollment stores a reference and changes no weights. The optional dependency CNN detector, larger landmark model and OpenCV quality score are outside the active path.
4. `closest_face` subtracts vectors, calculates each Euclidean distance, chooses the smallest and accepts it at or below 0.6. In two dimensions `(1, 2)` and `(4, 6)` are distance 5. The gallery is sorted by employee number so equal distances choose the earlier entry. This prototype has no separate ambiguity or liveness check. A detector score or L2 distance is not calibrated confidence.
5. Enrollment and attendance require exactly one detection. Analysis can display many, including Unknown. Empty gallery, unknown match, invalid image, and zero/multiple faces have separate conditions. Fake descriptors are confined to tests. The native model was exercised on a blank synthetic image. No real subject or benchmark performance was evaluated.

Complexity for F probe faces, N enrolled references and D=128 is `O(FND)` matching time plus decoding and inference. Gallery storage in memory is `O(ND)`. Trace an attempt and a successful check-in to explain why only one creates an attendance event.

Read upstream for library behavior. [dlib detection](https://dlib.net/face_detector.py.html), [face_recognition API](https://face-recognition.readthedocs.io/en/latest/_modules/face_recognition/api.html), [dlib metric model](https://dlib.net/dnn_face_recognition_ex.cpp.html).
