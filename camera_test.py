import cv2
import numpy as np
import urllib.request


# Bu adresi Serial Monitor'da görünen IP adresine göre değiştirin
ESP32_IP = "192.168.137.50"

STREAM_URL = f"http://{ESP32_IP}:81/stream"


def main():
    print("Kameraya bağlanılıyor...")
    print("Yayın bağlantısı:", STREAM_URL)

    try:
        stream = urllib.request.urlopen(STREAM_URL, timeout=10)
        print("Kameraya başarıyla bağlanıldı.")
    except Exception as error:
        print("Kameraya bağlanılamadı.")
        print("Hatanın nedeni:", error)
        return

    data_buffer = bytearray()

    try:
        while True:
            chunk = stream.read(4096)

            if not chunk:
                print("Kamera yayını durdu.")
                break

            data_buffer.extend(chunk)

            # JPEG görüntüsünün başlangıcı ve sonu
            image_start = data_buffer.find(b"\xff\xd8")
            image_end = data_buffer.find(b"\xff\xd9")

            if (
                image_start != -1
                and image_end != -1
                and image_end > image_start
            ):
                jpg_data = bytes(
                    data_buffer[image_start:image_end + 2]
                )

                del data_buffer[:image_end + 2]

                image_array = np.frombuffer(
                    jpg_data,
                    dtype=np.uint8
                )

                frame = cv2.imdecode(
                    image_array,
                    cv2.IMREAD_COLOR
                )

                if frame is None:
                    continue

                cv2.putText(
                    frame,
                    "Deneyap Camera Stream",
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

                cv2.imshow(
                    "Traffic Light Project - Camera Test",
                    frame
                )

            # Programı kapatmak için Q tuşuna basın
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:
        print("Program durduruldu.")

    except Exception as error:
        print("Video alınırken bir hata oluştu:")
        print(error)

    finally:
        stream.close()
        cv2.destroyAllWindows()
        print("Kamera bağlantısı kapatıldı.")


if __name__ == "__main__":
    main()