import cv2
import time
from PIL import Image
import os
import numpy as np
from app.bioguard_inference import custom_annotate

def process_video(model, input_path, output_path, conf_threshold, progress_callback=None):
    """
    Process a video frame-by-frame using the YOLO11s model.
    Yields or calls back with progress updates to keep the UI responsive.
    """
    cap = cv2.VideoCapture(input_path)
    
    if not cap.isOpened():
        raise ValueError(f"Error opening video file {input_path}")
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Try avc1 for better browser compatibility, fallback to mp4v
    fourcc = cv2.VideoWriter_fourcc(*'mp4v') 
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    frame_count = 0
    species_stats = {} # {species: {'frames_detected': 0, 'detection_events': 0, 'conf_sum': 0.0}}
    
    start_time = time.time()
    
    device = '0' if next(model.parameters()).is_cuda else 'cpu'
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        
        # OpenCV reads in BGR, PIL expects RGB for our custom_annotate
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(frame_rgb)
        
        # Inference (disable verbose to prevent console spam)
        results = model.predict(pil_img, imgsz=640, conf=conf_threshold, device=device, verbose=False)
        result = results[0]
        
        detections = result.boxes
        
        frame_species_seen = set()
        for box in detections:
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            species_name = model.names[cls_id].capitalize()
            
            if species_name not in species_stats:
                species_stats[species_name] = {'frames_detected': 0, 'detection_events': 0, 'conf_sum': 0.0}
                
            species_stats[species_name]['detection_events'] += 1
            species_stats[species_name]['conf_sum'] += conf
            frame_species_seen.add(species_name)
            
        for sp in frame_species_seen:
            species_stats[sp]['frames_detected'] += 1
            
        # Annotate if detections exist
        if len(detections) > 0:
            annotated_pil = custom_annotate(pil_img, detections, model.names)
            annotated_frame = cv2.cvtColor(np.array(annotated_pil), cv2.COLOR_RGB2BGR)
        else:
            annotated_frame = frame
            
        out.write(annotated_frame)
        
        # Calculate processing FPS
        elapsed_time = time.time() - start_time
        processing_fps = frame_count / elapsed_time if elapsed_time > 0 else 0
        
        # Callback for UI updates (e.g. every 5 frames or at the end)
        if progress_callback and (frame_count % 5 == 0 or frame_count == total_frames):
            progress_callback(
                current_frame=frame_count,
                total_frames=total_frames,
                processing_fps=processing_fps,
                species_events=species_stats
            )
            
    cap.release()
    out.release()
    
    # Compute average confidence
    for sp in species_stats:
        if species_stats[sp]['detection_events'] > 0:
            species_stats[sp]['avg_conf'] = species_stats[sp]['conf_sum'] / species_stats[sp]['detection_events']
        else:
            species_stats[sp]['avg_conf'] = 0.0
    
    total_time = time.time() - start_time
    return species_stats, total_time, (frame_count / total_time if total_time > 0 else 0)

def get_video_info(input_path):
    """Retrieve basic video metadata."""
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        return None
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    
    duration = total_frames / fps if fps > 0 else 0
    
    return {
        "width": width,
        "height": height,
        "fps": round(fps, 2),
        "total_frames": total_frames,
        "duration_sec": round(duration, 2)
    }
