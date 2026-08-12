# BioGuard Setup Guide (Windows)

This guide provides step-by-step instructions for setting up and running the BioGuard Wildlife Monitoring application on a new Windows machine using PowerShell.

## 1. Prerequisites
*   **Python 3.9+** installed and added to your system PATH.
*   (Optional but recommended) **NVIDIA GPU** with CUDA drivers installed for accelerated inference.

## 2. Virtual Environment Setup
Open Windows PowerShell, navigate to the project directory, and create a virtual environment:
```powershell
# Navigate to the BioGuard project directory
cd path\to\BioGuard

# Create a virtual environment named .venv
python -m venv .venv

# Activate the virtual environment
.\.venv\Scripts\Activate.ps1
```
*Note: If you receive an execution policy error when activating, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` first.*

## 3. Dependency Installation
First, install PyTorch with CUDA support if you have an NVIDIA GPU. Otherwise, standard CPU PyTorch will be installed by the requirements file.

```powershell
# (Optional) Install PyTorch with CUDA 12.1 support
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Install core project requirements
pip install -r requirements.txt
```

## 4. Verify Model Checkpoints
Ensure the following checkpoint exists in your project directory structure before launching:
*   `models/bioguard_yolo11s_best.pt`
*(This is the default fine-tuned production model used by the application).*

## 5. Launch the Application
Start the Streamlit dashboard:

```powershell
# Ensure you are in the BioGuard project root
streamlit run app.py
```
This will automatically open the BioGuard interface in your default web browser (typically at `http://localhost:8501`).
