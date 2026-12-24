# Traffic Light Project

[English](README.md) | Türkçe

Deneyap kart üzerindeki ESP32 kamerasından gelen canlı görüntü akışında YOLO ile
insan/oyuncak figür tespiti yapan bir bilgisayarlı görü projesi. Akıllı trafik
ışığı senaryosu için yaya (kişi) tespitini test etmek amacıyla geliştirilmiştir.

## Proje Senaryosu ve Amacı

Bu projede kamera, trafik ışığını ve yaya bekleme alanını gerçek zamanlı olarak izler. YOLO modelleri kullanılarak yaya figürü tespit edilir ve trafik ışığının kırmızı, sarı, yeşil veya kapalı durumu belirlenir.

Tasarlanan senaryoda yaya algılandığında ve trafik ışığının yeşil olduğu doğrulandığında, Python uygulaması ESP32 kartına REST API üzerinden `/pedestrian` isteği gönderir. ESP32, yeşil ışığın minimum süresini tamamladıktan sonra ışığı sarıya, ardından kırmızıya geçirerek yayaya güvenli geçiş süresi sağlar. Süre tamamlandığında sistem yeniden normal trafik döngüsüne döner.

Projenin amacı, yalnızca yaya bulunduğunda trafik akışına müdahale eden düşük maliyetli bir akıllı trafik ışığı prototipi geliştirmektir. Böylece gereksiz bekleme sürelerinin azaltılması, yaya güvenliğinin artırılması ve görüntü işleme ile gömülü sistemlerin birlikte kullanımının gösterilmesi hedeflenmiştir.

<h2 align="center">Project Screenshots</h2>

<h3 align="center">System Setup</h3>

<p align="center">
  <img
    src="https://github.com/user-attachments/assets/2356ccc0-f8f5-4b63-9d39-028eb0b53cb5"
    alt="Smart Traffic Light System Setup"
    width="950"
  />
</p>

<p align="center">
  <i>Physical setup of the ESP32 camera, traffic light module, pedestrian waiting area and road simulation.</i>
</p>

<br>

<h3 align="center">Live Detection Result</h3>

<p align="center">
  <img
    src="https://github.com/user-attachments/assets/0a8ce7fa-b190-4a13-9cd0-a49a5801d5e9"
    alt="Real-Time Traffic Light and Pedestrian Detection"
    width="950"
  />
</p>

<p align="center">
  <i>Real-time pedestrian detection, traffic light classification and ESP32 control result.</i>
</p>

<br>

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

## Kurulum (Yeni Bir Bilgisayarda Projeyi Çalıştırma)

Bu adımlar, projeyi ilk defa başka bir bilgisayarda (örneğin arkadaşının
bilgisayarında) çalıştırmak için gereken her şeyi anlatır. Windows +
PowerShell için yazılmıştır.

**1) Repoyu indir (clone et)**

```bash
git clone https://github.com/SelimAltn/TrafficLightProject.git
cd TrafficLightProject
```

**2) Python'un kurulu olduğundan emin ol**

Python 3.10 veya üzeri gerekir. Kurulu değilse [python.org](https://www.python.org/downloads/)
adresinden indirip kurun. Kurulumda "Add Python to PATH" kutucuğunu
işaretlemeyi unutmayın.

**3) Sanal ortam (venv) oluştur**

Proje kodunun kullandığı `.venv` klasörü de repoya dahil değildir, bu yüzden
her yeni bilgisayarda bir kere oluşturulması gerekir:

```bash
python -m venv .venv
```

**4) Sanal ortamı aktive et**

PowerShell'de:

```bash
.\.venv\Scripts\Activate.ps1
```

("Activate.ps1 çalıştırılamıyor" gibi bir hata alırsan, PowerShell'i yönetici
olarak açıp bir kere şunu çalıştır: `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`)

**5) Gerekli kütüphaneleri kur**

```bash
.\.venv\Scripts\pip.exe install ultralytics opencv-python numpy albumentations
```

Bu işlem birkaç dakika sürebilir (özellikle `ultralytics` ile birlikte gelen
PyTorch kütüphanesi büyüktür).

**6) Model dosyalarını (weights) manuel olarak ekle**

`runs/` klasörü (eğitilmiş model ağırlıkları - `*.pt` dosyaları) boyutu
nedeniyle GitHub'a yüklenmemiştir. `live_combined_test.py` ve
`live_person_detection.py` çalışması için şu dosyaların projede olması
gerekir:

```
runs\person_deneyap_final\weights\best.pt
runs\traffic_light_classifier\weights\best.pt
```

Bu dosyaları USB, Google Drive/WeTransfer vb. bir yolla ayrıca gönder ve
yukarıdaki klasör yapısına göre projenin içine kopyala.

**7) ESP32 kameranın IP adresini güncelle**

Kamera her ağa bağlandığında farklı bir IP alabilir. Kullanmak istediğin
dosyanın (örn. `live_combined_test.py`) başındaki `ESP32_IP` değişkenini
Deneyap kartın Serial Monitor çıktısında görünen gerçek IP adresiyle
değiştir.

## Kullanım

Sanal ortamı aktive ettikten sonra (adım 4), betikleri şu şekilde çalıştırabilirsin:

```bash
.\.venv\Scripts\python.exe live_combined_test.py
```

Bu, yaya tespiti + trafik ışığı renk sınıflandırmasını birlikte çalıştıran
ana canlı test betiğidir. Diğer betikler için: 

**Kamera bağlantısını test et:**

```bash
.\.venv\Scripts\python.exe camera_test.py
```

**Ham görselleri etiketle:**

```bash
.\.venv\Scripts\python.exe label_images.py
```

**Veri setine augmentation uygula:**

```bash
.\.venv\Scripts\python.exe augment_dataset.py
```

**Canlı kişi tespiti çalıştır:**

```bash
.\.venv\Scripts\python.exe live_person_detection.py
```

ESP32 kameranın IP adresini kendi ağınıza göre ilgili dosyalardaki `ESP32_IP`
değişkeninden güncelleyin.

## Veri setleri ve model ağırlıkları

Veri seti klasörleri (`dataset*`, `datasets/`, `deneyap_images*`), eğitim
çıktıları (`runs/`) ve model ağırlık dosyaları (`*.pt`) boyut nedeniyle bu
depoya dahil edilmemiştir (`.gitignore` içinde hariç tutulmuştur).

<h2 align="center">Additional Project Images</h2>

<h3 align="center">Physical Prototype</h3>

<p align="center">
  <img
    src="https://github.com/user-attachments/assets/21643539-e4ba-4413-9b79-d9722426d471"
    alt="Physical prototype of the smart traffic light system"
    width="650"
  />
</p>

<p align="center">
  <i>Physical prototype containing the road model, pedestrian figure, traffic light module, ESP32 board and camera.</i>
</p>

<br>

<h3 align="center">Pedestrian Detection Test</h3>

<p align="center">
  <img
    src="https://github.com/user-attachments/assets/112c8945-3fae-4c38-822d-bdf14cd91173"
    alt="YOLO pedestrian detection test"
    width="900"
  />
</p>

<p align="center">
  <i>Example result showing the trained YOLO model detecting the toy pedestrian with a bounding box and confidence score.</i>
</p>

<br>
