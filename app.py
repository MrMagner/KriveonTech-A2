import sys
import os

# Add root directory to path to resolve 'app' module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import bioguard_app

if __name__ == "__main__":
    bioguard_app.main()
