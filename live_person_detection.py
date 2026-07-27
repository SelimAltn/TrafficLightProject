import cv2
import numpy as np
import urllib.request

from ultralytics import YOLO


ESP32_IP = "192.168.1.46"
STREAM_URL = f"http://{ESP32_IP}:81/stream"

MODEL_PATH = r"E:\TrafficLightProject\runs\person_deneyap_final\weights\best.pt"

CONFIDENCE = 0.25


def main():
    print("Model yükleniyor...")
    model = YOLO(MODEL_PATH)

    print("Kameraya bağlanılıyor...")
    print(STREAM_URL)

    try:
        stream = urllib.request.urlopen(STREAM_URL, timeout=10)
    except Exception as error:
        print("Kameraya bağlanılamadı:")
        print(error)
        return

    print("Bağlantı kuruldu. Kapatmak için Q'ya basın.")

    buffer = bytearray()

    try:
        while True:
            chunk = stream.read(4096)

            if not chunk:
                print("Kamera yayını durdu.")
                break

            buffer.extend(chunk)

            start = buffer.find(b"\xff\xd8")
            end = buffer.find(b"\xff\xd9")

            if start == -1 or end == -1 or end <= start:
                continue

            jpg = bytes(buffer[start:end + 2])
            del buffer[:end + 2]

            image_array = np.frombuffer(jpg, dtype=np.uint8)
            frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

            if frame is None:
                continue

            results = model.predict(
                source=frame,
                conf=CONFIDENCE,
                iou=0.45,
                imgsz=640,
                device=0,
                verbose=False
            )

            result = results[0]
            output_frame = result.plot()

            detected_count = len(result.boxes)

            cv2.putText(
                output_frame,
                f"Toy persons: {detected_count}",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            cv2.imshow(
                "Deneyap Camera - Toy Person Detection",
                output_frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except Exception as error:
        print("Bir hata oluştu:")
        print(error)

    finally:
        stream.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()