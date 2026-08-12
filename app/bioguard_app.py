import streamlit as st
import torch
from ultralytics import YOLO
import time
from PIL import Image, ImageDraw, ImageFont
import os
import uuid
import datetime
import pandas as pd
from app import bioguard_video
from app import bioguard_database
from app import bioguard_conservation
from app import bioguard_reports
import cv2

# Initialize database
bioguard_database.init_db()

# Must be the first Streamlit command
st.set_page_config(
    page_title="BioGuard | Wildlife Monitoring",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for a professional, research-oriented dark theme
st.markdown("""
    <style>
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
        font-family: 'Inter', 'Segoe UI', sans-serif;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .metric-card {
        background-color: #1A1C23;
        border: 1px solid #2D313A;
        border-radius: 8px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
        transition: transform 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
    }
    .metric-title {
        font-size: 13px;
        color: #8B949E;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        font-weight: 600;
        margin-bottom: 8px;
    }
    .metric-value {
        font-size: 36px;
        font-weight: 700;
        color: #2EA043;
        line-height: 1.2;
    }
    th {
        background-color: #1A1C23 !important;
        color: #FAFAFA !important;
        font-weight: 600 !important;
    }
    td {
        background-color: #0E1117 !important;
        color: #C9D1D9 !important;
    }
    .stButton>button {
        width: 100%;
        border-radius: 6px;
        font-weight: 600;
        background-color: #2EA043;
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        transition: background-color 0.2s ease;
    }
    .stButton>button:hover {
        background-color: #238636;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

def create_metric_card(title, value):
    return f"""
    <div class="metric-card">
        <div class="metric-title">{title}</div>
        <div class="metric-value">{value}</div>
    </div>
    """

def custom_annotate(image_pil, detections, names):
    """Draws custom professional bounding boxes and labels."""
    img = image_pil.copy()
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.truetype("arial.ttf", max(14, int(img.width / 50)))
    except IOError:
        font = ImageFont.load_default()
        
    for box in detections:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        
        species = names[cls_id].capitalize()
        label = f"{species} {conf * 100:.1f}%"
        
        color = (46, 160, 67) # Greenish
        thickness = max(2, int(img.width / 300))
        
        draw.rectangle([x1, y1, x2, y2], outline=color, width=thickness)
        
        # Text background
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        
        label_y = y1 - th - 5 if y1 - th - 5 > 0 else y1 + 5
        
        draw.rectangle([x1, label_y, x1 + tw + 6, label_y + th + 6], fill=color)
        draw.text((x1 + 3, label_y + 1), label, fill=(255, 255, 255), font=font)
        
    return img

@st.cache_resource(show_spinner="Loading YOLO11s model into memory...")
def load_model():
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_path = os.path.join(PROJECT_ROOT, "models", "bioguard_yolo11s_best.pt")
    device = '0' if torch.cuda.is_available() else 'cpu'
    
    if not os.path.exists(model_path):
        st.error(f"Model checkpoint not found at: {model_path}")
        st.stop()
        
    model = YOLO(model_path)
    return model, device

def main():
    model, device = load_model()
    
    with st.sidebar:
        st.title("🐾 BioGuard")
        
        st.markdown("---")
        app_mode = st.radio("Navigation", ["Image Analysis", "Camera-Trap Batch Analysis", "Video Analysis", "Live Camera Monitoring", "Monitoring Dashboard"])
        st.markdown("---")
        
        st.subheader("Model Information")
        st.markdown(f"""
        - **Model:** YOLO11s
        - **Supported Species:** {len(model.names)}
        - **Input Resolution:** 640 × 640
        - **Device:** `{'GPU (CUDA)' if device == '0' else 'CPU'}`
        """)
        st.markdown("---")
        st.subheader("Detection Settings")
        conf_threshold = st.slider(
            "Confidence Threshold", 
            min_value=0.0, 
            max_value=1.0, 
            value=0.50, 
            step=0.05,
            help="Minimum confidence score required to detect an animal."
        )
        
    if app_mode in ["Image Analysis", "Camera-Trap Batch Analysis", "Video Analysis", "Live Camera Monitoring"]:
        st.title("BioGuard")
        st.markdown("<h3 style='color: #8B949E; margin-top: -15px; font-weight: 400;'>AI-Powered Wildlife Species Detection</h3>", unsafe_allow_html=True)
        st.markdown("BioGuard utilizes a lightweight YOLO11s model for automated wildlife detection, balancing high accuracy with edge-ready efficiency.")
        st.write("")
    
    if app_mode == "Image Analysis":
        col_m1, col_m2, col_m3 = st.columns(3)
        
        with col_m1:
            metric_animals = st.empty()
            metric_animals.markdown(create_metric_card("Animals Detected", "-"), unsafe_allow_html=True)
        with col_m2:
            metric_species = st.empty()
            metric_species.markdown(create_metric_card("Species Identified", "-"), unsafe_allow_html=True)
        with col_m3:
            metric_time = st.empty()
            metric_time.markdown(create_metric_card("Inference Time", "-"), unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("Image Detection")
        
        uploaded_file = st.file_uploader("Upload an image for analysis...", type=['jpg', 'jpeg', 'png', 'webp'])
        
        if uploaded_file is not None:
            image = Image.open(uploaded_file).convert("RGB")
            
            st.markdown("### Detection Result")
            img_col1, img_col2 = st.columns(2)
            
            with img_col1:
                st.image(image, caption="Original Image", use_container_width=True)
                
            with img_col2:
                result_placeholder = st.empty()
                result_placeholder.info("Click 'Analyze Wildlife' to process this image.")
            
            st.write("")
            analyze_col1, analyze_col2, analyze_col3 = st.columns([1, 2, 1])
            with analyze_col2:
                if st.button("Analyze Wildlife", type="primary", use_container_width=True):
                    st.session_state.analyze_clicked = True
                    st.session_state.image_session_id = str(uuid.uuid4())
            
            if st.session_state.get("analyze_clicked", False):
                with st.spinner("Processing image through YOLO11s..."):
                    start_time = time.time()
                    results = model.predict(image, imgsz=640, conf=conf_threshold, device=device, verbose=False)
                    inference_time = (time.time() - start_time) * 1000
                    
                    result = results[0]
                    detections = result.boxes
                    num_animals = len(detections)
                    
                    annotated_image = custom_annotate(image, detections, model.names)
                    result_placeholder.image(annotated_image, caption="Annotated Result", use_container_width=True)
                    
                    species_count = {}
                    table_data = []
                    alert_species = set()
                    
                    for box in detections:
                        cls_id = int(box.cls[0].item())
                        conf = float(box.conf[0].item())
                        coords = box.xyxy[0].tolist()
                        
                        species_name = model.names[cls_id]
                        species_count[species_name] = species_count.get(species_name, 0) + 1
                        
                        cons_info = bioguard_conservation.get_conservation_info(species_name)
                        if cons_info['alert_required']:
                            alert_species.add(species_name.capitalize())
                            
                        table_data.append({
                            "Species": species_name.capitalize(),
                            "Confidence": f"{conf * 100:.1f}%",
                            "Conservation Status": cons_info['status'],
                            "Bounding Box": f"[{coords[0]:.1f}, {coords[1]:.1f}, {coords[2]:.1f}, {coords[3]:.1f}]"
                        })
                        
                    unique_species = len(species_count)
                    
                    metric_animals.markdown(create_metric_card("Animals Detected", str(num_animals)), unsafe_allow_html=True)
                    metric_species.markdown(create_metric_card("Species Identified", str(unique_species)), unsafe_allow_html=True)
                    metric_time.markdown(create_metric_card("Inference Time", f"{inference_time:.1f} ms"), unsafe_allow_html=True)
                    
                    # Log to database
                    if 'image_session_id' in st.session_state:
                        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        db_detections = [{'species': d['Species'].lower(), 'confidence': float(d['Confidence'].strip('%'))/100.0} for d in table_data]
                        bioguard_database.log_image_analysis(st.session_state.image_session_id, timestamp, uploaded_file.name, db_detections)
                        
                    st.markdown("---")
                    
                    if num_animals == 0:
                        st.info("No animals were detected in this image. Try lowering the confidence threshold or uploading a different image.")
                    else:
                        st.success(f"Detection Complete! Found {num_animals} animal(s) across {unique_species} species.")
                        
                        if alert_species:
                            st.error(f"🚨 **Conservation Alert:** Detected threatened species: {', '.join(alert_species)}")
                            
                        res_col1, res_col2 = st.columns([1, 2])
                        with res_col1:
                            st.markdown("#### Detection Summary")
                            for sp, count in species_count.items():
                                st.write(f"- **{sp.capitalize()}**: {count}")
                                
                        with res_col2:
                            st.markdown("#### Detailed Results")
                            st.table(table_data)
        else:
            st.session_state.analyze_clicked = False

    elif app_mode == "Camera-Trap Batch Analysis":
        col_m1, col_m2, col_m3 = st.columns(3)
        
        with col_m1:
            metric_batch_images = st.empty()
            metric_batch_images.markdown(create_metric_card("Total Images", "-"), unsafe_allow_html=True)
        with col_m2:
            metric_batch_species = st.empty()
            metric_batch_species.markdown(create_metric_card("Species Observed", "-"), unsafe_allow_html=True)
        with col_m3:
            metric_batch_events = st.empty()
            metric_batch_events.markdown(create_metric_card("Detection Events", "-"), unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("Batch Image Processing")
        
        uploaded_files = st.file_uploader("Upload multiple images...", type=['jpg', 'jpeg', 'png', 'webp'], accept_multiple_files=True)
        
        if uploaded_files:
            st.write(f"**{len(uploaded_files)} images selected.**")
            
            analyze_bcol1, analyze_bcol2, analyze_bcol3 = st.columns([1, 2, 1])
            with analyze_bcol2:
                if st.button("Analyze Batch", type="primary", use_container_width=True):
                    st.session_state.analyze_batch_clicked = True
                    st.session_state.batch_session_id = str(uuid.uuid4())
            
            if st.session_state.get("analyze_batch_clicked", False):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                total_files = len(uploaded_files)
                images_with_detections = 0
                images_without_detections = 0
                batch_species_stats = {}
                batch_alert_species = set()
                
                st.markdown("### Per-Image Results")
                results_container = st.container()
                
                for i, file in enumerate(uploaded_files):
                    status_text.text(f"Processing image {i+1} of {total_files}: {file.name}")
                    
                    image = Image.open(file).convert("RGB")
                    results = model.predict(image, imgsz=640, conf=conf_threshold, device=device, verbose=False)
                    detections = results[0].boxes
                    num_animals = len(detections)
                    
                    with results_container:
                        with st.expander(f"{file.name} - {'Detected' if num_animals > 0 else 'No detections'}", expanded=False):
                            if num_animals == 0:
                                images_without_detections += 1
                                st.info("No supported wildlife detected in this image.")
                                st.image(image, caption="Original Image", use_container_width=True)
                            else:
                                images_with_detections += 1
                                annotated_image = custom_annotate(image, detections, model.names)
                                st.image(annotated_image, caption="Annotated Result", use_container_width=True)
                                
                                img_species_set = set()
                                for box in detections:
                                    cls_id = int(box.cls[0].item())
                                    conf = float(box.conf[0].item())
                                    species_name = model.names[cls_id]
                                    img_species_set.add(species_name)
                                    
                                    if species_name not in batch_species_stats:
                                        batch_species_stats[species_name] = {'images_detected': 0, 'detection_events': 0, 'conf_sum': 0.0}
                                        
                                    batch_species_stats[species_name]['detection_events'] += 1
                                    batch_species_stats[species_name]['conf_sum'] += conf
                                    
                                    cons_info = bioguard_conservation.get_conservation_info(species_name)
                                    if cons_info['alert_required']:
                                        batch_alert_species.add(species_name.capitalize())
                                        
                                    st.write(f"- **{species_name.capitalize()}** (Conf: {conf*100:.1f}%) - Status: {cons_info['status']}")
                                    
                                for sp in img_species_set:
                                    batch_species_stats[sp]['images_detected'] += 1
                                    
                    progress_bar.progress((i + 1) / total_files)
                    
                status_text.text("Batch Processing Complete!")
                
                unique_species = len(batch_species_stats)
                total_events = sum(s['detection_events'] for s in batch_species_stats.values())
                
                metric_batch_images.markdown(create_metric_card("Total Images", str(total_files)), unsafe_allow_html=True)
                metric_batch_species.markdown(create_metric_card("Species Observed", str(unique_species)), unsafe_allow_html=True)
                metric_batch_events.markdown(create_metric_card("Detection Events", str(total_events)), unsafe_allow_html=True)
                
                # Log to database
                if 'batch_session_id' in st.session_state:
                    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    summary_list = []
                    for sp, stats in batch_species_stats.items():
                        summary_list.append({
                            'species': sp.lower(),
                            'images_detected': stats['images_detected'],
                            'detection_events': stats['detection_events'],
                            'avg_conf': stats['conf_sum'] / max(1, stats['detection_events'])
                        })
                    filename_label = f"Batch ({total_files} images)"
                    bioguard_database.log_batch_analysis(st.session_state.batch_session_id, timestamp, filename_label, summary_list)
                    
                st.markdown("---")
                st.success("Batch analysis completed successfully!")
                
                if batch_alert_species:
                    st.error(f"🚨 **Batch Conservation Alert:** Detected threatened species across batch: {', '.join(batch_alert_species)}")
                    
                st.info("💡 **Scientific Context:** Detection events represent individual bounding boxes across all images. If the same animal appears in multiple images, it will generate multiple detection events. These counts do not represent unique individual animals.")
                
                b_sum_col1, b_sum_col2 = st.columns(2)
                with b_sum_col1:
                    st.markdown("#### Batch Summary")
                    st.write(f"- **Total Images Processed:** {total_files}")
                    st.write(f"- **Images with Detections:** {images_with_detections}")
                    st.write(f"- **Images with NO Detections:** {images_without_detections}")
                with b_sum_col2:
                    st.markdown("#### Species Breakdown")
                    if unique_species == 0:
                        st.write("No wildlife detected in this batch.")
                    else:
                        for sp, stats in batch_species_stats.items():
                            cons_info = bioguard_conservation.get_conservation_info(sp)
                            st.write(f"- **{sp.capitalize()}** [{cons_info['status']}]: Found in {stats['images_detected']} images ({stats['detection_events']} events, avg conf: {(stats['conf_sum'] / max(1, stats['detection_events']))*100:.1f}%)")
        else:
            st.session_state.analyze_batch_clicked = False

    elif app_mode == "Video Analysis":
        col_m1, col_m2, col_m3 = st.columns(3)
        
        with col_m1:
            metric_species_video = st.empty()
            metric_species_video.markdown(create_metric_card("Species Detected", "-"), unsafe_allow_html=True)
        with col_m2:
            metric_events = st.empty()
            metric_events.markdown(create_metric_card("Detection Events", "-"), unsafe_allow_html=True)
        with col_m3:
            metric_fps = st.empty()
            metric_fps.markdown(create_metric_card("Processing FPS", "-"), unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("Video Detection")
        
        uploaded_video = st.file_uploader("Upload a video file for analysis...", type=['mp4', 'avi', 'mov'])
        
        if uploaded_video is not None:
            os.makedirs("bioguard_outputs", exist_ok=True)
            temp_input_path = os.path.join("bioguard_outputs", "temp_input.mp4")
            with open(temp_input_path, "wb") as f:
                f.write(uploaded_video.read())
                
            video_info = bioguard_video.get_video_info(temp_input_path)
            
            if video_info:
                st.markdown("#### Video Information")
                st.write(f"**Resolution:** {video_info['width']}x{video_info['height']} | **Duration:** {video_info['duration_sec']}s | **Total Frames:** {video_info['total_frames']} | **Original FPS:** {video_info['fps']}")
                
                st.write("")
                analyze_vcol1, analyze_vcol2, analyze_vcol3 = st.columns([1, 2, 1])
                with analyze_vcol2:
                    if st.button("Analyze Video", type="primary", use_container_width=True):
                        st.session_state.analyze_video_clicked = True
                        st.session_state.video_session_id = str(uuid.uuid4())
                        
                if st.session_state.get("analyze_video_clicked", False):
                    output_path = os.path.join("bioguard_outputs", "annotated_video.mp4")
                    
                    st.markdown("#### Processing Progress")
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    def update_progress(current_frame, total_frames, processing_fps, species_events):
                        progress = min(current_frame / total_frames, 1.0)
                        progress_bar.progress(progress)
                        status_text.text(f"Processing frame {current_frame}/{total_frames} (Processing FPS: {processing_fps:.1f})")
                        
                    with st.spinner("Processing video frames..."):
                        species_stats, total_time, avg_fps = bioguard_video.process_video(
                            model=model,
                            input_path=temp_input_path,
                            output_path=output_path,
                            conf_threshold=conf_threshold,
                            progress_callback=update_progress
                        )
                    
                    progress_bar.progress(1.0)
                    status_text.text("Processing Complete!")
                    
                    total_events = sum(s['detection_events'] for s in species_stats.values())
                    unique_species = len(species_stats)
                    
                    metric_species_video.markdown(create_metric_card("Species Detected", str(unique_species)), unsafe_allow_html=True)
                    metric_events.markdown(create_metric_card("Detection Events", str(total_events)), unsafe_allow_html=True)
                    metric_fps.markdown(create_metric_card("Avg Processing FPS", f"{avg_fps:.1f}"), unsafe_allow_html=True)
                    
                    # Log to database
                    if 'video_session_id' in st.session_state:
                        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        summary_list = []
                        for sp, stats in species_stats.items():
                            summary_list.append({
                                'species': sp.lower(),
                                'frames_detected': stats['frames_detected'],
                                'detection_events': stats['detection_events'],
                                'avg_conf': stats['avg_conf']
                            })
                        bioguard_database.log_video_analysis(st.session_state.video_session_id, timestamp, uploaded_video.name, summary_list)
                        
                    st.markdown("---")
                    st.success("Video processing completed successfully!")
                    
                    st.info("💡 **Note on Frame-Level Events:** The detection events listed below represent the number of times a species was detected across all frames. They do not represent unique individual animals, as the same animal may appear in multiple consecutive frames.")
                    
                    sum_col1, sum_col2 = st.columns(2)
                    with sum_col1:
                        st.markdown("#### Detection Events Summary")
                        if total_events == 0:
                            st.write("No animals detected in this video.")
                        else:
                            alert_species_video = set()
                            for sp, stats in species_stats.items():
                                cons_info = bioguard_conservation.get_conservation_info(sp)
                                if cons_info['alert_required']:
                                    alert_species_video.add(sp.capitalize())
                                    
                            if alert_species_video:
                                st.error(f"🚨 **Conservation Alert:** Detected threatened species: {', '.join(alert_species_video)}")
                                
                            for sp, stats in species_stats.items():
                                cons_info = bioguard_conservation.get_conservation_info(sp)
                                st.write(f"- **{sp.capitalize()}** [{cons_info['status']}]: {stats['frames_detected']} frames with detection ({stats['detection_events']} events, avg conf: {stats['avg_conf']*100:.1f}%)")
                                
                    with sum_col2:
                        st.markdown("#### Video Output")
                        st.write(f"**Processing Time:** {total_time:.2f} seconds")
                        
                        if os.path.exists(output_path):
                            with open(output_path, "rb") as file:
                                st.download_button(
                                    label="⬇️ Download Annotated Video",
                                    data=file,
                                    file_name="bioguard_annotated_video.mp4",
                                    mime="video/mp4",
                                    use_container_width=True
                                )
                            
                            try:
                                st.video(output_path)
                            except Exception:
                                st.warning("Browser cannot play this video codec directly. Please download the video to view the annotations.")
                                
                    if os.path.exists(temp_input_path):
                        os.remove(temp_input_path)
        else:
            st.session_state.analyze_video_clicked = False
            
    elif app_mode == "Live Camera Monitoring":
        col_m1, col_m2, col_m3 = st.columns(3)
        
        with col_m1:
            metric_species_live = st.empty()
            metric_species_live.markdown(create_metric_card("Species Detected", "-"), unsafe_allow_html=True)
        with col_m2:
            metric_events_live = st.empty()
            metric_events_live.markdown(create_metric_card("Detection Events", "-"), unsafe_allow_html=True)
        with col_m3:
            metric_fps_live = st.empty()
            metric_fps_live.markdown(create_metric_card("Live FPS", "-"), unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("Live Camera")
        
        col_ctrl1, col_ctrl2 = st.columns(2)
        with col_ctrl1:
            if st.button("Start Camera", type="primary", use_container_width=True):
                st.session_state.run_camera = True
                st.session_state.live_session_id = str(uuid.uuid4())
                st.session_state.live_species_stats = {}
                st.session_state.live_alerted_species = set()
                st.session_state.last_seen = {}
                st.session_state.live_session_logged = False
                st.rerun()
        with col_ctrl2:
            if st.button("Stop Camera", type="secondary", use_container_width=True):
                st.session_state.run_camera = False
                st.rerun()

        frame_placeholder = st.empty()
        alert_placeholder = st.empty()

        if st.session_state.get('run_camera', False):
            cap = cv2.VideoCapture(0)
            
            # Setup stats in memory
            stats = st.session_state.get('live_species_stats', {})
            last_seen = st.session_state.get('last_seen', {})
            alerted = st.session_state.get('live_alerted_species', set())
            session_id = st.session_state.get('live_session_id', str(uuid.uuid4()))
            
            try:
                last_inference_time = 0
                frame_count = 0
                start_time = time.time()
                
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret:
                        st.error("Failed to read from webcam.")
                        break
                    
                    frame_count += 1
                    current_time = time.time()
                    
                    # Convert to RGB for PIL / display
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    image_pil = Image.fromarray(frame_rgb)
                    
                    # 5 FPS inference throttle (0.2s)
                    if current_time - last_inference_time > 0.2:
                        last_inference_time = current_time
                        
                        results = model.predict(image_pil, imgsz=640, conf=conf_threshold, device=device, verbose=False)
                        result = results[0]
                        detections = result.boxes
                        
                        # Annotate
                        image_pil = custom_annotate(image_pil, detections, model.names)
                        
                        # Update stats
                        current_frame_species = set()
                        for box in detections:
                            cls_id = int(box.cls[0].item())
                            conf = float(box.conf[0].item())
                            species_name = model.names[cls_id]
                            
                            current_frame_species.add(species_name)
                            
                            if species_name not in stats:
                                stats[species_name] = {'frames_detected': 0, 'detection_events': 0, 'conf_sum': 0.0}
                                
                            stats[species_name]['frames_detected'] += 1
                            stats[species_name]['conf_sum'] += conf
                            
                            # Alert logic
                            cons_info = bioguard_conservation.get_conservation_info(species_name)
                            if cons_info['alert_required'] and species_name not in alerted:
                                alerted.add(species_name)
                                alert_placeholder.error(f"🚨 **Conservation Alert:** Detected threatened species: {species_name.capitalize()}")
                                
                        # Event grouping logic
                        for sp in stats.keys():
                            if sp in current_frame_species:
                                if sp not in last_seen or (frame_count - last_seen[sp]) > 30: # 30 frames gap = new event
                                    stats[sp]['detection_events'] += 1
                                last_seen[sp] = frame_count
                                
                        # Update metrics
                        total_events = sum(s['detection_events'] for s in stats.values())
                        unique_species = len(stats)
                        fps = frame_count / max(0.1, (current_time - start_time))
                        
                        metric_species_live.markdown(create_metric_card("Species Detected", str(unique_species)), unsafe_allow_html=True)
                        metric_events_live.markdown(create_metric_card("Detection Events", str(total_events)), unsafe_allow_html=True)
                        metric_fps_live.markdown(create_metric_card("Live FPS", f"{fps:.1f}"), unsafe_allow_html=True)
                        
                    # Display frame
                    frame_placeholder.image(image_pil, channels="RGB", use_container_width=True)
                    
                    # Minimal sleep to prevent maxing out CPU and allow UI thread to process stop clicks
                    time.sleep(0.01)
                    
            finally:
                cap.release()
                
                # Log to DB when camera stops or script is interrupted
                if stats and not st.session_state.get('live_session_logged', False):
                    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    summary_list = []
                    for sp, s in stats.items():
                        avg_conf = s['conf_sum'] / max(1, s['frames_detected'])
                        summary_list.append({
                            'species': sp.lower(),
                            'frames_detected': s['frames_detected'],
                            'detection_events': s['detection_events'],
                            'avg_conf': avg_conf
                        })
                    bioguard_database.log_video_analysis(session_id, timestamp, "Live Camera", summary_list, is_live=True)
                    st.session_state.live_session_logged = True
            
    elif app_mode == "Monitoring Dashboard":
        st.title("📊 Monitoring Dashboard")
        st.markdown("<h3 style='color: #8B949E; margin-top: -15px; font-weight: 400;'>Persistent Wildlife Detection History</h3>", unsafe_allow_html=True)
        st.write("")
        
        stats = bioguard_database.get_dashboard_stats()
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        with col1:
            st.markdown(create_metric_card("Total Sessions", str(stats['total_sessions'])), unsafe_allow_html=True)
        with col2:
            st.markdown(create_metric_card("Image Analyses", str(stats['total_images'])), unsafe_allow_html=True)
        with col3:
            st.markdown(create_metric_card("Video Analyses", str(stats['total_videos'])), unsafe_allow_html=True)
        with col4:
            st.markdown(create_metric_card("Live Cameras", str(stats.get('total_live_cameras', 0))), unsafe_allow_html=True)
        with col5:
            st.markdown(create_metric_card("Batch Analyses", str(stats.get('total_batches', 0))), unsafe_allow_html=True)
        with col6:
            st.markdown(create_metric_card("Species Observed", str(stats.get('species_observed', 0))), unsafe_allow_html=True)
            
        st.markdown("---")
        
        # Fetch and process history upfront for both reports and UI
        history = bioguard_database.get_recent_history()
        if history:
            for record in history:
                if record['details'] != "No detections":
                    parts = record['details'].split(', ')
                    new_parts = []
                    for p in parts:
                        if ' (' in p:
                            sp_name, rest = p.split(' (', 1)
                            cons_info = bioguard_conservation.get_conservation_info(sp_name.strip())
                            new_parts.append(f"{sp_name} [{cons_info['status']}] ({rest}")
                        else:
                            new_parts.append(p)
                    record['details'] = ', '.join(new_parts)
        
        col_chart, col_history = st.columns([1, 2])
        with col_chart:
            st.subheader("Image Detection Events by Species")
            if stats['image_species_distribution']:
                df_img = pd.DataFrame(list(stats['image_species_distribution'].items()), columns=['Species', 'Detection Events'])
                df_img['Species'] = df_img['Species'].str.capitalize()
                df_img.set_index('Species', inplace=True)
                st.bar_chart(df_img, color="#2EA043")
            else:
                st.info("No image detection data available.")
                
            st.subheader("Video Frames with Detection by Species")
            if stats['video_species_distribution']:
                df_vid = pd.DataFrame(list(stats['video_species_distribution'].items()), columns=['Species', 'Frames with Detection'])
                df_vid['Species'] = df_vid['Species'].str.capitalize()
                df_vid.set_index('Species', inplace=True)
                st.bar_chart(df_vid, color="#D29922")
            else:
                st.info("No video detection data available.")
            
            st.subheader("Batch Images with Detection by Species")
            if stats.get('batch_species_distribution'):
                df_bat = pd.DataFrame(list(stats['batch_species_distribution'].items()), columns=['Species', 'Images with Detection'])
                df_bat['Species'] = df_bat['Species'].str.capitalize()
                df_bat.set_index('Species', inplace=True)
                st.bar_chart(df_bat, color="#8957E5")
            else:
                st.info("No batch detection data available.")
                
            st.info("💡 **Note:** Video and Batch statistics represent frames/images containing detected species and do not represent unique individual animals or population estimates.")
                
            st.write("")
            st.subheader("Database Management & Reports")
            
            # Report Generation
            csv_data = bioguard_reports.generate_csv_report()
            pdf_data = bioguard_reports.generate_pdf_report(stats, history)
            
            rep_col1, rep_col2 = st.columns(2)
            with rep_col1:
                st.download_button(
                    label="⬇️ Download CSV",
                    data=csv_data,
                    file_name="bioguard_monitoring_report.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with rep_col2:
                st.download_button(
                    label="⬇️ Download PDF",
                    data=bytes(pdf_data),
                    file_name="bioguard_monitoring_report.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                
            st.write("")
            if st.button("Clear Detection History", type="secondary"):
                st.session_state.confirm_clear = True
                
            if st.session_state.get('confirm_clear', False):
                st.warning("⚠️ Are you sure? This will permanently delete all monitoring history.")
                col_y, col_n = st.columns(2)
                with col_y:
                    if st.button("Yes, Delete All"):
                        bioguard_database.clear_history()
                        st.session_state.confirm_clear = False
                        st.success("History cleared.")
                        st.rerun()
                with col_n:
                    if st.button("Cancel"):
                        st.session_state.confirm_clear = False
                        st.rerun()
                        
        with col_history:
            st.subheader("Recent Analysis History")
            if history:
                df_history = pd.DataFrame(history)
                df_history.columns = ['Timestamp', 'Source Type', 'Filename', 'Detections']
                st.dataframe(df_history, use_container_width=True, hide_index=True)
            else:
                st.info("No recent analysis sessions found.")

        st.markdown("---")
        st.header("🌿 Habitat Activity Analytics")
        st.info("💡 **Scientific Constraint:** Timestamp analytics represent the time of *analysis* by BioGuard, not necessarily the actual moment the wildlife was photographed (except during Live Camera operations). Detection events and observation sessions are activity metrics, NOT unique individual animal counts or population estimates.")
        
        analytics_data = bioguard_database.get_habitat_analytics_data()
        if analytics_data:
            df_analytics = pd.DataFrame(analytics_data)
            df_analytics['timestamp'] = pd.to_datetime(df_analytics['timestamp'], format='mixed')
            df_analytics['Date'] = df_analytics['timestamp'].dt.date
            
            # Time of Day parsing
            def get_time_of_day(hour):
                if 6 <= hour < 12: return "Morning (06:00-11:59)"
                elif 12 <= hour < 17: return "Afternoon (12:00-16:59)"
                elif 17 <= hour < 21: return "Evening (17:00-20:59)"
                else: return "Night (21:00-05:59)"
                
            df_analytics['Time of Day'] = df_analytics['timestamp'].dt.hour.apply(get_time_of_day)
            
            ana_col1, ana_col2 = st.columns(2)
            with ana_col1:
                st.subheader("Observation Timeline")
                timeline = df_analytics.groupby('Date').size().reset_index(name='Sessions')
                timeline.set_index('Date', inplace=True)
                st.line_chart(timeline)
                
                st.subheader("Activity by Time of Day")
                tod_order = ["Morning (06:00-11:59)", "Afternoon (12:00-16:59)", "Evening (17:00-20:59)", "Night (21:00-05:59)"]
                tod_counts = df_analytics['Time of Day'].value_counts().reindex(tod_order, fill_value=0)
                st.bar_chart(tod_counts, color="#FF4B4B")
                
            with ana_col2:
                st.subheader("Source-Type Activity")
                src_counts = df_analytics['source_type'].value_counts()
                st.bar_chart(src_counts, color="#0068C9")
                
                st.subheader("Frequently Observed Species")
                # Calculate total sessions each species appeared in
                species_sessions = {}
                for sp_list in df_analytics['species_observed']:
                    for sp in sp_list:
                        species_sessions[sp] = species_sessions.get(sp, 0) + 1
                        
                if species_sessions:
                    df_freq = pd.DataFrame(list(species_sessions.items()), columns=['Species', 'Sessions with Detection'])
                    df_freq.set_index('Species', inplace=True)
                    df_freq = df_freq.sort_values(by='Sessions with Detection', ascending=False)
                    st.bar_chart(df_freq, color="#29B5E8")
                else:
                    st.info("No species detections available for analytics.")
        else:
            st.info("Not enough historical data to generate Habitat Activity Analytics.")

    st.markdown("---")
    with st.expander("ℹ️ About BioGuard Model"):
        st.markdown("""
        **BioGuard Production Model (Fine-Tuned)**
        - **Architecture:** YOLO11s
        - **Wildlife classes:** 10
        - **Test Precision:** 0.815
        - **Test Recall:** 0.736
        - **Test mAP@50:** 0.790
        - **Test mAP@50-95:** 0.618
        
        *Original YOLO11s remains the primary experimental baseline. Fine-tuned YOLO11s is now the model selected for the BioGuard application because it demonstrated stronger Tiger generalization in the targeted practical tests.*
        
        *Original formal test mAP@50: 0.811*
        *Fine-tuned formal test mAP@50: 0.790*
        
        *The model selection prioritizes practical Tiger/video robustness, while acknowledging the modest reduction in aggregate formal test performance.*
        """)

if __name__ == "__main__":
    main()
