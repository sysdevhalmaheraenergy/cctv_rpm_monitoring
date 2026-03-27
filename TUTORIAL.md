# Step-by-Step Tutorial: CCTV Car Speed Monitoring

This guide will walk you through setting up and using the CCTV Car Speed Monitoring tool for the first time.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Step 1: Installation](#step-1-installation)
3. [Step 2: Preparing Your Video](#step-2-preparing-your-video)
4. [Step 3: Finding Calibration Points](#step-3-finding-calibration-points)
5. [Step 4: Running the Speed Monitor](#step-4-running-the-speed-monitor)
6. [Step 5: Tuning for Accuracy](#step-5-tuning-for-accuracy)

---

## Prerequisites
- Python 3.8+
- A CCTV video file (e.g., `.mp4`, `.avi`) showing a road surface.
- (Optional) A GPU for faster processing (YOLOv8 will use it automatically if available).

## Step 1: Installation
Clone the repository and install the required Python packages:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Step 2: Preparing Your Video
Ensure your video has a clear view of the road. Vehicles should ideally be moving across or towards/away from the camera. The more "flat" the road appears (less perspective distortion), the easier it is to calibrate.

## Step 3: Finding Calibration Points
To measure speed accurately, we need to know how many meters correspond to a certain number of pixels. We use **Perspective Transform** for this.

1. Run the `get_points.py` script:
   ```bash
   python get_points.py --source your_video.mp4
   ```
2. A window will open showing the first frame of your video.
3. Click 4 points on the ground to form a rectangle. **The order matters**:
   - **Click 1**: Top-Left corner of your rectangle.
   - **Click 2**: Top-Right corner.
   - **Click 3**: Bottom-Right corner.
   - **Click 4**: Bottom-Left corner.
4. After clicking 4 points, the coordinates will be printed in your terminal. Copy them!

> [!TIP]
> Use road markings (like lane lines or crosswalks) as your reference rectangle if you know their real-world dimensions.

## Step 4: Running the Speed Monitor
Now, use those coordinates to run the main script. You also need to provide the **real-world width and height** of the rectangle you just clicked.

```bash
python speed_monitor.py --source your_video.mp4 \
  --calib-points "x1,y1 x2,y2 x3,y3 x4,y4" \
  --calib-width 3.75 \
  --calib-height 20.0
```
*   `--calib-width`: Width of the lane/rectangle (e.g., standard lane is ~3.75m).
*   `--calib-height`: Length of the rectangle (e.g., distance between two poles is 20m).

## Step 5: Tuning for Accuracy

### Top-Down Debug View
When you run the script, look at the top-left corner of the output window. You'll see a small **Top-Down View**. 
- If the green dots move in a straight line, your calibration is good.
- If they move in a curve or "jump" around, you might need to re-pick your calibration points.

### Smoothing
If the speed readings are "jittery", increase the smoothing:
```bash
python speed_monitor.py ... --smoothing 0.1
```
*(Lower values = more smoothing)*

### Speed Multiplier
If the speed is consistently too low or too high (e.g., you know the cars are going 60 but it says 40), use the multiplier:
```bash
python speed_monitor.py ... --speed-multiplier 1.5
```

---
Happy Monitoring! 🛡️
