import urllib.request

import cv2
import numpy as np
from ultralytics import YOLO


ESP32_IP = "172.20.10.3"
STREAM_URL = f"http://{ESP32_IP}:81/stream"

PERSON_MODEL_PATH = (
    r"E:\TrafficLightProject\runs"
    r"\person_deneyap_final\weights\best.pt"
)

LIGHT_MODEL_PATH = (
    r"E:\TrafficLightProject\runs"
    r"\traffic_light_classifier\weights\best.pt"
)

PERSON_CONFIDENCE = 0.25


def open_camera_stream():
    print("Kameraya bağlanılıyor...")
    return urllib.request.urlopen(STREAM_URL, timeout=30)


def read_frame(stream, buffer):
    while True:
        chunk = stream.read(8192)

        if not chunk:
            raise ConnectionError("Kamera yayını durdu.")

        buffer.extend(chunk)

        start = buffer.find(b"\xff\xd8")

        if start == -1:
            if len(buffer) > 2_000_000:
                buffer.clear()
            continue

        end = buffer.find(b"\xff\xd9", start + 2)

        if end == -1:
            continue

        jpg = bytes(buffer[start:end + 2])
        del buffer[:end + 2]

        image_array = np.frombuffer(jpg, dtype=np.uint8)
        frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if frame is not None:
            return frame


def main():
    print("Modeller yükleniyor...")

    person_model = YOLO(PERSON_MODEL_PATH)
    light_model = YOLO(LIGHT_MODEL_PATH)

    stream = None
    buffer = bytearray()

    try:
        # Trafik ışığının konumunu belirlemek için tek bir kare al
        stream = open_camera_stream()
        first_frame = read_frame(stream, buffer)

        cv2.imshow("First Camera Frame", first_frame)
        cv2.waitKey(300)

        print("Trafik ışığının tamamını seçin, ardından Enter veya Space tuşuna basın.")

        traffic_roi = cv2.selectROI(
            "Select Traffic Light",
            first_frame,
            showCrosshair=True,
            fromCenter=False,
        )

        cv2.destroyAllWindows()

        roi_x, roi_y, roi_width, roi_height = map(int, traffic_roi)

        if roi_width <= 0 or roi_height <= 0:
            print("Trafik ışığı seçilmedi.")
            return

        # Önemli: selectROI'den sonra yayını yeniden aç
        stream.close()
        stream = None
        buffer.clear()

        print("Canlı yayına yeniden bağlanılıyor...")
        stream = open_camera_stream()

        print("Canlı test başladı. Kapatmak için Q'ya basın.")

        while True:
            frame = read_frame(stream, buffer)

            frame_height, frame_width = frame.shape[:2]

            # ROI'nin görsel dışına taşmasını engelle
            x1 = max(0, min(roi_x, frame_width - 1))
            y1 = max(0, min(roi_y, frame_height - 1))
            x2 = max(x1 + 1, min(roi_x + roi_width, frame_width))
            y2 = max(y1 + 1, min(roi_y + roi_height, frame_height))

            # Yaya (oyuncak figür) tespiti
            person_results = person_model.predict(
                source=frame,
                conf=PERSON_CONFIDENCE,
                iou=0.45,
                imgsz=640,
                device=0,
                verbose=False,
            )

            person_result = person_results[0]
            output_frame = person_result.plot()
            person_count = len(person_result.boxes)

            # Trafik ışığını kırp
            traffic_crop = frame[y1:y2, x1:x2]

            light_name = "unknown"
            light_confidence = 0.0

            if traffic_crop.size > 0:
                light_results = light_model.predict(
                    source=traffic_crop,
                    imgsz=224,
                    device=0,
                    verbose=False,
                )

                light_result = light_results[0]

                class_id = int(light_result.probs.top1)
                light_confidence = float(
                    light_result.probs.top1conf
                )

                light_name = light_result.names[class_id]

            # Işık kutusunu çiz
            cv2.rectangle(
                output_frame,
                (x1, y1),
                (x2, y2),
                (255, 255, 0),
                2,
            )

            cv2.putText(
                output_frame,
                f"Traffic Light: {light_name} "
                f"{light_confidence:.2f}",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )

            cv2.putText(
                output_frame,
                f"Toy Persons: {person_count}",
                (15, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )

            cv2.imshow(
                "Traffic Light Project - Live",
                output_frame,
            )

            cv2.imshow(
                "Traffic Light Crop",
                traffic_crop,
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except Exception as error:
        print("Bir hata oluştu:")
        print(error)

    finally:
        if stream is not None:
            stream.close()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()