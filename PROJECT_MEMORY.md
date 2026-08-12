# BioGuard Permanent Project Memory

This document serves as the permanent knowledge base for the BioGuard project. It contains verified information extracted directly from the source code and project constraints.

## 1. Project Overview
BioGuard is an integrated edge-deployable framework for automated wildlife detection and conservation management. It is an offline platform built using Python and Streamlit, leveraging a YOLO11s object detection model to identify 10 specific wildlife species. It integrates detection capabilities across images, videos, batches, and live camera feeds with an SQLite database for logging, a dashboard for monitoring, and automated PDF/CSV report generation. 

## 2. Folder Structure
```text
BioGuard/
├── app/
│   ├── __init__.py
│   ├── bioguard_app.py           
│   ├── bioguard_conservation.py  
│   ├── bioguard_database.py      
│   ├── bioguard_inference.py     
│   ├── bioguard_reports.py       
│   └── bioguard_video.py         
├── bioguard_data/
│   └── bioguard.db               
├── bioguard_outputs/             
├── models/
│   └── bioguard_yolo11s_best.pt  
├── scripts/
│   ├── dataset/                  
│   ├── evaluation/               
│   └── training/                 
├── tests/
├── requirements.txt              
├── app.py                        
├── SETUP.md                      
└── README.md                     
```

## 3. Module Responsibilities
- **`app.py`**: Entry point to launch the Streamlit application.
- **`app/bioguard_app.py`**: Main application file defining the Streamlit GUI, routing, UI styling, and orchestration of the inference pipeline.
- **`app/bioguard_inference.py`**: Handles YOLO11s model loading, inference execution, and drawing custom, aesthetically pleasing bounding boxes using `Pillow`.
- **`app/bioguard_video.py`**: Manages video frame extraction via `cv2`, passing frames to inference, and compiling the output annotated video.
- **`app/bioguard_database.py`**: Manages SQLite connections, table schemas, and provides CRUD functions for logging sessions and calculating dashboard statistics.
- **`app/bioguard_reports.py`**: Generates memory-buffer CSV exports and multi-page PDF reports (using `FPDF2`).
- **`app/bioguard_conservation.py`**: Contains a dictionary mapping YOLO classes to IUCN conservation statuses and flags for UI alerts.
- **`scripts/training/finetune_yolo.py`**: Script for fine-tuning the base YOLO11s model on the project dataset.

## 4. Streamlit Page Flow
The application uses a `st.radio` sidebar for navigation between five main views:
1. **Image Analysis**: Upload single image -> Run Inference -> Annotate -> Display Metrics & Alerts -> Log to DB.
2. **Camera-Trap Batch Analysis**: Upload multiple images -> Iterate inference -> Skip empty frames -> Aggregate stats -> Log batch summary to DB.
3. **Video Analysis**: Upload video -> Save to temp file -> Process frame-by-frame (with progress bar) -> Generate `.mp4` -> Log summary -> Offer download.
4. **Live Camera Monitoring**: Access webcam -> Run throttled inference (5 FPS) -> Suppress duplicate events (30 frame gap) -> Display live metrics -> Log on exit.
5. **Monitoring Dashboard**: Read SQLite -> Display metric cards -> Generate `pandas` bar charts -> Provide PDF/CSV download buttons -> Option to clear history.

## 5. YOLO Inference Pipeline
- Model loaded via `ultralytics.YOLO('models/bioguard_yolo11s_best.pt')`.
- Inputs are processed strictly at `640x640` resolution.
- Confidence threshold defaults to `0.50` (adjustable via UI).
- Annotations are handled by `custom_annotate()` which uses `Pillow` to draw green bounding boxes and clear text labels, avoiding standard OpenCV fonts.

## 6. Dataset Preparation Pipeline
Located in `scripts/dataset/`, the pipeline involves:
- Frame extraction (`extract_tiger_frames.py`).
- Annotation using Segment Anything Model 2 (`sam2_interactive_annotate.py`).
- Formatting and balancing data into the YOLO structure (`prepare_dataset.py`, `balance_dataset.py`).

## 7. Training Configuration
Verified from `scripts/training/finetune_yolo.py`:
- **Base Model**: YOLO11s (`best.pt`)
- **Device**: CUDA (if available) else CPU
- **Project Folder**: `runs/detect/BioGuard_Runs`

## 8. Database Schema
SQLite database located at `bioguard_data/bioguard.db`.
- **`analysis_sessions`**: `session_id` (PK, UUID), `timestamp`, `source_type`, `filename`.
- **`image_detections`**: `id` (PK), `session_id` (FK), `species`, `confidence`.
- **`video_species_summary`**: `id` (PK), `session_id` (FK), `species`, `frames_detected`, `detection_events`, `average_confidence`.
- **`batch_species_summary`**: `id` (PK), `session_id` (FK), `species`, `images_detected`, `detection_events`, `average_confidence`.

## 9. Report Generation Workflow
Handled entirely in memory via `bioguard_reports.py`:
- **CSV**: Uses `io.StringIO` and standard `csv` module to aggregate historical records.
- **PDF**: Uses `fpdf.FPDF` to create a multi-page document featuring summary metrics, threatened species alerts, species distribution counts, disclaimers, and recent analysis history. 

## 10. Conservation Alert Workflow
- `bioguard_conservation.py` maps the 10 detected species to conservation metadata.
- If a detected species has `alert_required = True` (e.g., Tiger, Elephant, Leopard, Lion, Giraffe), the Streamlit UI immediately renders a red `st.error()` warning.
- These alerts are also highlighted in the generated PDF reports.

## 11. Dashboard Workflow
- Pulls aggregated metrics via `bioguard_database.get_dashboard_stats()`.
- Converts dictionaries into `pandas` DataFrames.
- Uses Streamlit's native `st.bar_chart` to visualize image, video, and batch species distributions.
- Fetches recent analysis history (up to 50 records) and displays it in an `st.dataframe`.

## 12. Hyperparameters
- **Input Size**: 640x640
- **Epochs**: 30
- **Batch Size**: 8
- **Learning Rate (lr0)**: 0.001
- **Workers**: 0 (Crucial for preventing Windows multiprocessing deadlocks).
- **Optimizer**: auto
- **Live Camera Throttle**: 5 FPS (inference executed every 0.2 seconds).
- **Live Camera Event Gap**: 30 frames (duplicate event suppression).

## 13. Software Stack
- **Language**: Python 3.12
- **Deep Learning**: YOLO11s, Ultralytics (8.4.98), PyTorch
- **GUI**: Streamlit (1.59.2)
- **Image Processing**: OpenCV (5.0.0.93), Pillow (12.2.0)
- **Database**: SQLite3
- **Data/Math**: Pandas (3.0.3), NumPy (2.4.4)
- **Reporting**: FPDF2 (2.8.7)

## 14. Hardware Configuration
- **CPU**: Intel Core i5-12450HX
- **GPU**: NVIDIA RTX 3050 Laptop GPU
- **VRAM**: 6GB
- **RAM**: 16GB
- **OS**: Windows 11
- **CUDA**: 12.1

## 15. Current Implemented Features
- Local YOLO11s inference for 10 exact species.
- Image, Video, Batch, and Live Camera processing modes.
- Dictionary-based Conservation Alert system.
- Offline edge deployment capability.
- Relational SQLite logging utilizing UUIDs.
- Interactive Dashboard with `pandas` charts.
- Automated, memory-buffered PDF and CSV report generation.

## 16. Known Limitations
- No Multi-Object Tracking (MOT) implemented (e.g., DeepSORT, BoT-SORT).
- No individual animal identification (cannot differentiate specific individuals of the same species).
- Cannot estimate exact populations; it only counts detection events.
- Supports exactly and only the trained 10 species.
- Video processing is currently synchronous and blocks the Streamlit main thread.

## 17. Research Novelty
The research novelty is **not** the underlying YOLO AI model. The novelty is the integration of species-level wildlife detection with an offline edge deployment, comprehensive SQLite logging, conservation alerts, dashboard visualization, and automated PDF/CSV reporting into a single, unified software application.

## 18. Coding Conventions Used
- **Modularity**: Functions are heavily separated into specific files (`_database.py`, `_video.py`, etc.).
- **Aesthetics over Speed (UI)**: `Pillow` is favored over `cv2` for drawing UI elements (bounding boxes) to achieve a professional aesthetic.
- **In-Memory Operations**: Reports are built in memory buffers to minimize disk IO, though video processing currently relies on temporary files (`temp_input.mp4`).
- **Resource Management**: Database connections use context managers (`with get_connection() as conn:`).

## 19. Important Implementation Decisions
- **Throttling Live Camera**: Inference on the webcam feed is restricted to 5 FPS to ensure the edge device (laptop) does not overheat or crash.
- **Windows Dataloader Fix**: `workers=0` is hardcoded in the training script to prevent a known Windows PyTorch multiprocessing deadlock.
- **Event Definition**: In continuous media (video/live), a "detection event" is registered. If the same species is not seen for 30 consecutive frames, its reappearance counts as a *new* event.

## 20. Future Development Notes
- **Asynchronous Processing**: Video and Batch modes block the Streamlit UI. Implementing threading or asynchronous progress bars would improve UX.
- **Database Migrations**: The system relies on `CREATE TABLE IF NOT EXISTS`. Future schema updates (e.g., adding a new column) will require manual ALTER TABLE execution or a migration tool.
- **Camera Selection**: The live camera defaults to `cv2.VideoCapture(0)`. A UI dropdown to select available camera indices could improve flexibility.
