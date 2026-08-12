import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
import os

filepath = r"D:\Kriveontech\A-2 Development\BioGuard\baseline_models\megadetector_v5\md_v5a.0.0.pt"

if not os.path.exists(filepath):
    print("File not found.")
    exit(1)

size_mb = os.path.getsize(filepath) / (1024 * 1024)
print(f"File Size: {size_mb:.2f} MB")

print("Attempting to load checkpoint...")
try:
    # Load weights
    ckpt = torch.load(filepath, map_location='cpu', weights_only=False)
    print("Checkpoint loaded successfully!")
    
    # Print keys
    print(f"Checkpoint keys: {list(ckpt.keys())}")
    
    # If the model structure exists, let's try to get its type
    if 'model' in ckpt:
        model = ckpt['model']
        model_name = type(model).__name__
        print(f"Model class: {model_name}")
        
        # In YOLOv5, model is an instance of Model, and we can check names/yaml
        if hasattr(model, 'yaml'):
            print(f"Model YAML (Architecture config):")
            yaml_keys = model.yaml.keys() if isinstance(model.yaml, dict) else "unknown"
            print(f" - Config keys: {yaml_keys}")
            
        if hasattr(model, 'names'):
            print(f"Model Classes (names): {model.names}")
            
    # Check EMA if any
    if 'ema' in ckpt:
        print("EMA model found.")
        
except Exception as e:
    print(f"Error loading checkpoint: {e}")
