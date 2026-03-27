import cv2
import numpy as np
from ultralytics import YOLO
import time
import os

class SpeedMonitor:
    def __init__(self, model_path='yolov8n.pt', pixels_per_meter=None, calib_points=None, calib_width=9.0, calib_height=20.0, speed_multiplier=1.0, smoothing_alpha=0.2):
        """
        Initialize the Speed Monitor.
        :param calib_points: list of 4 points [(x1,y1), (x2,y2), (x3,y3), (x4,y4)] defining a rectangle on the ground.
        :param calib_width: Real-world width of that rectangle in meters.
        :param calib_height: Real-world height/length of that rectangle in meters.
        :param smoothing_alpha: 0.0 to 1.0. Lower values are smoother but slower to react.
        """
        print(f"Loading model: {model_path}")
        self.model = YOLO(model_path)
        self.track_history = {}  # Store {track_id: [ (x, y, timestamp), ... ]}
        self.speeds = {}         # Store {track_id: current_speed}
        self.vehicle_classes = [2, 3, 5, 7]
        self.speed_multiplier = speed_multiplier
        self.smoothing_alpha = smoothing_alpha
        
        self.calib_points = calib_points
        self.calib_width = calib_width
        self.calib_height = calib_height
        self.pixels_per_meter = pixels_per_meter
        self.M = None
        
        if calib_points is not None and len(calib_points) == 4:
            src_pts = np.float32(calib_points)
            # Map to a top-down rectangle
            dst_pts = np.float32([[0, 0], [calib_width, 0], [calib_width, calib_height], [0, calib_height]])
            self.M = cv2.getPerspectiveTransform(src_pts, dst_pts)
            print("Perspective calibration initialized.")
        elif pixels_per_meter:
            print(f"Using linear PPM calibration: {pixels_per_meter}")
        else:
            self.pixels_per_meter = 20.0
            print(f"No calibration provided. Using default fallback PPM: {self.pixels_per_meter}")

    def get_real_coords(self, x, y):
        """Convert pixel coords to real-world meters using perspective transform or PPM."""
        if self.M is not None:
            # Perspective warping for individual points
            px = np.array([[[x, y]]], dtype=np.float32)
            real_px = cv2.perspectiveTransform(px, self.M)
            return real_px[0][0][0], real_px[0][0][1]
        else:
            # Simple linear scaling
            return x / self.pixels_per_meter, y / self.pixels_per_meter

    def process_video(self, source_path, output_path='output.mp4', show=False):
        cap = cv2.VideoCapture(source_path)
        if not cap.isOpened():
            print(f"Error: Could not open video {source_path}")
            return

        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Define the codec and create VideoWriter object
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        print(f"Processing video: {source_path} ({width}x{height} at {fps} FPS)")
        
        frame_count = 0
        while cap.isOpened():
            success, frame = cap.read()
            if not success:
                break

            current_time = frame_count / fps
            
            # Predict and Track
            # classes=[2, 3, 5, 7] filters for cars, motorcycles, buses, and trucks
            results = self.model.track(frame, persist=True, classes=self.vehicle_classes, verbose=False)

            if results[0].boxes.id is not None:
                boxes = results[0].boxes.xywh.cpu().numpy()
                track_ids = results[0].boxes.id.int().cpu().tolist()
                cls_ids = results[0].boxes.cls.int().cpu().tolist()

                for box, track_id, cls_id in zip(boxes, track_ids, cls_ids):
                    x, y, w, h = box
                    # Use center-bottom of bounding box for ground position
                    ground_center = (float(x), float(y + h/2))
                    real_coords = self.get_real_coords(ground_center[0], ground_center[1])

                    # Update history
                    if track_id not in self.track_history:
                        self.track_history[track_id] = []
                    
                    self.track_history[track_id].append((real_coords, current_time))
                    
                    # Larger history window (30 frames) for better stability
                    if len(self.track_history[track_id]) > 30:
                        self.track_history[track_id].pop(0)

                    # Calculate Speed
                    if len(self.track_history[track_id]) > 5: # Need at least a few frames to start
                        p1, t1 = self.track_history[track_id][0]
                        p2, t2 = self.track_history[track_id][-1]
                        
                        # Real distance in meters
                        dist_meters = np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)
                        
                        # Time difference
                        dt = t2 - t1
                        
                        if dt > 0:
                            raw_speed_kph = (dist_meters / dt) * 3.6 * self.speed_multiplier
                            
                            # Low-pass filter for smoothing
                            if track_id in self.speeds:
                                prev_speed = self.speeds[track_id]
                                smoothed_speed = (self.smoothing_alpha * raw_speed_kph) + ((1 - self.smoothing_alpha) * prev_speed)
                                self.speeds[track_id] = smoothed_speed
                            else:
                                self.speeds[track_id] = raw_speed_kph

                    # Visualization
                    speed_text = f"ID: {track_id} {self.speeds.get(track_id, 0):.1f} km/h"
                    
                    # Draw bounding box
                    x1, y1 = int(x - w/2), int(y - h/2)
                    x2, y2 = int(x + w/2), int(y + h/2)
                    
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, speed_text, (x1, y1 - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # Draw calibration ROI for visual confirmation
            if self.calib_points:
                pts = np.array(self.calib_points, np.int32)
                pts = pts.reshape((-1, 1, 2))
                cv2.polylines(frame, [pts], True, (0, 255, 255), 2)
                
                # Optional: Draw a small top-down view for debugging
                debug_size = 200
                top_down = np.zeros((debug_size, debug_size, 3), dtype=np.uint8)
                # Map 0..calib_width to 0..debug_size and 0..calib_height to 0..debug_size
                sx = debug_size / 20.0 # Scale for viz (fixed at 20m for debug window)
                
                for tid, history in self.track_history.items():
                    if len(history) > 0:
                        pos = history[-1][0]
                        # Relative to ROI
                        vx = int(pos[0] * (debug_size / max(1, self.calib_width if self.calib_width else 10)))
                        vy = int(pos[1] * (debug_size / max(1, self.calib_height if self.calib_height else 20)))
                        if 0 <= vx < debug_size and 0 <= vy < debug_size:
                            cv2.circle(top_down, (vx, vy), 3, (0, 255, 0), -1)
                
                # Overlay debug view
                frame[0:debug_size, 0:debug_size] = top_down
                cv2.rectangle(frame, (0, 0), (debug_size, debug_size), (255, 255, 255), 1)
                cv2.putText(frame, "Top-Down View", (5, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

            # Write frame to output
            out.write(frame)
            
            if show:
                cv2.imshow("Speed Monitoring", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            frame_count += 1
            if frame_count % 100 == 0:
                print(f"Processed {frame_count} frames...")

        cap.release()
        out.release()
        cv2.destroyAllWindows()
        print(f"Processing finished. Output saved to {output_path}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=str, required=True, help="Path to input video file")
    parser.add_argument("--output", type=str, default="monitored_output.mp4", help="Path to output video file")
    # Perspective Calibration
    parser.add_argument("--calib-points", type=str, default=None, 
                        help="4 points defining ground rectangle: 'x1,y1 x2,y2 x3,y3 x4,y4'")
    parser.add_argument("--calib-width", type=float, default=9.0, help="Real width (meters) of ROI")
    parser.add_argument("--calib-height", type=float, default=20.0, help="Real height (meters) of ROI")
    
    # Simple PPM Calibration
    parser.add_argument("--ppm", type=float, default=None, help="Pixels Per Meter (linear fallback)")
    parser.add_argument("--road-width", type=float, default=9.0, help="Road width for auto-ppm calculation")
    parser.add_argument("--ref-pixels", type=int, default=None, help="Road width in pixels for auto-ppm")
    
    parser.add_argument("--speed-multiplier", type=float, default=1.0, 
                        help="Multiply final speed by this factor (e.g., 1.5 to increase speed by 50%)")
    
    parser.add_argument("--smoothing", type=float, default=0.2, 
                        help="Smoothing factor (0.0 to 1.0). Lower is smoother.")
    
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="YOLO model path")
    args = parser.parse_args()

    # Parse calib points if provided
    calib_pts = None
    if args.calib_points:
        try:
            pts_str = args.calib_points.split()
            calib_pts = [tuple(map(float, p.split(','))) for p in pts_str]
        except Exception as e:
            print(f"Error parsing calib-points: {e}. Format should be 'x1,y1 x2,y2 x3,y3 x4,y4'")

    # Fallback to PPM logic if no perspective points
    ppm = args.ppm
    if calib_pts is None and ppm is None:
        if args.ref_pixels:
            ppm = args.ref_pixels / args.road_width
        else:
            ppm = 20.0

    monitor = SpeedMonitor(
        model_path=args.model, 
        pixels_per_meter=ppm, 
        calib_points=calib_pts,
        calib_width=args.calib_width,
        calib_height=args.calib_height,
        speed_multiplier=args.speed_multiplier,
        smoothing_alpha=args.smoothing
    )
    monitor.process_video(args.source, args.output)
