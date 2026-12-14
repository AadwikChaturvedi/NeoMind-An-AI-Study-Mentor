# Emotion Detector

## Overview

The Emotion Detector is NeoMind AI's webcam-based facial emotion detection and basic study-focus monitoring component. It uses a webcam frame to locate a face, classifies a crop of the detected face with a trained PyTorch CNN, and tracks simple focus-related signals from whether a face remains visible.

Emotion labels are supplementary information. They are not used to calculate the focus state, focus score, or distraction count.

The component has two ways to run:

- **Standalone detector:** `monitor.py` opens a local OpenCV window for webcam inference and displays the emotion prediction and focus-monitor output.
- **NeoMind integration:** the reusable `MonitoringService` is called by the FastAPI monitoring routes. It publishes status and a webcam preview for the study timer and supplies monitoring metrics that are saved with study sessions and used by Analytics.

Training is separate from inference. Starting NeoMind or starting a monitoring session does not train the model.

## Architecture

The high-level flow is:

```text
Webcam
   ↓
Face Detection
   ↓
Face Crop
   ↓
Emotion Model
   ↓
Focus Monitoring
   ↓
NeoMind API
   ↓
Study Session / Analytics
```

The focus monitor receives the face-detected signal alongside the optional emotion label. It uses face visibility and elapsed time—not the emotion prediction—to update focus state and metrics.

## Files

| File or folder | Purpose |
|---|---|
| `train.py` | Explicit training entry point. Loads images arranged in emotion-class subfolders, trains the CNN, evaluates it on a validation split, and saves the best checkpoint. It runs only when invoked directly. |
| `model.py` | Defines the CNN, training and inference transforms, device selection, checkpoint save/load functions, and webcam-frame preprocessing. Importing it does not train or access the dataset. |
| `monitor.py` | Standalone webcam inference program. Loads the saved checkpoint, detects the largest face, classifies its crop, updates a `FocusMonitor`, and displays the results in an OpenCV window. Press `q` to quit. |
| `face_detector.py` | Uses OpenCV's bundled frontal-face Haar cascade to detect face boxes and crop a face from a BGR frame. The boxes are sorted largest first. |
| `focus_monitor.py` | Tracks face visibility, focus state, distraction count, total distraction time, monitored time, and the heuristic focus score. It has no OpenCV or PyTorch dependency. |
| `monitoring/monitoring_service.py` | Reusable threaded webcam monitoring service used by NeoMind. It owns camera capture, runs face detection and optional emotion inference, updates focus metrics, and publishes JPEG preview frames and status. |
| `monitoring/__init__.py` | Exposes `MonitoringService` from the monitoring package. |
| `models/trained_model.pth` | Trained model checkpoint used by default for inference. The checkpoint stores the model weights, class names, and image size. |
| `models/README.md` | Notes about the model checkpoint directory. |

## Model

### Framework and architecture

- **Framework:** PyTorch, with torchvision for image transforms and dataset loading.
- **Architecture:** a convolutional neural network (CNN) with three convolution/ReLU/max-pooling blocks followed by a fully connected classifier.
- **Default image size:** 64 × 64 pixels.
- **Default inference device:** CUDA when PyTorch reports it is available; otherwise CPU.

### Input format and preprocessing

The live pipeline starts with an OpenCV BGR webcam frame. After face detection, the selected face is cropped and passed through the same evaluation preprocessing used for model images:

1. Convert the BGR crop to RGB for image conversion.
2. Convert to grayscale with three output channels.
3. Resize to the checkpoint's image size (64 × 64 for the current default model).
4. Convert to a tensor.
5. Normalize using the ImageNet channel mean and standard deviation.
6. Add a batch dimension before inference.

The model therefore receives a normalized tensor with three channels, rather than the full webcam frame.

### Supported emotions / classes

Class names are **not hard-coded** in the inference code. They are read from the `class_names` value saved in the trained checkpoint. During training, torchvision's `ImageFolder` derives the class names from the dataset's immediate subfolder names.

Consequently, the exact labels supported by a particular checkpoint are the labels stored in that checkpoint. The training dataset must contain at least two class folders. Do not assume that a label list from an older dataset or an earlier training run applies to the current checkpoint.

### Model file location

The default checkpoint path is:

```text
Emotion_Detector/models/trained_model.pth
```

This file is present in the repository. The checkpoint contains `model_state`, `class_names`, and `img_size`. If it is missing or invalid, inference reports the loading problem; it does not silently start training.

## Running the Detector

Run commands from the project root unless a step says otherwise.

### 1. Install dependencies

The root `requirements.txt` includes the project's FastAPI dependencies and the detector's PyTorch, torchvision, and OpenCV dependencies. Install them in the project's virtual environment:

```powershell
python -m pip install -r requirements.txt
```

The face detector uses OpenCV's Haar cascade data bundled with OpenCV. The project pins `opencv-python<5`.

### 2. Train the model

Training data must use the torchvision `ImageFolder` layout: the directory passed as `--data-dir` directly contains one subfolder per emotion class, and each class folder contains its images.

Example layout:

```text
Emotion_Detector/
    data/
        Class_A/
            image_001.jpg
            ...
        Class_B/
            image_001.jpg
            ...
```

Replace the example class-folder names with the actual classes in your dataset.

Run training:

```powershell
cd Emotion_Detector
python train.py --data-dir ./data
```

The defaults are 30 epochs, batch size 32, learning rate 0.001, and validation split 0.2. Optional arguments include `--epochs`, `--batch-size`, `--lr`, `--val-split`, `--num-workers`, `--seed`, `--patience`, and `--output`.

The best checkpoint by validation accuracy is saved to `models/trained_model.pth` by default. Training occurs only when `train.py` is executed; it is not part of application startup or monitoring startup.

### 3. Run standalone webcam monitoring

From the `Emotion_Detector` directory:

```powershell
python monitor.py
```

Optional arguments:

```powershell
python monitor.py --model ./models/trained_model.pth --camera 0
python monitor.py --min-face 25
python monitor.py --distraction-threshold 5
```

The standalone program detects and classifies the largest face in each frame. If no face is found, it skips emotion classification for that frame and continues running. Press `q` in the OpenCV window to exit.

### 4. Integrate with NeoMind

The FastAPI application imports the reusable service through `backend/app/services/monitoring_manager.py`. The API routes are registered by `backend/app/main.py`.

Start the application from the project root:

```powershell
python -m uvicorn app.main:app --reload --app-dir backend
```

The monitoring endpoints are:

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/monitor/start` | Requests that the webcam monitoring worker starts. |
| `GET` | `/monitor/status` | Returns the latest camera, face, emotion, focus, and distraction status. |
| `GET` | `/monitor/preview` | Streams the monitor's latest webcam frames as an MJPEG preview while monitoring is running. |
| `POST` | `/monitor/stop` | Stops monitoring and releases the camera. |

The study timer can request monitoring when a session starts. It polls the status endpoint, and when the session ends it stops monitoring, retrieves the final metrics, and submits the session to `POST /sessions`. If camera monitoring is unavailable, the timer itself continues; the session can still be saved with monitoring metrics empty or unavailable.

Saved monitoring fields include whether monitoring was enabled/available, the last face/emotion/focus state, monitor focus score, monitor distraction count, total distraction time, and total monitored time. The Analytics service prefers monitoring metrics for monitored sessions and retains the existing fields for sessions without monitoring.

## Focus Monitoring

### Observable signals

The current focus monitor uses one primary observable signal:

- **Face visible:** the face detector found a face in the current webcam frame.
- **Face absent:** the face detector did not find a face in the current frame.

The integrated monitoring service requests at most one face per frame; the face detector sorts detections by area, so the largest detected face is selected. A temporary face absence is treated as a grace period rather than an immediate distraction.

### States and threshold

The default distraction threshold is **3 seconds** of continuous face absence:

- `focused`: a face is currently detected.
- `no_face`: no face is detected, but the continuous absence is shorter than the threshold.
- `distracted`: the continuous absence has reached the threshold.

A continuous absence increments `distraction_count` once, not once per frame. Time from the threshold crossing onward contributes to `total_distraction_time`. The threshold can be configured when constructing the service or using `--distraction-threshold` with the standalone monitor.

### Focus score

The score is a transparent prototype heuristic:

```text
focus_score = 100 × (1 − total_distraction_time / total_monitored_time)
```

It is clamped to the range 0–100. Short face absences that do not cross the distraction threshold do not add to distraction time.

**This focus score is not a scientifically validated measurement of attention, concentration, learning, or productivity.** Being visible to a camera does not prove that someone is studying, and looking away from the screen does not necessarily mean that someone is distracted. Emotion predictions do not affect this score or the distraction calculations.

## Limitations

- **Lighting:** histogram equalization is applied to the grayscale image used for face detection, but very poor, uneven, or backlighting conditions can still reduce detection reliability and emotion-model quality.
- **Camera quality and resolution:** low-resolution, noisy, blurred, or compressed frames can make faces harder to detect and classify.
- **Face positioning:** the Haar cascade is for frontal faces. Strong side profiles, large head tilts, looking down, or a face outside the frame may be reported as no face.
- **Multiple people:** the integrated monitoring service processes only the largest detected face. It does not track or identify multiple students.
- **Model accuracy:** predictions depend on the training data, its class balance and quality, and how closely real webcam images match that data. The class label is a model prediction, not a verified emotional state.
- **False positives and negatives:** face detection may miss a visible face or detect a non-face pattern; emotion predictions can also be incorrect or uncertain.
- **Emotion stability:** the integrated service uses a short rolling vote and a confidence threshold to reduce rapid label changes. This does not guarantee correct predictions.
- **Focus-monitor interpretation:** camera visibility is only a rough proxy. Reading a book beside the screen, taking notes, or briefly looking away can be counted as face absence; looking at the camera does not establish engagement.
- **CPU performance:** face detection and CNN inference run locally. Performance depends on the computer, camera frame size, and available CPU/GPU resources. On a CPU-only machine, processing may be slower or less frequent.
- **Camera availability:** another application holding the webcam, missing camera permissions, or a disconnected camera can prevent monitoring from starting. The study timer can continue without camera monitoring.

