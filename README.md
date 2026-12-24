# Smart Traffic Light

English | [Türkçe](README.tr.md)

A low-cost traffic light prototype that stops the cars only when someone is waiting to cross. An ESP32 camera streams live video, two YOLO models watch the pedestrian area and the light, and the board changes the signal on request.

<p align="center">
  <img src="https://github.com/user-attachments/assets/2356ccc0-f8f5-4b63-9d39-028eb0b53cb5" alt="Setup with the ESP32 camera, traffic light module, crosswalk and toy cars, each part labelled" width="850" />
</p>

## How it works

1. The ESP32 camera on a Deneyap board sends an MJPEG stream over the local network.
2. One YOLO model detects the pedestrian, here a toy figure. A second model classifies the light as red, yellow, green or off.
3. When a pedestrian is found and the light is confirmed green, the Python app sends a `/pedestrian` request to the ESP32 over its REST API.
4. The ESP32 finishes the minimum green time, switches to yellow and then red, and holds red long enough to cross.
5. The light then returns to its normal cycle.

<p align="center">
  <img src="https://github.com/user-attachments/assets/0a8ce7fa-b190-4a13-9cd0-a49a5801d5e9" alt="Live view with boxes around the traffic light and the pedestrian, next to the request log" width="850" />
</p>

## Features

- Reads and shows the ESP32 camera stream in real time
- Detects objects with [Ultralytics YOLO](https://github.com/ultralytics/ultralytics)
- Includes a labelling tool for building your own dataset by drawing boxes with the mouse
- Augments images with Albumentations
- Combines several datasets in one training configuration

## Files

| File | What it does |
| --- | --- |
| `live_combined_test.py` | Main script: detects pedestrians and classifies the light in the selected area, live |
| `live_person_detection.py` | Detects people only, live |
| `camera_test.py` | Connects to the camera and shows the stream |
| `label_images.py` | Opens raw images and saves the boxes you draw in YOLO format |
| `augment_dataset.py` | Flips, rotates and changes the brightness and contrast of labelled images |
| `augment_classification.py` | Splits the light color dataset into train, validation and test sets and augments it |
| `combined.yaml` | Joins several datasets in one training and validation setup |
| `CameraWebServer/` | ESP32 board code: camera stream, light timing and the REST API |

`color_detection.py`, `pedestrian_detection.py` and `roi_selector.py` are empty placeholders for planned modules.

## Setup

You need Python 3.10 or newer. The commands below are for Windows PowerShell.

```powershell
git clone https://github.com/SelimAltn/TrafficLightProject.git
cd TrafficLightProject
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install ultralytics opencv-python numpy albumentations
```

If PowerShell blocks the activation script, run `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` once and try again.

The datasets and trained weights are not in this repository because of their size. To run the live scripts, train your own models and place the weights here:

```
runs\person_deneyap_final\weights\best.pt
runs\traffic_light_classifier\weights\best.pt
```

The camera can get a new IP address each time it joins a network. Read the current one from the board's Serial Monitor and set it in `ESP32_IP` at the top of the script you want to run.

## Usage

```powershell
python camera_test.py              # check the camera connection
python live_combined_test.py       # run the full system
python live_person_detection.py    # run person detection only
python label_images.py             # label raw images
python augment_dataset.py          # augment the labelled dataset
```

## More images

<p align="center">
  <img src="https://github.com/user-attachments/assets/21643539-e4ba-4413-9b79-d9722426d471" alt="Physical prototype with the road model, pedestrian figure, traffic light, ESP32 board and camera" width="500" />
</p>
<p align="center"><i>The physical prototype</i></p>

<p align="center">
  <img src="https://github.com/user-attachments/assets/112c8945-3fae-4c38-822d-bdf14cd91173" alt="Toy pedestrian detected by the YOLO model, with a box and a confidence score" width="700" />
</p>
<p align="center"><i>A pedestrian detection test</i></p>
