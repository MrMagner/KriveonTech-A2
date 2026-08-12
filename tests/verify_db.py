import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import bioguard_database
import uuid
import datetime
import os

def test_db():
    print("--- 1. Testing DB Initialization ---")
    bioguard_database.init_db()
    if os.path.exists(bioguard_database.DB_PATH):
        print("PASS: Database created.")
    else:
        print("FAIL: Database missing.")

    print("\n--- 2. Testing Image Logging & Duplicate Prevention ---")
    session_id = str(uuid.uuid4())
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    detections = [{'species': 'tiger', 'confidence': 0.93}]
    
    # First insert
    res1 = bioguard_database.log_image_analysis(session_id, timestamp, "test_img.jpg", detections)
    if res1:
        print("PASS: Initial image detection logged successfully.")
    else:
        print("FAIL: Initial image detection failed to log.")
        
    # Second insert (simulating rerun)
    res2 = bioguard_database.log_image_analysis(session_id, timestamp, "test_img.jpg", detections)
    if not res2:
        print("PASS: Duplicate session ID correctly prevented insertion (Unique Constraint).")
    else:
        print("FAIL: Duplicate session ID inserted! Unique Constraint failed.")

    print("\n--- 3. Testing Zero-Detection Handling ---")
    zero_session_id = str(uuid.uuid4())
    res_zero = bioguard_database.log_image_analysis(zero_session_id, timestamp, "empty_img.jpg", [])
    if res_zero:
        print("PASS: Zero-detection session logged safely.")
    else:
        print("FAIL: Zero-detection session failed to log.")

    print("\n--- 4. Testing Video Logging Summary ---")
    vid_session_id = str(uuid.uuid4())
    summary = [{'species': 'tiger', 'frames_detected': 400, 'detection_events': 420, 'avg_conf': 0.88}]
    res_vid = bioguard_database.log_video_analysis(vid_session_id, timestamp, "test_vid.mp4", summary)
    if res_vid:
        print("PASS: Video summary logged successfully.")
    else:
        print("FAIL: Video summary failed to log.")
        
    print("\n--- 5. Testing Dashboard Stats Fetching ---")
    stats = bioguard_database.get_dashboard_stats()
    if stats['total_sessions'] >= 3:
        print(f"PASS: Dashboard stats fetched correctly. Total Sessions: {stats['total_sessions']}")
        print(f"Species Observed: {stats['species_observed']}")
        print(f"Image Species Dist: {stats['image_species_distribution']}")
        print(f"Video Species Dist: {stats['video_species_distribution']}")
    else:
        print("FAIL: Dashboard stats incorrect.")

    print("\n--- 6. Testing Recent History ---")
    history = bioguard_database.get_recent_history()
    if len(history) >= 3:
        print(f"PASS: Recent history fetched correctly. {len(history)} records found.")
        print(f"Latest Record: {history[0]}")
    else:
        print("FAIL: Recent history fetch failed.")

if __name__ == "__main__":
    test_db()
