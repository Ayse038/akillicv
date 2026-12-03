# AkıllıCV — Hafta 4

Bu hafta görüntü işleme modülünün ilk modelini yaptım: yüz ifadesinden duygu sınıflandıran bir
CNN'i hazır model kullanmadan sıfırdan eğittim.

## Bu hafta neler yaptım?

1. **FER-2013 veri setini hazırladım.** Kaggle'dan indirdim, `train` ve `test` klasörleri olarak
   projeye koydum.
2. **Kendi CNN modelimi yazdım.** 3 evrişim bloklu bir ağ kurdum, hazır/pretrained model
   kullanmadım.
3. **Modeli eğittim ve test ettim.** 25 epoch eğittim, test verisinde doğruluk, F1 ve karışıklık
   matrisini çıkardım.

## Dosyalar

| Dosya | Ne yapıyor? |
|---|---|
| `duygu_cnn_egit.py` | Modeli kurup eğitiyor, test sonuçlarını ve grafikleri kaydediyor |
| `egitim_grafigi.png` | Epoch'lara göre kayıp ve doğruluk grafiği |
| `karisiklik_matrisi.png` | Test verisinde hangi duygunun neyle karıştığını gösteren matris |
| `duygu_cnn.pt` | Eğitilmiş model ağırlıkları |

Veri seti (`fer2013` klasörü) çok büyük olduğu için GitHub'a yüklemedim.

## Veri seti

FER-2013: 48x48 piksel gri tonlamalı yüz resimleri, 7 duygu sınıfı (angry, disgust, fear, happy,
neutral, sad, surprise). Eğitim verisinin %10'unu doğrulama için ayırdım.

| Küme | Resim sayısı |
|---|---|
| Eğitim | 25.839 |
| Doğrulama | 2.870 |
| Test | 7.178 |

## Model ve eğitim

- 3 blok: her blokta 2 evrişim (Conv) + BatchNorm + ReLU, sonra MaxPool ve Dropout (32, 64 ve
  128 filtre)
- Sonra düzleştirme, 256 nöronlu katman, Dropout ve 7 sınıflı çıkış katmanı
- Adam (öğrenme oranı 0,001), batch boyutu 64, 25 epoch
- Veri artırma: yatay çevirme ve en fazla 10 derece döndürme
- En iyi epoch doğrulama doğruluğuna göre seçildi, test verisine bakılmadı

## Sonuçlar

Test doğruluğu **%60,7**, macro F1 **0,50**.

| Duygu | Precision | Recall | F1 |
|---|---|---|---|
| angry | 0,556 | 0,430 | 0,485 |
| disgust | 0,000 | 0,000 | 0,000 |
| fear | 0,436 | 0,238 | 0,308 |
| happy | 0,778 | 0,899 | 0,834 |
| neutral | 0,604 | 0,563 | 0,583 |
| sad | 0,423 | 0,629 | 0,506 |
| surprise | 0,761 | 0,757 | 0,759 |

![Eğitim grafiği](egitim_grafigi.png)

![Karışıklık matrisi](karisiklik_matrisi.png)

## Gözlemler

- En iyi tanınan duygular `happy` ve `surprise`.
- `disgust` sınıfında hiç doğru tahmin yok. Veri setinde bu sınıftan çok az resim var (testte
  111, diğerlerinde 800-1700), bu yüzden model onu öğrenemedi.
- Doğruluk (%60,7) macro F1'den (0,50) yüksek, çünkü sınıflar dengesiz.
- Eğitim doğruluğu doğrulamadan düşük çıktı. Eğitimde Dropout ve veri artırma açık olduğu için
  model orada daha zor çalışıyor.
- Doğruluk son epoch'larda hâlâ yükseliyordu, daha uzun eğitimle biraz daha artabilir.


## Nasıl çalıştırılır?

1. Kütüphaneleri yükle:
   ```
   pip install -r requirements.txt
   ```
2. Kaggle'dan FER-2013 (msambare) veri setini indirip `fer2013/train` ve `fer2013/test`
   klasörleri olacak şekilde proje klasörüne koy.
3. Çalıştır:
   ```
   python duygu_cnn_egit.py
   ```

## Bu hafta öğrendiklerim

- Bir CNN'in katmanlarının ne işe yaradığını ve eğitim döngüsünün nasıl kurulduğunu
- Eğitim, doğrulama ve test verisinin neden ayrı tutulması gerektiğini
- Doğruluğun tek başına yeterli olmadığını, sınıf dengesizliğinde F1'e bakmak gerektiğini
- Veri artırmanın ve Dropout'un modeli aşırı öğrenmeden koruduğunu

## Sıradaki adım

Yüz tespiti modeli için WIDER FACE veri setini hazırlamak ve eğitimi Google Colab'da yapmak.
`disgust` gibi az örnekli sınıflar için sınıf ağırlığı denemek.
