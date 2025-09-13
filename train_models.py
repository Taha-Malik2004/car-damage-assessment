import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers, models
import os

# ---------------- Where to save trained models ----------------
MODEL_DIR = "app/static/models"
os.makedirs(MODEL_DIR, exist_ok=True)

# ---------------- Build CNN Model ----------------
def build_model(num_classes, input_shape=(224, 224, 3)):
    model = models.Sequential([
        layers.Conv2D(32, (3, 3), activation='relu', input_shape=input_shape),
        layers.MaxPooling2D(2, 2),

        layers.Conv2D(64, (3, 3), activation='relu'),
        layers.MaxPooling2D(2, 2),

        layers.Conv2D(128, (3, 3), activation='relu'),
        layers.MaxPooling2D(2, 2),

        layers.Flatten(),
        layers.Dense(128, activation='relu'),
        layers.Dropout(0.5),

        # Always use softmax for multi-class (including binary 2-class case)
        layers.Dense(num_classes, activation='softmax')
    ])
    return model

# ---------------- Data Generators ----------------
def get_data_generators(train_dir, test_dir, class_mode, target_size=(224, 224)):
    train_gen = ImageDataGenerator(rescale=1./255, horizontal_flip=True, rotation_range=20)
    test_gen = ImageDataGenerator(rescale=1./255)

    train = train_gen.flow_from_directory(
        train_dir, target_size=target_size, batch_size=32, class_mode=class_mode)
    test = test_gen.flow_from_directory(
        test_dir, target_size=target_size, batch_size=32, class_mode=class_mode)

    print("Class indices:", train.class_indices)  # 👈 check mapping
    return train, test

# ---------------- Training Helper ----------------
def train_and_save(train_dir, test_dir, num_classes, class_mode, model_name, loss_fn, epochs=15):
    print(f"\n🔹 Training {model_name} ...")

    train, test = get_data_generators(train_dir, test_dir, class_mode)

    model = build_model(num_classes)
    model.compile(optimizer='adam', loss=loss_fn, metrics=['accuracy'])

    history = model.fit(train, validation_data=test, epochs=epochs)

    save_path = os.path.join(MODEL_DIR, model_name)
    model.save(save_path)
    print(f"✅ Saved {model_name} at {save_path}")

# ---------------- Train Models ----------------
if __name__ == "__main__":

    # 🔹 Model 2: Damage vs No Damage (2-class softmax)
    train_and_save(
        "dataset/damage/train", "dataset/damage/test",
        num_classes=2, class_mode="categorical",
        model_name="model2.h5", loss_fn="categorical_crossentropy"
    )

    # 🔹 Model 4: Fraud vs Non-Fraud (2-class softmax)
    train_and_save(
        "dataset/Insurance-Fraud-Detection/train", "dataset/Insurance-Fraud-Detection/test",
        num_classes=2, class_mode="categorical",
        model_name="model4_fraud.h5", loss_fn="categorical_crossentropy"
    )
