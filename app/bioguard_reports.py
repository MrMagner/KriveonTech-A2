import io
import csv
import datetime
from fpdf import FPDF
from app import bioguard_database
from app import bioguard_conservation

def get_raw_report_data():
    with bioguard_database.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.session_id, a.timestamp, a.source_type, a.filename,
                   i.species as img_species, i.confidence as img_conf,
                   v.species as vid_species, v.frames_detected, v.detection_events as vid_events, v.average_confidence as vid_conf,
                   b.species as bat_species, b.images_detected, b.detection_events as bat_events, b.average_confidence as bat_conf
            FROM analysis_sessions a
            LEFT JOIN image_detections i ON a.session_id = i.session_id
            LEFT JOIN video_species_summary v ON a.session_id = v.session_id
            LEFT JOIN batch_species_summary b ON a.session_id = b.session_id
            ORDER BY a.timestamp DESC
        ''')
        return cursor.fetchall()

def generate_csv_report():
    data = get_raw_report_data()
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "Timestamp", "Time of Day (Analysis)", "Source Type", "Filename", "Detected Species", 
        "Detection Confidence", "Video Frames Detected", "Video Detection Events", 
        "Average Video Confidence", "Batch Images Detected", "Batch Detection Events",
        "Average Batch Confidence", "Conservation Status"
    ])
    
    # Group by session to handle zero detections
    session_map = {}
    for row in data:
        session_id = row[0]
        if session_id not in session_map:
            session_map[session_id] = []
        session_map[session_id].append(row)
        
    for session_id, rows in session_map.items():
        first = rows[0]
        timestamp = first[1]
        source_type = first[2]
        filename = first[3]
        
        try:
            dt = datetime.datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
            hour = dt.hour
            if 6 <= hour < 12: tod = "Morning"
            elif 12 <= hour < 17: tod = "Afternoon"
            elif 17 <= hour < 21: tod = "Evening"
            else: tod = "Night"
        except Exception:
            tod = "Unknown"
        
        has_detections = False
        display_source_type = source_type.replace('_', ' ').title()
        
        for r in rows:
            img_species = r[4]
            vid_species = r[6]
            bat_species = r[10]
            
            if source_type == 'image' and img_species:
                has_detections = True
                cons_info = bioguard_conservation.get_conservation_info(img_species)
                writer.writerow([
                    timestamp, tod, display_source_type, filename, img_species.capitalize(), 
                    f"{r[5]*100:.1f}%", "", "", "", "", "", "", cons_info['status']
                ])
            elif source_type in ('video', 'live_camera') and vid_species:
                has_detections = True
                cons_info = bioguard_conservation.get_conservation_info(vid_species)
                writer.writerow([
                    timestamp, tod, display_source_type, filename, vid_species.capitalize(),
                    "", str(r[7]), str(r[8]), f"{r[9]*100:.1f}%", "", "", "", cons_info['status']
                ])
            elif source_type == 'batch' and bat_species:
                has_detections = True
                cons_info = bioguard_conservation.get_conservation_info(bat_species)
                writer.writerow([
                    timestamp, tod, display_source_type, filename, bat_species.capitalize(),
                    "", "", "", "", str(r[11]), str(r[12]), f"{r[13]*100:.1f}%", cons_info['status']
                ])
                
        if not has_detections:
            writer.writerow([
                timestamp, tod, display_source_type, filename, "No detections", 
                "", "", "", "", "", "", "", "N/A"
            ])
            
    return output.getvalue()

def generate_pdf_report(stats, history):
    pdf = FPDF()
    pdf.add_page()
    
    # Header
    pdf.set_font("helvetica", "B", 16)
    pdf.cell(0, 10, "BioGuard Wildlife Monitoring Report", new_x="LMARGIN", new_y="NEXT", align="C")
    
    pdf.set_font("helvetica", "", 10)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pdf.cell(0, 10, f"Generated on: {now}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(5)
    
    # Summary Metrics
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Summary Metrics", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    
    pdf.cell(0, 8, f"Total Sessions: {stats.get('total_sessions', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Image Analyses: {stats.get('total_images', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Video Analyses: {stats.get('total_videos', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Live Camera Analyses: {stats.get('total_live_cameras', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Batch Analyses: {stats.get('total_batches', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Image Detection Events: {stats.get('total_image_detections', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Distinct Species Observed: {stats.get('species_observed', 0)}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    # Conservation Alerts Section
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Threatened Species Alerts", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    
    # Find all threatened species observed across everything
    threatened_seen = set()
    for sp in list(stats.get('image_species_distribution', {}).keys()) + list(stats.get('video_species_distribution', {}).keys()) + list(stats.get('batch_species_distribution', {}).keys()):
        cons_info = bioguard_conservation.get_conservation_info(sp)
        if cons_info['alert_required']:
            threatened_seen.add(sp.capitalize())
            
    if threatened_seen:
        pdf.set_text_color(220, 50, 50)
        pdf.set_x(10)
        pdf.multi_cell(w=0, h=8, txt=f"ALERT: The following threatened species were detected in this reporting period: {', '.join(threatened_seen)}")
        pdf.set_text_color(0, 0, 0)
    else:
        pdf.cell(0, 8, "No threatened species alerts triggered in this reporting period.", new_x="LMARGIN", new_y="NEXT")
    
    pdf.ln(5)
    
    # Image Distribution
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Image Detection Events by Species", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    img_dist = stats.get('image_species_distribution', {})
    if img_dist:
        for sp, count in img_dist.items():
            cons_info = bioguard_conservation.get_conservation_info(sp)
            pdf.cell(0, 8, f"- {sp.capitalize()} [{cons_info['status']}]: {count} detection events", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.cell(0, 8, "No image detections.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    # Video Distribution
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Video Frames with Detection by Species", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    vid_dist = stats.get('video_species_distribution', {})
    if vid_dist:
        for sp, count in vid_dist.items():
            cons_info = bioguard_conservation.get_conservation_info(sp)
            pdf.cell(0, 8, f"- {sp.capitalize()} [{cons_info['status']}]: {count} frames containing detection", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.cell(0, 8, "No video detections.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    # Batch Distribution
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Batch Images with Detection by Species", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    bat_dist = stats.get('batch_species_distribution', {})
    if bat_dist:
        for sp, count in bat_dist.items():
            cons_info = bioguard_conservation.get_conservation_info(sp)
            pdf.cell(0, 8, f"- {sp.capitalize()} [{cons_info['status']}]: {count} images containing detection", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.cell(0, 8, "No batch detections.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    # Disclaimers
    pdf.set_font("helvetica", "B", 12)
    pdf.cell(0, 10, "Important Scientific Constraints & Interpretive Notes", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "I", 10)
    pdf.set_x(10)
    pdf.multi_cell(w=0, h=6, txt="1. Activity statistics (including images detected, video frames detected, and detection events) are strictly observation metrics. They do NOT represent unique individual animals, nor can they be used for wildlife population estimation.")
    pdf.set_x(10)
    pdf.multi_cell(w=0, h=6, txt="2. Time-of-day metrics represent the timestamp when BioGuard performed the analysis, not necessarily the original moment the wildlife was photographed (except during Live Camera operations). These timestamps should not be generalized as definitive ecological behavioral evidence without careful review of the source capture times.")
    
    ambiguous_classes = [sp.capitalize().replace('_', ' ') for sp, info in bioguard_conservation.CONSERVATION_DATA.items() if 'Ambiguous' in info['status']]
    ambiguous_str = ", ".join(ambiguous_classes)
    pdf.set_x(10)
    pdf.multi_cell(w=0, h=6, txt=f"3. Broad detection classes marked 'Ambiguous' (e.g. {ambiguous_str}) require exact expert species identification before assigning a definitive conservation category. The model detects the family/category, not the specific subspecies.")
    pdf.ln(5)
    
    # Recent History
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Recent Analysis History (Up to 50 records)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 10)
    
    if history:
        for record in history:
            timestamp = record['timestamp']
            stype = record['source_type'].replace('_', ' ').title()
            fname = record['filename']
            # Truncate filename if too long
            if len(fname) > 30:
                fname = fname[:27] + "..."
            
            pdf.set_font("helvetica", "B", 10)
            pdf.cell(0, 6, f"{timestamp} | {stype} | {fname}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("helvetica", "", 10)
            pdf.set_x(10)
            pdf.multi_cell(w=0, h=6, txt=f"   Detections: {record['details']}")
            pdf.ln(2)
    else:
        pdf.cell(0, 8, "No recent history available.", new_x="LMARGIN", new_y="NEXT")
        
    return pdf.output(dest='S')
