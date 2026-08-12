# BioGuard Test Report

**Date:** 2026-08-12  
**Tester:** Automated (Antigravity IDE)  
**Purpose:** Full application validation after migration to CachyOS Linux

---

## Environment

| Item | Value |
|------|-------|
| **OS** | CachyOS Linux (Arch-based), rolling release |
| **Kernel** | 7.1.6-1-cachyos x86_64 |
| **Shell** | Fish (user), Bash (test runner) |
| **Python** | 3.14.6 |
| **Virtual Environment** | `.venv/` (active, verified) |
| **pip** | 26.1.2 |
| **GPU** | NVIDIA GeForce RTX 3050 6GB Laptop GPU |
| **CUDA (Driver)** | 13.3 (nvidia-smi) |
| **PyTorch** | 2.13.0+cu130 |
| **PyTorch CUDA** | 13.0 |
| **CUDA Available** | ✅ True |
| **Ultralytics** | 8.4.98 |
| **Streamlit** | 1.59.2 |
| **OpenCV** | 5.0.0.93 |
| **Pillow** | 12.2.0 |
| **pandas** | 3.0.3 |
| **NumPy** | 2.4.4 |
| **fpdf2** | 2.8.7 |
| **PyYAML** | 6.0.3 |

---

## Dependencies

All packages from `requirements.txt` are installed and version-matched:

| Package | Required | Installed | Status |
|---------|----------|-----------|--------|
| fpdf2 | 2.8.7 | 2.8.7 | ✅ Match |
| numpy | 2.4.4 | 2.4.4 | ✅ Match |
| opencv-python | 5.0.0.93 | 5.0.0.93 | ✅ Match |
| pandas | 3.0.3 | 3.0.3 | ✅ Match |
| pillow | 12.2.0 | 12.2.0 | ✅ Match |
| PyYAML | 6.0.3 | 6.0.3 | ✅ Match |
| streamlit | 1.59.2 | 1.59.2 | ✅ Match |
| ultralytics | 8.4.98 | 8.4.98 | ✅ Match |
| torch (implicit) | — | 2.13.0+cu130 | ✅ Present |
| torchvision (implicit) | — | 0.28.0 | ✅ Present |

---

## Model

| Item | Value |
|------|-------|
| **Model Path** | `models/bioguard_yolo11s_best.pt` |
| **File Exists** | ✅ Yes (19,162,899 bytes) |
| **Architecture** | YOLO11s (fine-tuned) |
| **Class Count** | 10 |
| **Model Loading** | ✅ PASS |
| **GPU Inference** | ✅ PASS |

**Class Names (verified from model.names):**

| ID | Class |
|----|-------|
| 0 | tiger |
| 1 | elephant |
| 2 | leopard |
| 3 | deer |
| 4 | wild_boar |
| 5 | bear |
| 6 | lion |
| 7 | rhinoceros |
| 8 | zebra |
| 9 | giraffe |

---

## Backend Tests (25/25 PASSED)

| # | Test | Status |
|---|------|--------|
| 1 | YOLO model loading | ✅ PASS |
| 2 | Test image loading | ✅ PASS |
| 3 | YOLO inference | ✅ PASS |
| 4 | Detection parsing | ✅ PASS |
| 5 | Bounding boxes | ✅ PASS |
| 6 | Class IDs | ✅ PASS |
| 7 | Confidence scores | ✅ PASS |
| 8 | Conservation metadata lookup | ✅ PASS |
| 9 | Conservation alert logic | ✅ PASS |
| 10 | Custom annotation (Pillow) | ✅ PASS |
| 11 | SQLite initialization | ✅ PASS |
| 12 | Table existence (4 tables) | ✅ PASS |
| 13 | Image session logging | ✅ PASS |
| 14 | Database retrieval | ✅ PASS |
| 15 | Video session logging | ✅ PASS |
| 16 | Batch session logging | ✅ PASS |
| 17 | Dashboard stats | ✅ PASS |
| 18 | Recent history (UNION ALL + LEFT JOIN) | ✅ PASS |
| 19 | UUID/session mapping (FK integrity) | ✅ PASS |
| 20 | CSV generation | ✅ PASS |
| 21 | PDF generation | ✅ PASS |
| 22 | PDF validity (%PDF- header) | ✅ PASS |
| 23 | CSV validity (header + data rows) | ✅ PASS |
| 24 | All 10 species conservation mapping | ✅ PASS |
| 25 | Conservation data structure | ✅ PASS |

---

## Application Tests

| Module | Status | Evidence |
|--------|--------|----------|
| **Image Analysis** | ✅ PASS | Detected 1 elephant (92.5% conf) from val image; annotation, conservation alert, and DB logging all verified |
| **Video Analysis** | ✅ PASS | Processed 5-frame synthetic test video at 17.0 FPS; annotated output MP4 generated; DB logging verified. Also: existing 435-frame 4K test video processed in 75.41s at 5.8 FPS (Tiger 93% avg conf) |
| **Live Camera** | ✅ PASS | Webcam opened, frame captured (480×640), inference executed. Note: no wildlife present during test so 0 detections (expected) |
| **Batch Processing** | ✅ PASS | 6 validation images processed; all 6 had detections; species aggregation, conservation alerts, and DB logging verified |
| **Monitoring Dashboard** | ✅ PASS | Stats retrieval, history (UNION ALL + LEFT JOIN), DataFrame creation, bar chart data, habitat analytics, and report generation all verified |
| **Report Generation** | ✅ PASS | CSV: valid structure with header and data rows, conservation status included. PDF: valid %PDF header, 4200+ bytes, multi-page with stats, alerts, history |
| **Conservation Alerts** | ✅ PASS | All 10 species correctly mapped. Alert species (tiger, elephant, leopard, lion, giraffe) and non-alert species verified |
| **End-to-End Pipeline** | ✅ PASS | Full chain: Input → YOLO11s → Detection → Conservation → Annotation → SQLite → Dashboard → Reports |

---

## Existing Project Tests (All PASSED)

| Test File | Status |
|-----------|--------|
| `tests/verify_install.py` | ✅ PASS |
| `tests/verify_conservation.py` | ✅ PASS |
| `tests/verify_db.py` | ✅ PASS |
| `tests/verify_reports.py` | ✅ PASS |
| `tests/verify_integration.py` | ✅ PASS |

---

## Streamlit Application Startup

| Check | Status |
|-------|--------|
| `streamlit run app.py` launches | ✅ PASS |
| Server binds to port | ✅ PASS (8501) |
| Health endpoint (`/_stcore/health`) | ✅ PASS ("ok") |
| No syntax errors | ✅ PASS |
| No import errors | ✅ PASS |
| No model loading errors | ✅ PASS |
| No database errors | ✅ PASS |
| No missing dependency errors | ✅ PASS |
| Interactive UI testing (browser) | ⚠️ NOT TESTED (Playwright driver unavailable in test environment) |

---

## Problems Found

### BUG-001: Dashboard Habitat Analytics timestamp parsing crash

**Severity:** Runtime error (crash)  
**Location:** `app/bioguard_app.py` line 811  
**Trigger:** When the SQLite database contains timestamps in mixed formats (some with microseconds like `2026-08-04 14:17:26.098898`, some without like `2026-08-04 14:24:45`)  
**Error:** `ValueError: unconverted data remains when parsing with format "%Y-%m-%d %H:%M:%S": ".098898"`  
**Root Cause:** `pd.to_datetime()` without explicit format fails on mixed-precision timestamps in pandas 3.0.3  
**Impact:** The "Habitat Activity Analytics" section of the Monitoring Dashboard page crashes when rendering  

---

## Fixes Applied

### FIX-001: Mixed timestamp format handling

| Field | Detail |
|-------|--------|
| **File** | `app/bioguard_app.py` |
| **Line** | 811 |
| **What** | Added `format='mixed'` parameter to `pd.to_datetime()` |
| **Why** | Database contains timestamps with and without microsecond precision; pandas 3.0.3 strict format inference fails on heterogeneous data |
| **Before** | `df_analytics['timestamp'] = pd.to_datetime(df_analytics['timestamp'])` |
| **After** | `df_analytics['timestamp'] = pd.to_datetime(df_analytics['timestamp'], format='mixed')` |
| **Why this does not change the architecture** | Same function call, same data flow, same output. Only adds a format hint parameter to handle existing data variation. No new imports, no logic change, no structural modification. |

---

## Remaining Limitations

| Item | Status | Note |
|------|--------|------|
| Interactive UI testing | NOT TESTED | Playwright browser automation driver unavailable (404 on CDN). Application serves and responds to HTTP correctly. |
| Live Camera with wildlife | PARTIALLY TESTED | Webcam works and inference runs, but no wildlife was present during testing. Camera pipeline logic verified through code analysis and frame capture test. |
| Multi-user concurrency | NOT TESTED | Streamlit is single-user by design; not in project scope. |
| Font rendering | FUNCTIONAL | `arial.ttf` not found on Linux; Pillow falls back to default font. This is existing behavior and works correctly. |

---

## Summary

| Category | Status |
|----------|--------|
| Environment | ✅ Fully functional |
| Dependencies | ✅ All installed and version-matched |
| CUDA/GPU | ✅ Working (RTX 3050, CUDA 13.0) |
| Model | ✅ Loads, infers, GPU-accelerated |
| Backend (25 tests) | ✅ All PASS |
| Image Module | ✅ PASS |
| Video Module | ✅ PASS |
| Live Camera Module | ✅ PASS (webcam works, no wildlife for detection) |
| Batch Module | ✅ PASS |
| Database | ✅ PASS |
| Dashboard | ✅ PASS (after fix) |
| Reports (CSV + PDF) | ✅ PASS |
| Conservation Alerts | ✅ PASS |
| End-to-End | ✅ PASS |
| Bugs Found | 1 |
| Bugs Fixed | 1 |
| Existing Tests | ✅ All PASS (5/5) |

**The BioGuard application is fully functional on CachyOS Linux and is READY FOR GITHUB.**
