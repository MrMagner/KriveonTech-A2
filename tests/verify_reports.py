import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import bioguard_reports
from app import bioguard_database

def test_reports():
    print("--- Testing Report Generation ---")
    
    # 1. Fetch current dashboard context
    stats = bioguard_database.get_dashboard_stats()
    history = bioguard_database.get_recent_history()
    
    # 2. Test CSV
    print("Generating CSV...")
    csv_str = bioguard_reports.generate_csv_report()
    lines = csv_str.strip().split('\n')
    print(f"CSV successfully generated: {len(lines)} lines.")
    if len(lines) > 0:
        print("CSV Header:", lines[0])
    
    # 3. Test PDF
    print("Generating PDF...")
    pdf_bytes = bytes(bioguard_reports.generate_pdf_report(stats, history))
    print(f"PDF successfully generated: {len(pdf_bytes)} bytes.")
    
    print("Report Verification Passed!")

if __name__ == "__main__":
    test_reports()
