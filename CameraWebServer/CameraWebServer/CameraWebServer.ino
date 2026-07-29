#include <Arduino.h>
#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>

#include "board_config.h"

// ==================================================
// Wi-Fi
// ==================================================
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// app_httpd.cpp içinde tanımlı
void startCameraServer();
void setupLedFlash();

// ==================================================
// Trafik ışığı pinleri
// Fiziksel bağlantı:
// R   -> D12
// Y   -> D13
// G   -> D14
// GND -> GND
//
// D12/D13/D14 sorununu önlemek için doğrudan GPIO numaraları kullanılıyor
// ==================================================
#define RED_PIN    13
#define YELLOW_PIN 12
#define GREEN_PIN  14

// ==================================================
// Simülasyon süreleri
// ==================================================
const unsigned long NORMAL_GREEN_TIME = 10000; // Yeşil 10 saniye
const unsigned long MIN_GREEN_TIME    = 4000;  // Yayadan önce minimum yeşil süresi
const unsigned long YELLOW_TIME       = 2000;  // Sarı 2 saniye
const unsigned long RED_TIME          = 7000;  // Kırmızı 7 saniye

// Kontrol sunucusu Port 82'de çalışacak
WebServer controlServer(82);

enum TrafficState {
  STATE_GREEN,
  STATE_YELLOW,
  STATE_RED,
  STATE_OFF
};

TrafficState currentState = STATE_GREEN;

unsigned long stateStartTime = 0;

bool automaticMode = true;
bool pedestrianPending = false;

// ==================================================
// Işık durumunun adı
// ==================================================
const char* getStateName(TrafficState state) {
  switch (state) {
    case STATE_GREEN:
      return "green";

    case STATE_YELLOW:
      return "yellow";

    case STATE_RED:
      return "red";

    case STATE_OFF:
      return "off";

    default:
      return "unknown";
  }
}

// ==================================================
// Tüm ışıkları söndür
// ==================================================
void turnAllLightsOff() {
  digitalWrite(RED_PIN, LOW);
  digitalWrite(YELLOW_PIN, LOW);
  digitalWrite(GREEN_PIN, LOW);
}

// ==================================================
// Işık durumunu değiştir
// ==================================================
void setTrafficState(TrafficState newState) {
  turnAllLightsOff();

  currentState = newState;
  stateStartTime = millis();

  switch (currentState) {
    case STATE_GREEN:
      digitalWrite(GREEN_PIN, HIGH);
      break;

    case STATE_YELLOW:
      digitalWrite(YELLOW_PIN, HIGH);
      break;

    case STATE_RED:
      digitalWrite(RED_PIN, HIGH);
      break;

    case STATE_OFF:
      break;
  }

  Serial.print("Traffic Light: ");
  Serial.println(getStateName(currentState));
}

// ==================================================
// Otomatik sistemi güncelle
// ==================================================
void updateTrafficLight() {
  if (!automaticMode) {
    return;
  }

  unsigned long elapsedTime = millis() - stateStartTime;

  switch (currentState) {
    case STATE_GREEN:

      // Yaya bekliyor ve yeşil 4 saniyeyi geçti
      if (
        pedestrianPending &&
        elapsedTime >= MIN_GREEN_TIME
      ) {
        pedestrianPending = false;
        setTrafficState(STATE_YELLOW);
      }

      // Yaya talebi yok ve normal yeşil süresi doldu
      else if (elapsedTime >= NORMAL_GREEN_TIME) {
        setTrafficState(STATE_YELLOW);
      }

      break;

    case STATE_YELLOW:

      if (elapsedTime >= YELLOW_TIME) {
        setTrafficState(STATE_RED);
      }

      break;

    case STATE_RED:

      if (elapsedTime >= RED_TIME) {
        pedestrianPending = false;
        setTrafficState(STATE_GREEN);
      }

      break;

    case STATE_OFF:
      break;
  }
}

// ==================================================
// Sistem durumunu JSON olarak gönder
// ==================================================
void handleStatus() {
  unsigned long elapsedTime = millis() - stateStartTime;

  String response = "{";

  response += "\"state\":\"";
  response += getStateName(currentState);
  response += "\",";

  response += "\"mode\":\"";
  response += automaticMode ? "automatic" : "manual";
  response += "\",";

  response += "\"elapsed_ms\":";
  response += String(elapsedTime);
  response += ",";

  response += "\"pedestrian_pending\":";
  response += pedestrianPending ? "true" : "false";

  response += "}";

  controlServer.send(
    200,
    "application/json",
    response
  );
}

// ==================================================
// Yaya varlığı talebini al
// Adres:
// http://IP:82/pedestrian
// ==================================================
void handlePedestrian() {
  if (!automaticMode) {
    controlServer.send(
      409,
      "application/json",
      "{\"result\":\"manual_mode\"}"
    );

    return;
  }

  if (currentState == STATE_GREEN) {
    pedestrianPending = true;

    unsigned long elapsedTime =
      millis() - stateStartTime;

    // Yeşil 4 saniyeyi tamamladıysa hemen sarıya geç
    if (elapsedTime >= MIN_GREEN_TIME) {
      pedestrianPending = false;
      setTrafficState(STATE_YELLOW);
    }

    controlServer.send(
      200,
      "application/json",
      "{\"result\":\"pedestrian_request_accepted\"}"
    );

    Serial.println("Pedestrian detected.");
    return;
  }

  if (currentState == STATE_YELLOW) {
    controlServer.send(
      200,
      "application/json",
      "{\"result\":\"already_changing_to_red\"}"
    );

    return;
  }

  if (currentState == STATE_RED) {
    controlServer.send(
      200,
      "application/json",
      "{\"result\":\"already_red\"}"
    );

    return;
  }

  controlServer.send(
    200,
    "application/json",
    "{\"result\":\"light_is_off\"}"
  );
}

// ==================================================
// Işıkların manuel kontrolü
//
// Örnekler:
// /light?state=red
// /light?state=yellow
// /light?state=green
// /light?state=off
// ==================================================
void handleManualLight() {
  if (!controlServer.hasArg("state")) {
    controlServer.send(
      400,
      "application/json",
      "{\"error\":\"state_parameter_missing\"}"
    );

    return;
  }

  String requestedState =
    controlServer.arg("state");

  requestedState.toLowerCase();

  automaticMode = false;
  pedestrianPending = false;

  if (requestedState == "red") {
    setTrafficState(STATE_RED);
  }
  else if (requestedState == "yellow") {
    setTrafficState(STATE_YELLOW);
  }
  else if (requestedState == "green") {
    setTrafficState(STATE_GREEN);
  }
  else if (requestedState == "off") {
    setTrafficState(STATE_OFF);
  }
  else {
    controlServer.send(
      400,
      "application/json",
      "{\"error\":\"invalid_state\"}"
    );

    return;
  }

  String response =
    "{\"result\":\"manual_mode\",\"state\":\"";

  response += getStateName(currentState);
  response += "\"}";

  controlServer.send(
    200,
    "application/json",
    response
  );
}

// ==================================================
// Otomatik sisteme geri dön
// Adres:
// http://IP:82/auto
// ==================================================
void handleAutomaticMode() {
  automaticMode = true;
  pedestrianPending = false;

  setTrafficState(STATE_GREEN);

  controlServer.send(
    200,
    "application/json",
    "{\"result\":\"automatic_mode_started\"}"
  );
}

// ==================================================
// Kontrol sunucusunun ana sayfası
// ==================================================
void handleControlHome() {
  String text;

  text += "Traffic Light Control Server\n\n";
  text += "/status\n";
  text += "/pedestrian\n";
  text += "/auto\n";
  text += "/light?state=red\n";
  text += "/light?state=yellow\n";
  text += "/light?state=green\n";
  text += "/light?state=off\n";

  controlServer.send(
    200,
    "text/plain",
    text
  );
}

// ==================================================
// Kontrol sunucusunu başlat
// ==================================================
void startControlServer() {
  controlServer.on(
    "/",
    HTTP_GET,
    handleControlHome
  );

  controlServer.on(
    "/status",
    HTTP_GET,
    handleStatus
  );

  controlServer.on(
    "/pedestrian",
    HTTP_GET,
    handlePedestrian
  );

  controlServer.on(
    "/light",
    HTTP_GET,
    handleManualLight
  );

  controlServer.on(
    "/auto",
    HTTP_GET,
    handleAutomaticMode
  );

  controlServer.onNotFound([]() {
    controlServer.send(
      404,
      "application/json",
      "{\"error\":\"not_found\"}"
    );
  });

  controlServer.begin();

  Serial.println(
    "Traffic control server started on port 82."
  );
}

// ==================================================
// Setup
// ==================================================
void setup() {
  Serial.begin(115200);
  Serial.setDebugOutput(true);
  Serial.println();

  // --------------------------
  // Trafik ışığı ayarları
  // --------------------------
  pinMode(RED_PIN, OUTPUT);
  pinMode(YELLOW_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);

  turnAllLightsOff();
  setTrafficState(STATE_GREEN);

  // --------------------------
  // Kamera ayarları
  // --------------------------
  camera_config_t config = {};

  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;

  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;

  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;

  config.xclk_freq_hz = 20000000;

  config.frame_size = FRAMESIZE_UXGA;
  config.pixel_format = PIXFORMAT_JPEG;

  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;

  config.jpeg_quality = 12;
  config.fb_count = 1;

  if (psramFound()) {
    config.jpeg_quality = 10;
    config.fb_count = 2;
    config.grab_mode = CAMERA_GRAB_LATEST;
  }
  else {
    config.frame_size = FRAMESIZE_SVGA;
    config.fb_location = CAMERA_FB_IN_DRAM;
  }

  esp_err_t cameraError =
    esp_camera_init(&config);

  if (cameraError != ESP_OK) {
    Serial.printf(
      "Camera initialization failed: 0x%x\n",
      cameraError
    );

    turnAllLightsOff();
    return;
  }

  sensor_t* cameraSensor =
    esp_camera_sensor_get();

  // Yayın için uygun başlangıç çözünürlüğü
  cameraSensor->set_framesize(
    cameraSensor,
    FRAMESIZE_VGA
  );

#if defined(LED_GPIO_NUM)
  setupLedFlash();
#endif

  // --------------------------
  // Wi-Fi
  // --------------------------
  WiFi.begin(ssid, password);
  WiFi.setSleep(false);

  Serial.print("WiFi connecting");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi connected.");

  // Kamera sunucusunu başlat
  startCameraServer();

  // Kontrol sunucusunu başlat
  startControlServer();

  IPAddress ip = WiFi.localIP();

  Serial.println();
  Serial.print("Camera page: http://");
  Serial.println(ip);

  Serial.print("Camera stream: http://");
  Serial.print(ip);
  Serial.println(":81/stream");

  Serial.print("Traffic status: http://");
  Serial.print(ip);
  Serial.println(":82/status");

  Serial.print("Pedestrian request: http://");
  Serial.print(ip);
  Serial.println(":82/pedestrian");
}

// ==================================================
// Loop
// ==================================================
void loop() {
  // HTTP komutlarını al
  controlServer.handleClient();

  // Işık döngüsünü güncelle
  updateTrafficLight();

  delay(2);
}