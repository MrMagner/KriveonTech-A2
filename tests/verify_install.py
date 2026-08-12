import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys
import torch
import ultralytics

print(f"Python version: {sys.version.split()[0]}")
print(f"PyTorch version: {torch.__version__}")
cuda_avail = torch.cuda.is_available()
print(f"torch.cuda.is_available(): {cuda_avail}")
if cuda_avail:
    print(f"GPU name: {torch.cuda.get_device_name(0)}")
else:
    print("GPU name: None")
print(f"CUDA version used by PyTorch: {torch.version.cuda}")
print(f"Ultralytics version: {ultralytics.__version__}")
