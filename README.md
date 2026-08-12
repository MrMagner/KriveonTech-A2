# BioGuard – AI-Powered Wildlife Monitoring and Conservation System

## Overview
**BioGuard** is an AI-powered wildlife detection and monitoring system designed to analyze images and video streams. Leveraging a fine-tuned YOLO11s object detection model, BioGuard identifies specific wildlife species, tracks detection frequencies, and automatically flags endangered species based on conservation metadata, providing ecologists and rangers with an actionable, automated reporting dashboard.

## Problem Statement
Wildlife monitoring traditionally relies on manual review of thousands of hours of camera trap footage—a process that is labor-intensive, error-prone, and slow. Rapid identification of endangered species is critical for anti-poaching and conservation efforts. BioGuard solves this by automating detection, logging events into a structured database, and instantly surfacing actionable conservation alerts through an intuitive interface.

## Key Features
*   **Real-time Inference:** Rapid object detection on images and video streams using YOLO11s.
*   **10-Class Taxonomy:** Precisely trained to detect exactly 10 wildlife classes in the following strict order: `tiger`, `elephant`, `leopard`, `deer`, `wild_boar`, `bear`, `lion`, `rhinoceros`, `zebra`, `giraffe`.
*   **Automated Conservation Alerts:** Cross-references detections with IUCN-style conservation metadata to highlight Endangered/Vulnerable species.
*   **Comprehensive Dashboard:** A Streamlit-based UI for uploading media, visualizing bounding boxes, and reviewing historical detection metrics.
*   **Persistent Monitoring Database:** Built-in SQLite database tracking all analysis sessions, frame detections, and confidence metrics.
*   **Exportable Reports:** Generates structured CSV data dumps and formatted PDF reports summarizing system activity and critical alerts.

## Technology Stack
*   **Backend & Inference:** Python, Ultralytics (YOLO11), PyTorch, OpenCV, Pillow.
*   **Frontend/UI:** Streamlit.
*   **Data & Storage:** SQLite3, Pandas.
*   **Reporting:** FPDF2, CSV.

## System Architecture
The application is strictly modular:
1.  **`bioguard_app.py`:** Main Streamlit UI and application router.
2.  **`bioguard_inference.py`:** Handles image-level YOLO inference.
3.  **`app/bioguard_video.py`:** Processes video streams iteratively, aggregating frame-level metrics.
4.  **`app/bioguard_database.py`:** Manages the SQLite schema (`analysis_sessions`, `image_detections`, `video_species_summary`).
5.  **`app/bioguard_conservation.py`:** Maps predicted species to conservation statuses. Filters broad/ambiguous families (e.g., Deer, Bear) to prevent false alerts.
6.  **`app/bioguard_reports.py`:** Compiles database logs into downloadable CSV and PDF files.

## Project Directory Structure (Core Components)
```
BioGuard/
├── app.py                               # Main Streamlit Launcher
├── app/
│   ├── bioguard_app.py                  # Main application UI and logic
│   ├── bioguard_inference.py            # Image inference module
│   ├── bioguard_video.py                # Video processing module
│   ├── bioguard_database.py             # SQLite operations and dashboard stats
│   ├── bioguard_conservation.py         # Conservation metadata and logic
│   └── bioguard_reports.py              # CSV/PDF generation
├── models/
│   └── bioguard_yolo11s_best.pt         # Fine-tuned production YOLO11s model checkpoint
├── scripts/                             # Historical dataset, training, and evaluation scripts
├── docs/                                # Technical reports and diagnostic markdown
├── tests/                               # Verification scripts
├── requirements.txt                     # Minimal project dependencies
├── SETUP.md                             # Quick-start installation guide
├── bioguard_data/                       
│   └── bioguard.db                      # (Generated) SQLite database
└── runs/detect/                         # Historical/experimental checkpoints
```

## Model Checkpoints & Information
BioGuard utilizes the YOLO11s architecture. The following checkpoints represent the evolution of the model:
1.  **Generic Pretrained Base:** `yolo11s.pt` — Standard pretrained weights used solely as the initialization point for training.
2.  **Original Trained BioGuard Model:** `runs/detect/BioGuard_Runs/bioguard_yolo11s_final/weights/best.pt` — The initial model trained on the curated dataset.
3.  **Fine-Tuned Production Model:** `models/bioguard_yolo11s_best.pt` — The final model, specifically fine-tuned to resolve a domain-shift failure regarding Tiger/Leopard classification in video streams.

**Currently Active Model:** The application is configured to load the **Fine-Tuned Production Model** (`models/bioguard_yolo11s_best.pt`) by default.

## Dataset Overview
The dataset contains a strict 10-class taxonomy. To prevent bias during training, the dataset was explicitly balanced by capping overrepresented single-class images (e.g., Tigers at 5,000, Elephants at 4,000, Deer at 2,500) while keeping multi-class images intact. 
*   **Training Set:** 19,096 images
*   **Formal Test Set:** 2,290 images (strictly isolated for benchmarking)

*(Note: The raw image files are intentionally excluded from repository installation instructions to preserve space.)*

## Installation & Setup
For detailed setup instructions, refer to `SETUP.md`. 
**Quick Start (Windows PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
streamlit run app.py
```

## Usage Instructions

### Image Analysis
1.  Navigate to the **Image Analysis** tab in the sidebar.
2.  Upload a `.jpg`, `.jpeg`, or `.png` file.
3.  The system will run inference, display bounding boxes over the image, and present a tabular summary of detections and their confidence scores.
4.  Results are automatically logged to the database as unique detection events.

### Video Analysis
1.  Navigate to the **Video Analysis** tab.
2.  Upload an `.mp4`, `.avi`, or `.mov` file.
3.  The system processes the video frame-by-frame.
4.  Outputs include aggregated metrics tracking total *frames detected* versus *unique detection events* (groups of consecutive frames).

### Monitoring Dashboard
1.  Navigate to the **Dashboard** tab.
2.  Review aggregate system statistics (total sessions, distinct species observed).
3.  Visualize image and video distributions via charts.
4.  View the recent analysis history log.

### Conservation Alert Functionality
When a species is detected, it is cross-referenced with `bioguard_conservation.py`. If a species is marked as `Endangered` or `Vulnerable` (e.g., Tiger, Elephant), the UI displays a distinct red alert warning. Broad taxonomic groups (`Deer`, `Bear`, `Rhinoceros`, `Zebra`) are strictly handled as "Ambiguous" and require expert review before alerting, as their conservation status varies wildly by specific subspecies.

### Report Export
1.  Navigate to the **Reports** tab.
2.  Click **Download CSV Report** for raw tabular data of all historical sessions.
3.  Click **Download PDF Report** for a formatted summary containing system metrics, a history subset, and highlighted conservation alerts.

### Database Location
The SQLite database is automatically generated at `bioguard_data/bioguard.db` upon first analysis. It utilizes a three-table architecture (`analysis_sessions`, `image_detections`, `video_species_summary`).

## Model Evaluation & The Tiger Domain-Shift

BioGuard was rigorously evaluated on an isolated 2,290-image test set. 

### Original vs. Fine-Tuned Model Trade-off
During deployment, the original model encountered a severe video domain-shift issue, catastrophically misclassifying Tigers as Leopards in a specific environment. A targeted fine-tuning process was executed using frames from the problematic domain. 

While fine-tuning successfully recovered capability in that specific domain (scoring 25/25 on known-domain adaptation frames and operating smoothly on a 435-frame unseen 4K Tiger video), it introduced a formal **benchmark-vs-deployment robustness trade-off**. The fine-tuned model does *not* universally outperform the original model on the static benchmark.

**Authoritative Formal Test Metrics (2,290 images):**

| Metric | Original Trained YOLO11s | Fine-Tuned Production YOLO11s |
| :--- | :--- | :--- |
| **Precision** | 0.824 | 0.815 |
| **Recall** | 0.768 | 0.736 |
| **mAP@50** | 0.810 | 0.790 |
| **mAP@50-95**| 0.645 | 0.618 |

*(Note the absolute mAP@50 decrease of 0.020, an approximately 2.47% relative decrease, accepted in exchange for practical video robustness).*

## Important System Limitations
The system operates under the following hard constraints:
*   **No individual animal re-identification:** The system cannot distinguish "Tiger A" from "Tiger B".
*   **No reliable unique-animal counting or population estimation:** Because individuals cannot be re-identified, true population counts cannot be derived.
*   **Video frame detections ≠ unique animals:** A single animal lingering on camera generates hundreds of "frames detected," not hundreds of animals.
*   **No persistent multi-object tracking (MOT):** The system does not assign persistent IDs to objects moving across a video.
*   **No claim of universal real-world generalization:** While domain-shift issues were patched, performance on completely novel environments, weather, or lighting remains unguaranteed.
*   **Broad classes:** `Deer`, `Bear`, `Rhinoceros`, and `Zebra` cannot generate definitive conservation alerts without human-in-the-loop species verification.

## Troubleshooting

*   **Model Not Found / Checkpoint Error:** Verify that `models/bioguard_yolo11s_best.pt` exists in your directory. 
*   **CUDA / GPU Not Being Used:** By default, standard `pip install torch` may install the CPU version. Ensure you install the CUDA-specific wheels using the `--index-url` flag provided in `SETUP.md`. Verify by running `python -c "import torch; print(torch.cuda.is_available())"`.
*   **Dependency Errors / Missing Modules:** Ensure your `.venv` is activated (`.\.venv\Scripts\Activate.ps1`) before running `pip install -r requirements.txt`.
*   **Streamlit "Command Not Found":** This occurs if the virtual environment is not active. Activate the `.venv` and try again.
*   **Database Locked Errors:** Ensure no other SQLite viewers (like DB Browser) are actively writing to `bioguard_data/bioguard.db` while running the application.
