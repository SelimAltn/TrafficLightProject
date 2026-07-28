# Traffic Light Project

Deneyap kart üzerindeki ESP32 kamerasından gelen canlı görüntü akışında YOLO ile
insan/oyuncak figür tespiti yapan bir bilgisayarlı görü projesi. Akıllı trafik
ışığı senaryosu için yaya (kişi) tespitini test etmek amacıyla geliştirilmiştir.

## Özellikler

- ESP32/Deneyap kameradan MJPEG akışını okuma ve gerçek zamanlı gösterme
- [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) ile nesne tespiti
- Kendi veri setini oluşturmak için manuel etiketleme aracı (ROI seçici)
- Albumentations ile veri artırma (augmentation) betiği
- Birden fazla veri setini tek bir eğitim konfigürasyonunda birleştirme

## Dosyalar

| Dosya | Açıklama |
| --- | --- |
| `camera_test.py` | ESP32 kamera akışına bağlanıp görüntüyü ekranda test eder |
| `live_person_detection.py` | Kamera akışı üzerinde YOLO modeliyle canlı kişi tespiti yapar |
| `label_images.py` | Ham görselleri açıp fare ile kutu çizerek YOLO formatında etiket üretir |
| `augment_dataset.py` | Etiketlenmiş veri setine çevirme, döndürme, parlaklık/kontrast gibi augmentation uygular |
| `augment_classification.py` | Trafik ışığı sınıflandırma veri setini (green/off/red/yellow) train/val/test olarak böler ve augmentation uygular |
| `live_combined_test.py` | Kamera akışında hem yaya tespiti hem de seçilen bölgedeki trafik ışığının rengini sınıflandırarak canlı test yapar |
| `combined.yaml` | Birden fazla veri setini tek eğitim/doğrulama konfigürasyonunda birleştirir |

> Not: `color_detection.py`, `pedestrian_detection.py`, `roi_selector.py` şu an
> boş dosyalardır (planlanan/ileride doldurulacak modüller).

## Kurulum

```bash
pip install ultralytics opencv-python numpy albumentations
```

## Kullanım

**Kamera bağlantısını test et:**

```bash
python camera_test.py
```

**Ham görselleri etiketle:**

```bash
python label_images.py
```

**Veri setine augmentation uygula:**

```bash
python augment_dataset.py
```

**Canlı kişi tespiti çalıştır:**

```bash
python live_person_detection.py
```

ESP32 kameranın IP adresini kendi ağınıza göre ilgili dosyalardaki `ESP32_IP`
değişkeninden güncelleyin.

## Veri setleri ve model ağırlıkları

Veri seti klasörleri (`dataset*`, `datasets/`, `deneyap_images*`), eğitim
çıktıları (`runs/`) ve model ağırlık dosyaları (`*.pt`) boyut nedeniyle bu
depoya dahil edilmemiştir (`.gitignore` içinde hariç tutulmuştur).
