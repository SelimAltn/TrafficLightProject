from pathlib import Path
import shutil
import cv2


SOURCE_DIR = Path(r"E:\TrafficLightProject\deneyap_images_raw")
OUTPUT_DIR = Path(r"E:\TrafficLightProject\dataset_deneyap_manual")

OUTPUT_IMAGES = OUTPUT_DIR / "train" / "images"
OUTPUT_LABELS = OUTPUT_DIR / "train" / "labels"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
CLASS_ID = 0


def save_yolo_label(label_path, box, image_width, image_height):
    x, y, width, height = box

    x_center = (x + width / 2) / image_width
    y_center = (y + height / 2) / image_height
    normalized_width = width / image_width
    normalized_height = height / image_height

    label_path.write_text(
        f"{CLASS_ID} "
        f"{x_center:.6f} {y_center:.6f} "
        f"{normalized_width:.6f} {normalized_height:.6f}\n",
        encoding="utf-8",
    )


def main():
    OUTPUT_IMAGES.mkdir(parents=True, exist_ok=True)
    OUTPUT_LABELS.mkdir(parents=True, exist_ok=True)

    images = sorted(
        path
        for path in SOURCE_DIR.iterdir()
        if path.suffix.lower() in IMAGE_EXTENSIONS
    )

    if not images:
        print("Şurada görsel bulunamadı:", SOURCE_DIR)
        return

    for index, image_path in enumerate(images, start=1):
        label_path = OUTPUT_LABELS / f"{image_path.stem}.txt"

        # Program daha önce kapatılmışsa kaldığı yerden devam etmeye izin verir
        if label_path.exists():
            print(f"Daha önce etiketlenmiş görsel atlandı: {image_path.name}")
            continue

        image = cv2.imread(str(image_path))

        if image is None:
            print("Açılamadı:", image_path.name)
            continue

        original_height, original_width = image.shape[:2]

        # Görsel büyükse sadece görüntülemek için küçült
        scale = min(1100 / original_width, 750 / original_height, 1.0)

        if scale < 1.0:
            display_image = cv2.resize(
                image,
                None,
                fx=scale,
                fy=scale,
                interpolation=cv2.INTER_AREA,
            )
        else:
            display_image = image.copy()

        print(f"\nGörsel {index}/{len(images)}: {image_path.name}")
        print("Oyuncağın etrafına bir kutu çizin, ardından Enter veya Space tuşuna basın.")
        print("Seçimi iptal etmek için C'ye basın.")

        while True:
            box = cv2.selectROI(
                "Draw box around the toy",
                display_image,
                showCrosshair=True,
                fromCenter=False,
            )

            cv2.destroyAllWindows()

            x, y, width, height = box

            if width > 0 and height > 0:
                original_box = (
                    int(x / scale),
                    int(y / scale),
                    int(width / scale),
                    int(height / scale),
                )

                shutil.copy2(image_path, OUTPUT_IMAGES / image_path.name)

                save_yolo_label(
                    label_path,
                    original_box,
                    original_width,
                    original_height,
                )

                print("Kutu kaydedildi.")
                break

            choice = input(
                "Kutu çizilmedi: tekrar denemek için r, "
                "oyuncaksız görsel için n, çıkmak için q yazın: "
            ).strip().lower()

            if choice == "r":
                continue

            if choice == "n":
                shutil.copy2(image_path, OUTPUT_IMAGES / image_path.name)
                label_path.write_text("", encoding="utf-8")
                print("Negatif görsel olarak kaydedildi.")
                break

            if choice == "q":
                print("Program durduruldu.")
                return

    print("\nGörsel etiketleme tamamlandı.")
    print("Görseller:", OUTPUT_IMAGES)
    print("Etiketler:", OUTPUT_LABELS)


if __name__ == "__main__":
    main()