import json
import time
import urllib.request

import cv2
import numpy as np
from ultralytics import YOLO


ESP32_IP = "10.60.215.226"

STREAM_URL = f"http://{ESP32_IP}:81/stream"
STATUS_URL = f"http://{ESP32_IP}:82/status"
PEDESTRIAN_URL = f"http://{ESP32_IP}:82/pedestrian"
AUTO_URL = f"http://{ESP32_IP}:82/auto"

PERSON_MODEL_PATH = (
    r"E:\TrafficLightProject\runs"
    r"\person_deneyap_final\weights\best.pt"
)

LIGHT_MODEL_PATH = (
    r"E:\TrafficLightProject\runs"
    r"\traffic_light_classifier\weights\best.pt"
)

PERSON_CONFIDENCE = 0.40

# Nesnenin 5 ardışık karede görülmesi gerekir
PERSON_CONFIRM_FRAMES = 3

# Yeni talebe izin vermek için nesnenin 10 kare kaybolması gerekir
PERSON_CLEAR_FRAMES = 10

# Kart bilgisini yarım saniyede bir güncelle
STATUS_CHECK_INTERVAL = 0.5

# Bağlantı başarısız olursa isteği her saniye tekrar dene
REQUEST_RETRY_INTERVAL = 1.0


def open_camera_stream():
    print("Connecting to camera...")

    return urllib.request.urlopen(
        STREAM_URL,
        timeout=30,
    )


def read_frame(stream, buffer):
    while True:
        chunk = stream.read(8192)

        if not chunk:
            raise ConnectionError(
                "Camera stream stopped."
            )

        buffer.extend(chunk)

        start = buffer.find(b"\xff\xd8")

        if start == -1:
            if len(buffer) > 2_000_000:
                buffer.clear()

            continue

        end = buffer.find(
            b"\xff\xd9",
            start + 2,
        )

        if end == -1:
            continue

        jpg = bytes(
            buffer[start:end + 2]
        )

        del buffer[:end + 2]

        image_array = np.frombuffer(
            jpg,
            dtype=np.uint8,
        )

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR,
        )

        if frame is not None:
            return frame


def request_json(url):
    request = urllib.request.Request(
        url,
        headers={
            "Cache-Control": "no-cache",
            "User-Agent": "TrafficLightProject",
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=3,
    ) as response:
        text = response.read().decode(
            "utf-8"
        )

        return json.loads(text)


def clamp_roi(
    roi,
    frame_width,
    frame_height,
):
    x, y, width, height = map(
        int,
        roi,
    )

    x1 = max(
        0,
        min(x, frame_width - 1),
    )

    y1 = max(
        0,
        min(y, frame_height - 1),
    )

    x2 = max(
        x1 + 1,
        min(x + width, frame_width),
    )

    y2 = max(
        y1 + 1,
        min(y + height, frame_height),
    )

    return x1, y1, x2, y2


def main():
    print("Loading models...")

    person_model = YOLO(
        PERSON_MODEL_PATH
    )

    light_model = YOLO(
        LIGHT_MODEL_PATH
    )

    stream = None
    buffer = bytearray()

    try:
        # Otomatik sistemi başlat
        try:
            auto_response = request_json(
                AUTO_URL
            )

            print(
                "Automatic mode:",
                auto_response,
            )

        except Exception as error:
            print(
                "Could not start automatic mode:"
            )
            print(error)

        # Bölgeleri belirlemek için ilk görüntüyü al
        stream = open_camera_stream()

        first_frame = read_frame(
            stream,
            buffer,
        )

        print(
            "Select the traffic light, "
            "then press Enter."
        )

        traffic_roi = cv2.selectROI(
            "Select Traffic Light",
            first_frame,
            showCrosshair=True,
            fromCenter=False,
        )

        if (
            traffic_roi[2] <= 0
            or traffic_roi[3] <= 0
        ):
            print(
                "Traffic light was not selected."
            )
            return

        print(
            "Select the pedestrian waiting area, "
            "then press Enter."
        )

        pedestrian_roi = cv2.selectROI(
            "Select Pedestrian Area",
            first_frame,
            showCrosshair=True,
            fromCenter=False,
        )

        if (
            pedestrian_roi[2] <= 0
            or pedestrian_roi[3] <= 0
        ):
            print(
                "Pedestrian area was not selected."
            )
            return

        cv2.destroyAllWindows()

        # Bölgeler belirlendikten sonra yayını yeniden aç
        stream.close()
        stream = None
        buffer.clear()

        print(
            "Reconnecting to live stream..."
        )

        stream = open_camera_stream()

        print(
            "Live automatic system started."
        )

        print(
            "Press Q to close."
        )

        person_seen_frames = 0
        person_missing_frames = 0

        pedestrian_request_sent = False

        last_status_check = 0.0
        last_request_attempt = 0.0

        board_state = "unknown"
        board_mode = "unknown"
        request_status = "ready"

        while True:
            frame = read_frame(
                stream,
                buffer,
            )

            frame_height, frame_width = (
                frame.shape[:2]
            )

            tx1, ty1, tx2, ty2 = clamp_roi(
                traffic_roi,
                frame_width,
                frame_height,
            )

            px1, py1, px2, py2 = clamp_roi(
                pedestrian_roi,
                frame_width,
                frame_height,
            )

            output_frame = frame.copy()

            # ==================================
            # Yaya nesnesi tespiti
            # ==================================

            pedestrian_crop = frame[
                py1:py2,
                px1:px2,
            ]

            person_count = 0

            if pedestrian_crop.size > 0:
                person_result = (
                    person_model.predict(
                        source=pedestrian_crop,
                        conf=PERSON_CONFIDENCE,
                        iou=0.45,
                        imgsz=640,
                        device=0,
                        verbose=False,
                    )[0]
                )

                person_count = len(
                    person_result.boxes
                )

                annotated_crop = (
                    person_result.plot()
                )

                output_frame[
                    py1:py2,
                    px1:px2,
                ] = annotated_crop

            # ==================================
            # Tespiti birden fazla kare için doğrula
            # ==================================

            if person_count > 0:
                person_seen_frames = min(
                    person_seen_frames + 1,
                    PERSON_CONFIRM_FRAMES,
                )

                person_missing_frames = 0

            else:
                person_seen_frames = 0

                person_missing_frames = min(
                    person_missing_frames + 1,
                    PERSON_CLEAR_FRAMES,
                )

            person_confirmed = (
                person_seen_frames
                >= PERSON_CONFIRM_FRAMES
            )

            # Nesne kaybolduktan sonra yeni talebe izin ver
            if (
                person_missing_frames
                >= PERSON_CLEAR_FRAMES
            ):
                pedestrian_request_sent = False
                request_status = "ready"

            current_time = time.monotonic()

            # ==================================
            # Kart durumunu güncelle
            # ==================================

            if (
                current_time - last_status_check
                >= STATUS_CHECK_INTERVAL
            ):
                last_status_check = current_time

                try:
                    status_url = (
                        f"{STATUS_URL}"
                        f"?time={int(time.time() * 1000)}"
                    )

                    status_data = request_json(
                        status_url
                    )

                    board_state = status_data.get(
                        "state",
                        "unknown",
                    )

                    board_mode = status_data.get(
                        "mode",
                        "unknown",
                    )

                    # Kart manuel moddaysa
                    # otomatik moda geri döndür
                    if board_mode != "automatic":
                        request_json(AUTO_URL)

                        board_mode = "automatic"
                        board_state = "green"

                        request_status = (
                            "automatic_mode_started"
                        )

                except Exception as error:
                    board_state = (
                        "connection_error"
                    )

                    board_mode = (
                        "connection_error"
                    )

                    print(
                        "Status error:",
                        error,
                    )

            # ==================================
            # Yaya talebini gönder
            # ==================================

            if (
                person_confirmed
                and not pedestrian_request_sent
                and current_time - last_request_attempt
                >= REQUEST_RETRY_INTERVAL
            ):
                last_request_attempt = current_time

                try:
                    response = request_json(
                        PEDESTRIAN_URL
                    )

                    result = response.get(
                        "result",
                        "unknown",
                    )

                    request_status = result

                    print(
                        "Pedestrian request:",
                        result,
                    )

                    if result == "pedestrian_request_accepted":
                        pedestrian_request_sent = True

                    elif result in {
                        "already_changing_to_red",
                        "already_red",
                    }:
                        pedestrian_request_sent = False

                except Exception as error:
                    request_status = (
                        "control_connection_error"
                    )

                    print(
                        "Control request error:",
                        error,
                    )

            # ==================================
            # Trafik ışığı rengini sınıflandır
            # ==================================

            traffic_crop = frame[
                ty1:ty2,
                tx1:tx2,
            ]

            light_name = "unknown"
            light_confidence = 0.0

            if traffic_crop.size > 0:
                light_result = (
                    light_model.predict(
                        source=traffic_crop,
                        imgsz=224,
                        device=0,
                        verbose=False,
                    )[0]
                )

                class_id = int(
                    light_result.probs.top1
                )

                light_confidence = float(
                    light_result.probs.top1conf
                )

                light_name = (
                    light_result.names[
                        class_id
                    ]
                )

            # ==================================
            # Bölgeleri ve bilgileri çiz
            # ==================================

            cv2.rectangle(
                output_frame,
                (tx1, ty1),
                (tx2, ty2),
                (255, 255, 0),
                2,
            )

            cv2.rectangle(
                output_frame,
                (px1, py1),
                (px2, py2),
                (255, 0, 255),
                2,
            )

            cv2.putText(
                output_frame,
                (
                    f"Traffic Light: "
                    f"{light_name} "
                    f"{light_confidence:.2f}"
                ),
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )

            cv2.putText(
                output_frame,
                (
                    f"Toy Persons: "
                    f"{person_count}"
                ),
                (15, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )

            cv2.putText(
                output_frame,
                (
                    f"Detection: "
                    f"{person_seen_frames}/"
                    f"{PERSON_CONFIRM_FRAMES}"
                ),
                (15, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )

            cv2.putText(
                output_frame,
                (
                    f"Board: "
                    f"{board_state}"
                ),
                (15, 135),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )

            cv2.putText(
                output_frame,
                (
                    f"Request: "
                    f"{request_status}"
                ),
                (15, 170),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (255, 255, 255),
                2,
            )

            cv2.imshow(
                "Traffic Light Project - Automatic",
                output_frame,
            )

            cv2.imshow(
                "Traffic Light Crop",
                traffic_crop,
            )

            cv2.imshow(
                "Pedestrian Area",
                pedestrian_crop,
            )

            if (
                cv2.waitKey(1) & 0xFF
                == ord("q")
            ):
                break

    except Exception as error:
        print(
            "An error occurred:"
        )

        print(error)

    finally:
        if stream is not None:
            stream.close()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()