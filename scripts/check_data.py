import os
import pandas as pd

def check_structure():
    required_paths = [
        'data/frames',
        'data/preds/sam3-sidewalk/detections.csv',
        'viewer/app.py'
    ]
    for path in required_paths:
        if os.path.exists(path):
            print(f"✓ {path} encontrado.")
        else:
            print(f"✗ {path} NÃO encontrado.")

if __name__ == "__main__":
    check_structure()
