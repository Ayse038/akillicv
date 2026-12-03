# ---- Ayarlar ----
VERI_KLASORU = "fer2013"
EPOCH_SAYISI = 25
BATCH_BOYUTU = 64
OGRENME_ORANI = 0.001
DOGRULAMA_ORANI = 0.1          # eğitim verisinin %10'u doğrulama için ayrılır
MODEL_DOSYASI = "duygu_cnn.pt"

# ---- Kod ----
import os
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib
matplotlib.use("Agg")          # grafikleri ekranda açmadan dosyaya kaydeder
import matplotlib.pyplot as plt

torch.manual_seed(42)
cihaz = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Kullanılan cihaz:", cihaz)

# 1) Veri: eğitimde resimleri hafifçe çevirip döndürüyoruz (veri artırma), test/doğrulamada yok
egitim_donusumu = transforms.Compose([
    transforms.Grayscale(1),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(10),
    transforms.ToTensor(),
    transforms.Normalize((0.5,), (0.5,)),
])
test_donusumu = transforms.Compose([
    transforms.Grayscale(1),
    transforms.ToTensor(),
    transforms.Normalize((0.5,), (0.5,)),
])

egitim_verisi = datasets.ImageFolder(os.path.join(VERI_KLASORU, "train"), egitim_donusumu)
dogrulama_verisi = datasets.ImageFolder(os.path.join(VERI_KLASORU, "train"), test_donusumu)
test_verisi = datasets.ImageFolder(os.path.join(VERI_KLASORU, "test"), test_donusumu)
sinif_adlari = egitim_verisi.classes
print("Sınıflar:", sinif_adlari)

# Eğitim verisinin bir kısmını doğrulama için ayır (en iyi epoch'u test verisine bakmadan seçmek için)
tum_indeksler = torch.randperm(len(egitim_verisi)).tolist()
dogrulama_sayisi = int(len(tum_indeksler) * DOGRULAMA_ORANI)
dogrulama_indeksleri = tum_indeksler[:dogrulama_sayisi]
egitim_indeksleri = tum_indeksler[dogrulama_sayisi:]

egitim_yukleyici = DataLoader(Subset(egitim_verisi, egitim_indeksleri), batch_size=BATCH_BOYUTU, shuffle=True)
dogrulama_yukleyici = DataLoader(Subset(dogrulama_verisi, dogrulama_indeksleri), batch_size=BATCH_BOYUTU)
test_yukleyici = DataLoader(test_verisi, batch_size=BATCH_BOYUTU)
print(f"Eğitim: {len(egitim_indeksleri)}, doğrulama: {dogrulama_sayisi}, test: {len(test_verisi)} resim")


# 2) Model: 3 evrişim bloğu + sınıflandırıcı katmanlar (48x48 -> 24 -> 12 -> 6)
def blok(giris, cikis):
    return nn.Sequential(
        nn.Conv2d(giris, cikis, 3, padding=1), nn.BatchNorm2d(cikis), nn.ReLU(),
        nn.Conv2d(cikis, cikis, 3, padding=1), nn.BatchNorm2d(cikis), nn.ReLU(),
        nn.MaxPool2d(2), nn.Dropout(0.25),
    )


class DuyguCNN(nn.Module):
    def __init__(self, sinif_sayisi):
        super().__init__()
        self.evrisim = nn.Sequential(blok(1, 32), blok(32, 64), blok(64, 128))
        self.siniflandirici = nn.Sequential(
            nn.Flatten(),
            nn.Linear(128 * 6 * 6, 256), nn.ReLU(), nn.Dropout(0.5),
            nn.Linear(256, sinif_sayisi),
        )

    def forward(self, x):
        return self.siniflandirici(self.evrisim(x))


model = DuyguCNN(len(sinif_adlari)).to(cihaz)
kayip_fonksiyonu = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=OGRENME_ORANI)
ogrenme_plani = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, factor=0.5, patience=2)


def bir_tur_calistir(yukleyici, egit):
    # egit=True ise model öğrenir, False ise sadece ölçüm yapılır
    model.train(egit)
    toplam_kayip, dogru, toplam = 0.0, 0, 0
    with torch.set_grad_enabled(egit):
        for resimler, etiketler in yukleyici:
            resimler, etiketler = resimler.to(cihaz), etiketler.to(cihaz)
            tahminler = model(resimler)
            kayip = kayip_fonksiyonu(tahminler, etiketler)
            if egit:
                optimizer.zero_grad()
                kayip.backward()
                optimizer.step()
            toplam_kayip += kayip.item() * len(etiketler)
            dogru += (tahminler.argmax(1) == etiketler).sum().item()
            toplam += len(etiketler)
    return toplam_kayip / toplam, dogru / toplam


# 3) Eğitim
gecmis = {"egitim_basari": [], "dogrulama_basari": [], "egitim_kayip": [], "dogrulama_kayip": []}
en_iyi_dogrulama = 0.0
for epoch in range(1, EPOCH_SAYISI + 1):
    e_kayip, e_basari = bir_tur_calistir(egitim_yukleyici, egit=True)
    d_kayip, d_basari = bir_tur_calistir(dogrulama_yukleyici, egit=False)
    ogrenme_plani.step(d_kayip)
    gecmis["egitim_kayip"].append(e_kayip)
    gecmis["dogrulama_kayip"].append(d_kayip)
    gecmis["egitim_basari"].append(e_basari)
    gecmis["dogrulama_basari"].append(d_basari)
    print(f"Epoch {epoch}/{EPOCH_SAYISI}  eğitim: %{e_basari * 100:.1f}  doğrulama: %{d_basari * 100:.1f}")
    if d_basari > en_iyi_dogrulama:
        en_iyi_dogrulama = d_basari
        torch.save({"agirliklar": model.state_dict(), "siniflar": sinif_adlari}, MODEL_DOSYASI)

# 4) Eğitim grafiği
plt.figure(figsize=(9, 4))
plt.subplot(1, 2, 1)
plt.plot(gecmis["egitim_kayip"], label="eğitim")
plt.plot(gecmis["dogrulama_kayip"], label="doğrulama")
plt.title("Kayıp (loss)")
plt.xlabel("Epoch")
plt.legend()
plt.subplot(1, 2, 2)
plt.plot(gecmis["egitim_basari"], label="eğitim")
plt.plot(gecmis["dogrulama_basari"], label="doğrulama")
plt.title("Doğruluk (accuracy)")
plt.xlabel("Epoch")
plt.legend()
plt.tight_layout()
plt.savefig("egitim_grafigi.png", dpi=120)
plt.close()

# 5) Test: en iyi modeli yükleyip hiç görmediği test verisiyle ölç
model.load_state_dict(torch.load(MODEL_DOSYASI, map_location=cihaz)["agirliklar"])
model.eval()
tum_tahminler, tum_etiketler = [], []
with torch.no_grad():
    for resimler, etiketler in test_yukleyici:
        tahminler = model(resimler.to(cihaz)).argmax(1).cpu()
        tum_tahminler += tahminler.tolist()
        tum_etiketler += etiketler.tolist()

dogru = sum(t == e for t, e in zip(tum_tahminler, tum_etiketler))
print(f"\nTest doğruluğu: %{dogru / len(tum_etiketler) * 100:.1f}")
print(classification_report(tum_etiketler, tum_tahminler, target_names=sinif_adlari, digits=3))

# 6) Karışıklık matrisi
matris = confusion_matrix(tum_etiketler, tum_tahminler)
plt.figure(figsize=(7, 6))
plt.imshow(matris, cmap="Blues")
plt.xticks(range(len(sinif_adlari)), sinif_adlari, rotation=45)
plt.yticks(range(len(sinif_adlari)), sinif_adlari)
for satir in range(len(sinif_adlari)):
    for sutun in range(len(sinif_adlari)):
        plt.text(sutun, satir, matris[satir, sutun], ha="center", va="center", fontsize=8)
plt.xlabel("Tahmin")
plt.ylabel("Gerçek")
plt.title("Karışıklık matrisi")
plt.tight_layout()
plt.savefig("karisiklik_matrisi.png", dpi=120)
print("Kaydedildi:", MODEL_DOSYASI, "egitim_grafigi.png", "karisiklik_matrisi.png")
