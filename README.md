# CCTV Car Speed Monitoring 🚗💨

This project provides a robust solution for monitoring vehicle speeds from CCTV footage using **YOLOv8** for object detection and tracking, combined with **Perspective Transform** for high-accuracy speed estimation.

## 🌟 Features

- **Multi-Vehicle Detection**: Detects and tracks Cars, Motorcycles, Buses, and Trucks.
- **High-Accuracy Speed Estimation**: Uses 4-point perspective transform to map pixel displacement to real-world meters.
- **Top-Down Debug View**: Includes a visual overlay showing the top-down mapping of tracked vehicles for calibration verification.
- **Smoothing & Tuning**: Built-in speed smoothing (Low-pass filter) and customizable speed multipliers.
- **Video Output**: Saves processed videos with bounding boxes, IDs, and speed labels.

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# .\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Run with Default Settings

```bash
python speed_monitor.py --source sample_video.mp4
```

## 🛠️ Calibration Guide

For accurate results, you **must** calibrate the system for your specific camera angle.

### Step 1: Get Perspective Points
Use the helper script to select 4 points on the ground that form a rectangle in the real world (e.g., a specific lane segment).
```bash
python get_points.py --source sample_video.mp4
```
*Click order: **Top-Left ➔ Top-Right ➔ Bottom-Right ➔ Bottom-Left***. The coordinates will print in your terminal.

### Step 2: Run with Calibration
Replace the coordinates and dimensions below with your actual values:
```bash
python speed_monitor.py --source sample_video.mp4 \
  --calib-points "450,300 800,300 1100,700 200,700" \
  --calib-width 3.5 \
  --calib-height 15.0
```
* `--calib-width`: Real-world width of the rectangle in meters.
* `--calib-height`: Real-world length of the rectangle in meters.

## ⚙️ Configuration Parameters

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `--source` | *Required* | Path to input video file. |
| `--output` | `monitored_output.mp4` | Path for the processed output video. |
| `--model` | `yolov8n.pt` | YOLOv8 model (n, s, m, l, x). |
| `--calib-points` | `None` | 4 points for perspective: `"x1,y1 x2,y2 x3,y3 x4,y4"`. |
| `--calib-width` | `9.0` | Real-world width of the ROI (meters). |
| `--calib-height` | `20.0` | Real-world height/length of the ROI (meters). |
| `--smoothing` | `0.2` | Smoothing factor (0.0-1.0). Lower = smoother. |
| `--speed-multiplier`| `1.0` | Fine-tune the final speed calculation. |

## 📖 Detailed Tutorial
For a step-by-step walkthrough on how to get the most out of this project, check out our **[TUTORIAL.md](./TUTORIAL.md)**.

## 🛡️ License
MIT License - See [LICENSE](LICENSE) for details. (Or specify your preferred license)
