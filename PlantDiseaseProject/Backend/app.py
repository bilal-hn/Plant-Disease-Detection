import numpy as np
import cv2
import joblib
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware  # <--- NEW IMPORT
from skimage.feature import hog
from contextlib import asynccontextmanager

# --- 1. CONFIGURATION ---
MODEL_PATH = 'plant_disease_model.pkl'
SCALER_PATH = 'scaler.pkl'
CLASS_NAMES_PATH = 'class_names.pkl'

ml_models = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ml_models["model"] = joblib.load(MODEL_PATH)
        ml_models["scaler"] = joblib.load(SCALER_PATH)
        ml_models["class_names"] = joblib.load(CLASS_NAMES_PATH)
        print("✅ System Loaded: Model, Scaler, and Class Names ready.")
    except Exception as e:
        print(f"❌ Error loading files: {e}")
    yield
    ml_models.clear()

app = FastAPI(lifespan=lifespan)

# --- ⚠️ NEW: ENABLE CORS FOR WEB ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins (Web, Mobile, etc.)
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# --- HELPER FUNCTIONS ---
def check_image_quality(img):
    warnings = []
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    avg_brightness = np.mean(hsv[:, :, 2])
    if avg_brightness < 40: warnings.append("Too Dark")
    elif avg_brightness > 220: warnings.append("Too Bright")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
    if blur_score < 100: warnings.append("Blurry")
    return warnings

def extract_features(img):
    resized_img = cv2.resize(img, (64, 64))
    (means, stds) = cv2.meanStdDev(resized_img)
    color_features = np.concatenate([means, stds]).flatten()
    gray_img = cv2.cvtColor(resized_img, cv2.COLOR_BGR2GRAY)
    hog_features = hog(gray_img, orientations=9, pixels_per_cell=(8, 8), 
                       cells_per_block=(2, 2), block_norm='L2-Hys', visualize=False)
    features = np.hstack([color_features, hog_features])
    return features.reshape(1, -1)

# --- API ROUTES ---
@app.get("/")
def index():
    return {"message": "🌿 Plant Disease API is Running!"}

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    if img is None:
        raise HTTPException(status_code=400, detail="Could not decode image")

    quality_issues = check_image_quality(img)
    if quality_issues:
        return {
            "status": "rejected",
            "issues": quality_issues,
            "message": "Image Rejected: " + ", ".join(quality_issues)
        }

    try:
        features = extract_features(img)
        scaler = ml_models["scaler"]
        model = ml_models["model"]
        class_names = ml_models["class_names"]

        features_scaled = scaler.transform(features)
        probs = model.predict_proba(features_scaled)[0]
        max_confidence = float(np.max(probs))
        predicted_index = np.argmax(probs)
        raw_label = class_names[predicted_index]

        condition = raw_label
        if "___" in raw_label:
            condition = raw_label.split("___")[-1]
        elif "__" in raw_label:
            condition = raw_label.split("__")[-1]
        elif raw_label.startswith("Tomato_") or raw_label.startswith("Potato_"):
             condition = raw_label.split("_", 1)[-1]
        
        condition = condition.replace("_", " ").strip().title()

        return {
            "status": "success",
            "diagnosis": condition,
            "confidence": f"{max_confidence * 100:.2f}%",
            "raw_confidence": max_confidence
        }

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})