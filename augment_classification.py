from pathlib import Path
import random
import shutil

import cv2
import albumentations as A


# İçerdiği klasörler:
# green / off / red / yellow
SOURCE = Path(r"E:\TrafficLightProject\traffic_light_dataset\train")
# Nihai veri seti
OUTPUT = Path(r"E:\TrafficLightProject\traffic_light_dataset_aug")

CLASSES = ["green", "off", "red", "yellow"]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Her eğitim görseli için oluşturulacak yeni kopya sayısı
AUGMENTATIONS_PER_IMAGE = 4

TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
RANDOM_SEED = 42


# Işığın gerçek rengini değiştirmeyen hafif dönüşümler
transform = A.Compose(
    [
        A.HorizontalFlip(p=0.3),

        A.Affine(
            scale=(0.95, 1.05),
            translate_percent=(-0.03, 0.03),
            rotate=(-8, 8),
            border_mode=cv2.BORDER_REFLECT_101,
            p=0.8,
        ),

        A.RandomBrightnessContrast(
            brightness_range=(-0.08, 0.08),
            contrast_range=(-0.08, 0.08),
            p=0.6,
        ),

        A.Blur(
            blur_limit=(3, 3),
            p=0.15,
        ),

        A.GaussNoise(
            std_range=(0.005, 0.015),
            p=0.15,
        ),
    ]
)


def get_images(folder: Path):
    return sorted(
        path
        for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def calculate_split_counts(image_count: int):
    if image_count < 3:
        return image_count, 0, 0

    train_count = max(1, int(image_count * TRAIN_RATIO))
    val_count = max(1, int(image_count * VAL_RATIO))

    if train_count + val_count >= image_count:
        train_count = image_count - 2
        val_count = 1

    test_count = image_count - train_count - val_count

    return train_count, val_count, test_count


def copy_image(image_path: Path, split: str, class_name: str):
    destination = OUTPUT / split / class_name
    destination.mkdir(parents=True, exist_ok=True)

    shutil.copy2(image_path, destination / image_path.name)


def create_augmentations(image_path: Path, class_name: str):
    image = cv2.imread(str(image_path))

    if image is None:
        print(f"Görsel açılamadı: {image_path}")
        return 0

    destination = OUTPUT / "train" / class_name
    destination.mkdir(parents=True, exist_ok=True)

    created = 0

    for index in range(1, AUGMENTATIONS_PER_IMAGE + 1):
        result = transform(image=image)
        augmented_image = result["image"]

        output_name = f"{image_path.stem}_aug_{index}.jpg"
        output_path = destination / output_name

        success = cv2.imwrite(str(output_path), augmented_image)

        if success:
            created += 1

    return created


def main():
    random.seed(RANDOM_SEED)

    if not SOURCE.exists():
        raise FileNotFoundError(
            f"Klasör bulunamadı: {SOURCE}"
        )

    # Görsellerin tekrarlanmaması için eski çıktıyı sil
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)

    total_originals = 0
    total_augmented = 0

    for class_name in CLASSES:
        class_folder = SOURCE / class_name

        if not class_folder.exists():
            print(f"Uyarı: Klasör bulunamadı: {class_folder}")
            continue

        images = get_images(class_folder)
        random.shuffle(images)

        train_count, val_count, test_count = calculate_split_counts(
            len(images)
        )

        train_images = images[:train_count]

        val_images = images[
            train_count:train_count + val_count
        ]

        test_images = images[
            train_count + val_count:
        ]

        # Orijinal eğitim görsellerini kopyala ve çoğalt
        for image_path in train_images:
            copy_image(image_path, "train", class_name)

            total_augmented += create_augmentations(
                image_path,
                class_name,
            )

        # Validation - augmentation olmadan
        for image_path in val_images:
            copy_image(image_path, "val", class_name)

        # Test - augmentation olmadan
        for image_path in test_images:
            copy_image(image_path, "test", class_name)

        total_originals += len(images)

        print(
            f"{class_name}: "
            f"train={len(train_images)}, "
            f"val={len(val_images)}, "
            f"test={len(test_images)}, "
            f"augmented={len(train_images) * AUGMENTATIONS_PER_IMAGE}"
        )

    print("\n--------------------------------")
    print("Veri seti başarıyla hazırlandı.")
    print("Orijinal görsel sayısı:", total_originals)
    print("Oluşturulan yeni görsel sayısı:", total_augmented)
    print("Nihai klasör:", OUTPUT)


if __name__ == "__main__":
    main()