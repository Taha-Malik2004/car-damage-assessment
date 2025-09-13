import os
import json
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.vgg16 import VGG16
from tensorflow.keras.preprocessing.image import img_to_array, load_img
from tensorflow.keras.utils import get_file

# ---------------- Path Setup ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # /app/pipeline
MODEL_DIR = os.path.join(BASE_DIR, "..", "static", "models")

# ---------------- Load Models ----------------
# VGG16 for car validation (ImageNet pre-trained)
vgg_model = VGG16(weights="imagenet")

# Your trained models
damage_model = load_model(os.path.join(MODEL_DIR, "model2.h5"))        # Damage detection
fraud_model = load_model(os.path.join(MODEL_DIR, "model4_fraud.h5"))   # Fraud detection

# ---------------- Car Categories ----------------
car_labels = {
    "sports_car", "convertible", "jeep", "pickup", "minivan",
    "cab", "limousine", "race_car", "taxi", "car_wheel", "beach_wagon"
}

CLASS_INDEX = None
CLASS_INDEX_PATH = "https://s3.amazonaws.com/deep-learning-models/image-models/imagenet_class_index.json"


def get_predictions(preds, top=5):
    """Decode ImageNet predictions from VGG16."""
    global CLASS_INDEX
    if CLASS_INDEX is None:
        fpath = get_file("imagenet_class_index.json", CLASS_INDEX_PATH, cache_subdir="models")
        CLASS_INDEX = json.load(open(fpath))

    arr = []
    for pred in preds:
        top_indices = pred.argsort()[-top:][::-1]
        indexes = [tuple(CLASS_INDEX[str(i)]) + (float(pred[i]),) for i in top_indices]
        arr.append(indexes)
    return arr


def prepare_img(img_path, target_size=(224, 224), rescale=False):
    """Preprocess image for models (damage/fraud expect rescaled)."""
    img = load_img(img_path, target_size=target_size)
    x = img_to_array(img)
    x = np.expand_dims(x, axis=0)
    if rescale:
        x = x / 255.0  # ✅ match training
    return x


# ---------------- Main Pipeline ----------------
def pipe(img_path):
    """Run pipeline: car validation → damage detection → fraud detection."""

    # Step 1: Car validation with VGG16
    img_vgg = prepare_img(img_path, rescale=False)
    from tensorflow.keras.applications.vgg16 import preprocess_input as vgg_preprocess
    img_vgg = vgg_preprocess(img_vgg)

    vgg_preds = vgg_model.predict(img_vgg)
    decoded = get_predictions(vgg_preds, top=5)[0]
    top_classes = {c[1] for c in decoded}
    print("🔍 VGG16 Top Predictions:", top_classes)

    if not any(label in car_labels for label in top_classes):
        return {
            "car": "❌ Not a car",
            "damage": None,
            "fraud": None,
            "final": "The uploaded image is not recognized as a car."
        }

    # Step 2: Damage detection
    img_model = prepare_img(img_path, rescale=True)
    damage_pred = damage_model.predict(img_model)
    print("🔍 Raw damage prediction:", damage_pred)

    if damage_pred.shape[-1] == 2:  # Softmax
        prob_damaged = float(damage_pred[0][0])     # class 0 = Damaged
        prob_not_damaged = float(damage_pred[0][1]) # class 1 = Not-Damaged
        damage_label = "Damaged" if prob_damaged >= prob_not_damaged else "Not Damaged"
    else:  # Sigmoid fallback
        prob_damaged = float(damage_pred[0][0])
        prob_not_damaged = 1 - prob_damaged
        damage_label = "Damaged" if prob_damaged >= 0.5 else "Not Damaged"

    print(f"✅ Damage: {damage_label}, Damaged={prob_damaged:.2f}, Not-Damaged={prob_not_damaged:.2f}")

    # Step 3: Fraud detection ✅ only if Damaged
    fraud_label = None
    prob_fraud = prob_nonfraud = None

    if damage_label == "Damaged":
        fraud_pred = fraud_model.predict(img_model)
        print("🔍 Raw fraud prediction:", fraud_pred)

        if fraud_pred.shape[-1] == 2:  # Softmax
            prob_fraud = float(fraud_pred[0][0])       # class 0 = Fraud
            prob_nonfraud = float(fraud_pred[0][1])    # class 1 = Non-Fraud
            fraud_label = "Fraudulent" if prob_fraud >= prob_nonfraud else "Legitimate"
        else:  # Sigmoid fallback
            prob_fraud = float(fraud_pred[0][0])
            prob_nonfraud = 1 - prob_fraud
            fraud_label = "Fraudulent" if prob_fraud >= 0.5 else "Legitimate"

        print(f"✅ Fraud: {fraud_label}, Fraud={prob_fraud:.2f}, Non-Fraud={prob_nonfraud:.2f}")

    # Final response
    return {
        "car": "✅ Car detected",
        "damage": damage_label,
        "fraud": fraud_label,
        "prob_damaged": prob_damaged,
        "prob_not_damaged": prob_not_damaged,
        "prob_fraud": prob_fraud,
        "prob_nonfraud": prob_nonfraud,
        "final": f"Car detected → {damage_label}" + (f", Claim: {fraud_label}" if fraud_label else "")
    }
