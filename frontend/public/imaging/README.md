# Clinical Test Radiographs

This folder contains verified open-access clinical test radiographs for manual demonstration and automated testing of the Chest X-ray Pneumonia Screening CNN pipeline.

## Included Test Images

1. `normal_chest_xray.png`:
   - Source: Open-Access Wikimedia Commons PA Chest Radiograph (CC-BY-SA)
   - Dimensions: Standard diagnostic resolution (resized to 224x224 during tensor preprocessing)
   - Clinical Features: Clear bilateral lung fields, normal cardiothoracic ratio (< 0.50), sharp costophrenic angles.

## How to Test

1. **Frontend Testing**:
   - Open the web interface at `http://localhost:3000/medical-imaging` or `http://localhost:3000/ai`.
   - Click the radiograph upload area or **Upload Chest Radiograph**.
   - Select `data/imaging/test_images/normal_chest_xray.png`.
   - Click **Run Radiologic Analysis**.
   - The real PyTorch model executes inference and returns the class probability, diagnostic label, and the Layer 4 **Grad-CAM activation heatmap**.

2. **API Testing via Curl**:
   ```bash
   curl -X POST "http://localhost:8000/predict/image" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@data/imaging/test_images/normal_chest_xray.png"
   ```
