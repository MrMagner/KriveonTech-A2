import sqlite3
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, 'bioguard_data', 'bioguard.db')

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_sessions (
                session_id TEXT PRIMARY KEY,
                timestamp DATETIME,
                source_type TEXT,
                filename TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS image_detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                species TEXT,
                confidence REAL,
                FOREIGN KEY(session_id) REFERENCES analysis_sessions(session_id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS video_species_summary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                species TEXT,
                frames_detected INTEGER,
                detection_events INTEGER,
                average_confidence REAL,
                FOREIGN KEY(session_id) REFERENCES analysis_sessions(session_id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS batch_species_summary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                species TEXT,
                images_detected INTEGER,
                detection_events INTEGER,
                average_confidence REAL,
                FOREIGN KEY(session_id) REFERENCES analysis_sessions(session_id) ON DELETE CASCADE
            )
        ''')
        
        # Safe migration for canonical source types
        cursor.execute("UPDATE analysis_sessions SET source_type = 'live_camera' WHERE source_type = 'Video' AND filename = 'Live Camera'")
        cursor.execute("UPDATE analysis_sessions SET source_type = 'image' WHERE source_type = 'Image'")
        cursor.execute("UPDATE analysis_sessions SET source_type = 'video' WHERE source_type = 'Video'")
        cursor.execute("UPDATE analysis_sessions SET source_type = 'batch' WHERE source_type = 'Batch'")
        
        conn.commit()

def log_image_analysis(session_id, timestamp, filename, detections):
    """
    detections: list of dicts [{'species': 'Tiger', 'confidence': 0.93}]
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO analysis_sessions (session_id, timestamp, source_type, filename)
                VALUES (?, ?, ?, ?)
            ''', (session_id, timestamp, 'image', filename))
            
            if detections:
                cursor.executemany('''
                    INSERT INTO image_detections (session_id, species, confidence)
                    VALUES (?, ?, ?)
                ''', [(session_id, d['species'], d['confidence']) for d in detections])
                
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Unique constraint failure implies already logged
            conn.rollback()
            return False
        except Exception as e:
            conn.rollback()
            print(f"DB Error: {e}")
            return False

def log_video_analysis(session_id, timestamp, filename, summary_list, is_live=False):
    """
    summary_list: list of dicts [{'species': 'Tiger', 'frames_detected': 100, 'detection_events': 120, 'avg_conf': 0.85}]
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        src_type = 'live_camera' if is_live else 'video'
        try:
            cursor.execute('''
                INSERT INTO analysis_sessions (session_id, timestamp, source_type, filename)
                VALUES (?, ?, ?, ?)
            ''', (session_id, timestamp, src_type, filename))
            
            if summary_list:
                cursor.executemany('''
                    INSERT INTO video_species_summary (session_id, species, frames_detected, detection_events, average_confidence)
                    VALUES (?, ?, ?, ?, ?)
                ''', [(session_id, s['species'], s['frames_detected'], s['detection_events'], s['avg_conf']) for s in summary_list])
                
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            conn.rollback()
            return False
        except Exception as e:
            conn.rollback()
            print(f"DB Error: {e}")
            return False

def log_batch_analysis(session_id, timestamp, filename, summary_list):
    """
    summary_list: list of dicts [{'species': 'Tiger', 'images_detected': 10, 'detection_events': 15, 'avg_conf': 0.85}]
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO analysis_sessions (session_id, timestamp, source_type, filename)
                VALUES (?, ?, ?, ?)
            ''', (session_id, timestamp, 'batch', filename))
            
            if summary_list:
                cursor.executemany('''
                    INSERT INTO batch_species_summary (session_id, species, images_detected, detection_events, average_confidence)
                    VALUES (?, ?, ?, ?, ?)
                ''', [(session_id, s['species'], s['images_detected'], s['detection_events'], s['avg_conf']) for s in summary_list])
                
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            conn.rollback()
            return False
        except Exception as e:
            conn.rollback()
            print(f"DB Error: {e}")
            return False

def get_dashboard_stats():
    with get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM analysis_sessions")
        total_sessions = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM analysis_sessions WHERE source_type = 'image'")
        total_images = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM analysis_sessions WHERE source_type = 'video'")
        total_videos = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM analysis_sessions WHERE source_type = 'live_camera'")
        total_live_cameras = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM analysis_sessions WHERE source_type = 'batch'")
        total_batches = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM image_detections")
        total_image_detections = cursor.fetchone()[0]
        
        # Distinct species observed across all tables
        cursor.execute('''
            SELECT COUNT(DISTINCT species) FROM (
                SELECT species FROM image_detections
                UNION
                SELECT species FROM video_species_summary
                UNION
                SELECT species FROM batch_species_summary
            )
        ''')
        species_observed = cursor.fetchone()[0]
        
        # Species distribution from Images (detection events)
        cursor.execute("SELECT species, COUNT(*) FROM image_detections GROUP BY species")
        image_dist = dict(cursor.fetchall())
        
        # Species distribution from Videos (frames with detection)
        cursor.execute("SELECT species, SUM(frames_detected) FROM video_species_summary GROUP BY species")
        video_dist = dict(cursor.fetchall())
        
        # Species distribution from Batches (images with detection)
        cursor.execute("SELECT species, SUM(images_detected) FROM batch_species_summary GROUP BY species")
        batch_dist = dict(cursor.fetchall())
        
        return {
            'total_sessions': total_sessions,
            'total_images': total_images,
            'total_videos': total_videos,
            'total_live_cameras': total_live_cameras,
            'total_batches': total_batches,
            'total_image_detections': total_image_detections,
            'species_observed': species_observed,
            'image_species_distribution': image_dist,
            'video_species_distribution': video_dist,
            'batch_species_distribution': batch_dist
        }

def get_recent_history(limit=50):
    with get_connection() as conn:
        cursor = conn.cursor()
        # Combine image and video sessions for a unified view
        cursor.execute('''
            SELECT a.session_id, a.timestamp, a.source_type, a.filename, 
                   GROUP_CONCAT(i.species || ' (' || printf("%.1f", i.confidence*100) || '%)', ', ')
            FROM analysis_sessions a
            LEFT JOIN image_detections i ON a.session_id = i.session_id
            WHERE a.source_type = 'image'
            GROUP BY a.session_id
            
            UNION ALL
            
            SELECT a.session_id, a.timestamp, a.source_type, a.filename, 
                   GROUP_CONCAT(v.species || ' (' || v.frames_detected || ' frames)', ', ')
            FROM analysis_sessions a
            LEFT JOIN video_species_summary v ON a.session_id = v.session_id
            WHERE a.source_type = 'video' OR a.source_type = 'live_camera'
            GROUP BY a.session_id
            
            UNION ALL
            
            SELECT a.session_id, a.timestamp, a.source_type, a.filename, 
                   GROUP_CONCAT(b.species || ' (' || b.images_detected || ' images)', ', ')
            FROM analysis_sessions a
            LEFT JOIN batch_species_summary b ON a.session_id = b.session_id
            WHERE a.source_type = 'batch'
            GROUP BY a.session_id
            
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        result = []
        for r in rows:
            result.append({
                'timestamp': r[1],
                'source_type': r[2].replace('_', ' ').title(),
                'filename': r[3],
                'details': r[4] if r[4] else "No detections"
            })
        return result

def get_habitat_analytics_data():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.session_id, a.timestamp, a.source_type, 
                   GROUP_CONCAT(COALESCE(i.species, v.species, b.species), ',') as species_list
            FROM analysis_sessions a
            LEFT JOIN image_detections i ON a.session_id = i.session_id
            LEFT JOIN video_species_summary v ON a.session_id = v.session_id
            LEFT JOIN batch_species_summary b ON a.session_id = b.session_id
            GROUP BY a.session_id, a.timestamp, a.source_type
            ORDER BY a.timestamp ASC
        ''')
        rows = cursor.fetchall()
        result = []
        for r in rows:
            species_str = r[3]
            species_list = []
            if species_str:
                species_list = list(set([s.strip().capitalize() for s in species_str.split(',') if s.strip()]))
            
            result.append({
                'session_id': r[0],
                'timestamp': r[1],
                'source_type': r[2].replace('_', ' ').title(),
                'species_observed': species_list
            })
        return result

def clear_history():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM image_detections")
        cursor.execute("DELETE FROM video_species_summary")
        cursor.execute("DELETE FROM batch_species_summary")
        cursor.execute("DELETE FROM analysis_sessions")
        conn.commit()
