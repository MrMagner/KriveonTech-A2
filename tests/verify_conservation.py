import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import bioguard_conservation

def test_mappings():
    test_species = ['tiger', 'elephant', 'giraffe', 'wild boar', 'bear', 'unknown_animal']
    
    for sp in test_species:
        info = bioguard_conservation.get_conservation_info(sp)
        print(f"[{sp}] -> {info['status']} | Alert: {info['alert_required']}")

if __name__ == '__main__':
    test_mappings()
