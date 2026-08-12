import os
import argparse
import torch
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont

def load_model(model_path=None):
    """Load the YOLO11s model exactly once."""
    if model_path is None:
        PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(PROJECT_ROOT, "models", "bioguard_yolo11s_best.pt")
    device = '0' if torch.cuda.is_available() else 'cpu'
    print(f"Loading model from {model_path} on device: {device}...")
    model = YOLO(model_path)
    return model, device

def custom_annotate(image_pil, detections, names):
    """Draws custom professional bounding boxes and labels."""
    img = image_pil.copy()
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.truetype("arial.ttf", max(14, int(img.width / 50)))
    except IOError:
        font = ImageFont.load_default()
        
    for box in detections:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        
        species = names[cls_id].capitalize()
        label = f"{species} {conf * 100:.1f}%"
        
        color = (46, 160, 67) # Greenish
        thickness = max(2, int(img.width / 300))
        
        draw.rectangle([x1, y1, x2, y2], outline=color, width=thickness)
        
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        
        label_y = y1 - th - 5 if y1 - th - 5 > 0 else y1 + 5
        
        draw.rectangle([x1, label_y, x1 + tw + 6, label_y + th + 6], fill=color)
        draw.text((x1 + 3, label_y + 1), label, fill=(255, 255, 255), font=font)
        
    return img

def run_inference(model, device, image_path, output_dir="bioguard_outputs"):
    """Run inference on a single image and output the results."""
    print(f"Running inference on {image_path}...")
    
    # Enforce imgsz=640 and conf=0.50
    results = model.predict(image_path, imgsz=640, conf=0.50, device=device, verbose=False)
    result = results[0]
    
    detections = result.boxes
    num_animals = len(detections)
    
    print("\n" + "="*40)
    print("--- Inference Results ---")
    print(f"Total animals detected: {num_animals}")
    
    species_count = {}
    names = model.names
    
    if num_animals == 0:
        print("No animals detected in the image.")
        annotated_image = Image.open(image_path).convert("RGB")
    else:
        for i, box in enumerate(detections):
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            coords = box.xyxy[0].tolist() 
            
            species = names[cls_id]
            species_count[species] = species_count.get(species, 0) + 1
            
            print(f"Detection {i+1}: {species.capitalize()} (Conf: {conf * 100:.1f}%) | BBox: {[round(c, 2) for c in coords]}")
            
        print("\n--- Species Count ---")
        for species, count in species_count.items():
            print(f"- {species.capitalize()}: {count}")
            
        original_img = Image.open(image_path).convert("RGB")
        annotated_image = custom_annotate(original_img, detections, names)
            
    print("="*40 + "\n")
            
    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.basename(image_path)
    output_path = os.path.join(output_dir, f"annotated_{filename}")
    
    annotated_image.save(output_path)
    print(f"Annotated image successfully saved to: {os.path.abspath(output_path)}")
    return output_path

def main():
    parser = argparse.ArgumentParser(description="BioGuard YOLO11s Inference Script")
    parser.add_argument("image_path", type=str, help="Path to input image")
    args = parser.parse_args()
    
    if not os.path.exists(args.image_path):
        print(f"Error: Input image not found at {args.image_path}")
        return
        
    model, device = load_model()
    run_inference(model, device, args.image_path)

if __name__ == "__main__":
    main()
