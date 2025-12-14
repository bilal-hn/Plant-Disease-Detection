import os
import cv2
import numpy as np
from google.colab import drive

# 1. Mount Drive
drive.mount('/content/drive', force_remount=True)

base_path = '/content/drive/MyDrive/PlantData'

target_folder_names = [
    "Pepper__bell___Bacterial_spot",
    "Pepper__bell___healthy",
    "Tomato_Bacterial_spot",
    "Tomato__Tomato_YellowLeaf__Curl_Virus",
    "Tomato_healthy"
]

print(f"✅ looking for these {len(target_folder_names)} specific categories...")

X = []
y = []
IMG_LIMIT = 1000  


label_map = {name: i for i, name in enumerate(target_folder_names)}

for category in target_folder_names:
    folder_path = os.path.join(base_path, category)

    if not os.path.exists(folder_path):
        print(f" Could not find folder: {category}")
        continue

    image_names = os.listdir(folder_path)

    if len(image_names) > IMG_LIMIT:
        print(f"  - {category}: Found {len(image_names)}, taking first {IMG_LIMIT}...")
        image_names = image_names[:IMG_LIMIT]
    else:
        print(f"  - {category}: Loading all {len(image_names)} images...")

    for img_name in image_names:
        img_path = os.path.join(folder_path, img_name)
        try:
            img_array = cv2.imread(img_path)
            if img_array is not None:
                new_array = cv2.resize(img_array, (128, 128))
                X.append(new_array)
                y.append(label_map[category])
        except:
            pass

X = np.array(X)
y = np.array(y)
categories = list(label_map.keys()) 

print("\nData Loaded")
print(f"Total Images: {len(X)}")
print(f"Categories: {categories}")

#Feature Extraction:
import numpy as np
import cv2
from skimage.feature import hog
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

print(f"Starting Feature Extraction on {len(X)} images...")
print("This might take 2-4 minutes depending on your dataset size.")

X_features = []

for i, img in enumerate(X):

    resized_img = cv2.resize(img, (64, 64))

    (means, stds) = cv2.meanStdDev(resized_img)
    color_features = np.concatenate([means, stds]).flatten()

    gray_img = cv2.cvtColor(resized_img, cv2.COLOR_BGR2GRAY)

    hog_features = hog(gray_img, orientations=9, pixels_per_cell=(8, 8),
                       cells_per_block=(2, 2), block_norm='L2-Hys', visualize=False)

    combined_features = np.hstack([color_features, hog_features])
    X_features.append(combined_features)

    if i > 0 and i % 500 == 0:
        print(f"  Processed {i} images...")

X_features = np.array(X_features)
print(f"\n✅ Extraction Complete!")
print(f"New Feature Shape: {X_features.shape}")

X_train, X_test, y_train, y_test = train_test_split(
    X_features, y, test_size=0.2, random_state=42, stratify=y
)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print("\nData Split and Scaled.")
print(f"Training on {len(X_train)} images")
print(f"Testing on {len(X_test)} images")

#Training: 
import numpy as np
import random
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, classification_report

print(f"Training Multi-Class SVM on {len(categories)} categories...")
print("This usually takes 2-5 minutes...")
model = SVC(kernel='rbf', probability=True, random_state=42)
model.fit(X_train_scaled, y_train)

print("\nPredicting on Test Set...")
y_pred = model.predict(X_test_scaled)
acc = accuracy_score(y_test, y_pred)

print(f"\n🎯 Overall Accuracy: {acc * 100:.2f}%")

print("\nDetailed Report:")
print(classification_report(y_test, y_pred, target_names=categories))

