from pathlib import Path
import shutil

import cv2
import albumentations as A


SOURCE = Path(r"E:\TrafficLightProject\dataset_deneyap_manual")
OUTPUT = Path(r"E:\TrafficLightProject\dataset_deneyap_aug")

AUGMENTATIONS_PER_IMAGE = 4
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


transform = A.Compose(
    [
        # %50 ihtimalle yatay çevirme
        A.HorizontalFlip(p=0.5),

        # Hafif kaydırma, döndürme ve yakınlaştırma
        A.Affine(
            scale=(0.90, 1.10),
            translate_percent={
                "x": (-0.05, 0.05),
                "y": (-0.05, 0.05),
            },
            rotate=(-10, 10),
            shear=(-2, 2),
            border_mode=cv2.BORDER_REFLECT_101,
            p=0.8,
        ),

        # Gerçekçi parlaklık ve kontrast değişimi
        A.RandomBrightnessContrast(
            brightness_range=(-0.18, 0.18),
            contrast_range=(-0.15, 0.15),
            p=0.7,
        ),

        # Deneyap kamera kalitesine benzer hafif gürültü
        A.GaussNoise(
            std_range=(0.01, 0.03),
            p=0.20,
        ),
    ],
    bbox_params=A.BboxParams(
        coord_format="yolo",
        label_fields=["class_labels"],
        min_visibility=0.35,
        clip_after_transform=True,
    ),
)


def read_yolo_labels(label_path: Path):
    boxes = []
    class_labels = []

    if not label_path.exists():
        return boxes, class_labels

    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()

        if len(parts) != 5:
            continue

        class_id = int(float(parts[0]))
        x_center, y_center, width, height = map(float, parts[1:])

        if width <= 0 or height <= 0:
            continue

        boxes.append([x_center, y_center, width, height])
        class_labels.append(class_id)

    return boxes, class_labels


def write_yolo_labels(label_path: Path, boxes, class_labels):
    lines = []

    for class_id, box in zip(class_labels, boxes):
        x_center, y_center, width, height = box

        # Değerleri YOLO formatı sınırları içinde tut
        x_center = min(max(float(x_center), 0.0), 1.0)
        y_center = min(max(float(y_center), 0.0), 1.0)
        width = min(max(float(width), 0.0), 1.0)
        height = min(max(float(height), 0.0), 1.0)

        lines.append(
            f"{int(class_id)} "
            f"{x_center:.6f} {y_center:.6f} "
            f"{width:.6f} {height:.6f}"
        )

    label_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    source_images = SOURCE / "train" / "images"
    source_labels = SOURCE / "train" / "labels"

    output_images = OUTPUT / "train" / "images"
    output_labels = OUTPUT / "train" / "labels"

    if not source_images.exists():
        raise FileNotFoundError(f"Görsel klasörü bulunamadı: {source_images}")

    # Sadece eski çıktı klasörünü sil
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)

    output_images.mkdir(parents=True, exist_ok=True)
    output_labels.mkdir(parents=True, exist_ok=True)

    image_paths = [
        path
        for path in source_images.iterdir()
        if path.suffix.lower() in IMAGE_EXTENSIONS
    ]

    created_count = 0

    for image_path in image_paths:
        image = cv2.imread(str(image_path))

        if image is None:
            print(f"Görsel açılamadı: {image_path.name}")
            continue

        label_path = source_labels / f"{image_path.stem}.txt"
        boxes, class_labels = read_yolo_labels(label_path)

        # Orijinal görseli ve etiketi kopyala
        original_image_name = f"{image_path.stem}_original{image_path.suffix.lower()}"
        original_label_name = f"{image_path.stem}_original.txt"

        shutil.copy2(image_path, output_images / original_image_name)
        write_yolo_labels(
            output_labels / original_label_name,
            boxes,
            class_labels,
        )
        created_count += 1

        # Değiştirilmiş kopyaları oluştur
        for index in range(1, AUGMENTATIONS_PER_IMAGE + 1):
            transformed = None

            # Nesne görselden kaybolmasın diye birkaç kez deniyoruz
            for _ in range(10):
                candidate = transform(
                    image=image,
                    bboxes=boxes,
                    class_labels=class_labels,
                )

                if len(boxes) == 0 or len(candidate["bboxes"]) > 0:
                    transformed = candidate
                    break

            if transformed is None:
                print(f"Atlandı: {image_path.name}")
                continue

            output_name = f"{image_path.stem}_aug_{index}"

            cv2.imwrite(
                str(output_images / f"{output_name}.jpg"),
                transformed["image"],
            )

            write_yolo_labels(
                output_labels / f"{output_name}.txt",
                transformed["bboxes"],
                transformed["class_labels"],
            )

            created_count += 1

    # validation ve test klasörlerini augmentation yapmadan kopyala
    for split in ["valid", "test"]:
        source_split = SOURCE / split

        if source_split.exists():
            shutil.copytree(
                source_split,
                OUTPUT / split,
                dirs_exist_ok=True,
            )

    print("--------------------------------")
    print("Veri seti başarıyla oluşturuldu.")
    print("Oluşturulan görsel sayısı:", created_count)
    print("Konum:", OUTPUT)


if __name__ == "__main__":
    main()