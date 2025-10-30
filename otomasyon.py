import gspread
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.exceptions import RefreshError
import os
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- BÖLÜM 1: E-POSTA İÇİN AYARLAR (OAuth 2.0) ---
# Kapsam: Gmail API'ye tam erişim (e-posta gönderebilmek için)
SCOPES = ['https://www.googleapis.com/auth/gmail.send']
# Python kodumuzun, kullanıcının e-posta göndermesine izin verip vermediğini
# hatırlaması için oluşturacağı dosyanın adı.
TOKEN_DOSYASI = 'token.json' # Bu dosya, kod ilk çalıştığında otomatik oluşacak

# --- BÖLÜM 2: E-TABLO İÇİN AYARLAR (Hizmet Hesabı) ---
# Google E-Tablo anahtarımızın dosya adı (Bölüm 1'de yaptık)
SERVICE_ACCOUNT_DOSYASI = 'credentials.json'
# Google E-Tablomuzun tam adı
E_TABLO_ADI = "Başlıksız form (Yanıtlar)"
# Google E-Tablomuzdaki çalışma sayfasının adı (Genellikle 'Form Yanıtları 1')
CALISMA_SAYFASI_ADI = "Form Yanıtları 1"

def gmail_servisi_olustur():
    """
    Gmail API servisini OAuth 2.0 ile oluşturur.
    'client_secret.json' dosyasını kullanır.
    İlk çalıştırmada kullanıcıdan tarayıcı üzerinden izin ister.
    """
    creds = None
    # 'token.json' dosyası, kullanıcının izinlerini saklar.
    # Daha önce izin verdiysek, tekrar sormamak için onu okuruz.
    if os.path.exists(TOKEN_DOSYASI):
        creds = Credentials.from_authorized_user_file(TOKEN_DOSYASI, SCOPES)
    
    # Eğer geçerli bir 'creds' yoksa (veya süresi dolmuşsa), kullanıcıdan
    # yeni izin isteriz.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                # Süresi dolmuşsa yenilemeyi dene
                creds.refresh(None) # Request objesi None olabilir
            except RefreshError:
                # Yenileme başarısızsa, dosyayı sil ve baştan başla
                os.remove(TOKEN_DOSYASI)
                return gmail_servisi_olustur() # Fonksiyonu tekrar çağır
            except Exception as e:
                # Diğer nadir hatalar
                print(f"Token yenileme hatasi: {e}")
                os.remove(TOKEN_DOSYASI)
                return gmail_servisi_olustur() # Fonksiyonu tekrar çağır
        else:
            # Bu, 'client_secret.json' dosyamızı kullanır.
            # Bize tarayıcıda bir izin ekranı açar.
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secret.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Gelecekte tekrar sormaması için izinleri 'token.json' dosyasına kaydeder.
        with open(TOKEN_DOSYASI, 'w') as token:
            token.write(creds.to_json())
    
    # Gmail API servisini oluştur ve geri döndür
    service = build('gmail', 'v1', credentials=creds)
    return service

def e_posta_gonder(servis, kime_eposta, kime_isim):
    """
    Gmail servisini kullanarak e-posta taslağı oluşturur ve gönderir.
    """
    try:
        # E-posta mesajını oluştur
        mesaj = MIMEMultipart()
        mesaj['to'] = kime_eposta
        mesaj['from'] = 'me' # 'me' kelimesi, izin veren hesabı (seni) temsil eder
        mesaj['subject'] = f"Devrim Otomasyonu Projesi Başarılı, {kime_isim}!"
        
        # E-postanın gövdesi
        govde = f"""
        Merhaba {kime_isim},

        Bu, Selin İrem Fodul'un "Devrim Otomasyonu" projesi kapsamında gönderilen
        otomatik bir e-postadır.
        
        Google E-Tablolar'dan verini başarıyla okuduk ve Gmail API kullanarak
        bu e-postayı sana gönderiyoruz.
        
        Tebrikler, otomasyon çalışıyor!
        
        Saygılar,
        Otomasyon Botu (Selin adına)
        """
        
        mesaj.attach(MIMEText(govde, 'plain'))
        
        # Gmail API'nin anlayacağı formata (Base64) çevir
        raw_mesaj = base64.urlsafe_b64encode(mesaj.as_bytes()).decode('utf-8')
        
        # Mesajı gönder
        gonderilen_mesaj = servis.users().messages().send(
            userId='me',
            body={'raw': raw_mesaj}
        ).execute()
        
        print(f"E-posta başarıyla gönderildi: {kime_eposta}")
        return True
        
    except Exception as e:
        print(f"HATA: E-posta gönderilemedi ({kime_eposta}): {e}")
        return False

def e_tabloyu_kontrol_et_ve_mail_at():
    print("Otomasyon başlıyor...")
    print(f"'{E_TABLO_ADI}' E-Tablosuna bağlanılıyor...")
    
    # --- E-TABLO BAĞLANTISI (Bölüm 1 anahtarı ile) ---
    try:
        sa = gspread.service_account(filename=SERVICE_ACCOUNT_DOSYASI)
        sh = sa.open(E_TABLO_ADI)
        worksheet = sh.worksheet(CALISMA_SAYFASI_ADI)
        print("E-Tabloya başarıyla bağlanıldı.")
    except Exception as e:
        print(f"HATA: E-Tabloya bağlanılamadı. '{E_TABLO_ADI}' veya '{CALISMA_SAYFASI_ADI}' adını kontrol et.")
        print(f"Hata detayı: {e}")
        return

    # --- GMAIL BAĞLANTISI (Bölüm 2 anahtarı ile) ---
    print("Gmail servisi oluşturuluyor... (İlk çalıştırmada tarayıcıda izin gerekebilir)")
    try:
        gmail_service = gmail_servisi_olustur()
        print("Gmail servisi hazır.")
    except Exception as e:
        print(f"HATA: Gmail servisi oluşturulamadı. 'client_secret.json' dosyanı kontrol et.")
        print(f"Hata detayı: {e}")
        return

    # --- ANA DÖNGÜ ---
    # Tüm verileri sözlük (dictionary) listesi olarak al
    try:
        veriler = worksheet.get_all_records()
    except Exception as e:
        print(f"HATA: E-Tablodan veriler okunamadı. Sütun başlıklarını (İsim, E-posta, DURUM) kontrol et.")
        print(f"Hata detayı: {e}")
        return
        
    print(f"{len(veriler)} adet kayıt bulundu.")
    
    gonderilen_sayisi = 0
    satir_numarasi = 1 # Başlık satırı 1. satırda

    for satir in veriler:
        satir_numarasi += 1 # E-Tablodaki gerçek satır numarasını tut (başlık hariç)
        
        # Gerekli sütunları al
        isim = satir.get('İsim')
        eposta = satir.get('E-posta')
        durum = satir.get('DURUM')
        
        if isim is None or eposta is None or durum is None:
            print(f"UYARI: {satir_numarasi}. satırda 'İsim', 'E-posta' veya 'DURUM' sütun başlığı bulunamadı. Atlanıyor.")
            continue
            
        # Eğer 'DURUM' sütunu BOŞ ise
        if durum == "":
            print(f"Yeni kayıt bulundu: {isim} ({eposta}). E-posta gönderiliyor...")
            
            # E-postayı gönder
            basarili_mi = e_posta_gonder(gmail_service, eposta, isim)
            
            if basarili_mi:
                # E-posta gönderildiyse, E-Tablodaki 'DURUM' sütununu güncelle
                try:
                    # 'DURUM' sütununun hangi harfte olduğunu dinamik olarak bul
                    durum_sutun_harfi = gspread.utils.rowcol_to_a1(1, worksheet.find('DURUM').col)[0]
                    # O satırdaki doğru hücreyi güncelle
                    worksheet.update_acell(f"{durum_sutun_harfi}{satir_numarasi}", "E-posta Gönderildi")
                    
                    print(f"E-Tabloda {isim} için DURUM güncellendi.")
                    gonderilen_sayisi += 1
                except Exception as e:
                    print(f"UYARI: E-posta gönderildi ama E-Tabloda DURUM güncellenemedi: {e}")
            
            else:
                print(f"E-posta gönderilemediği için {isim} için DURUM güncellenmedi.")

        else:
            # Durum sütunu boş değilse (doluysa), atla
            pass
            
    print("--- Otomasyon Tamamlandı ---")
    if gonderilen_sayisi == 0:
        print("Tüm kayıtlar zaten günceldi. Yeni e-posta gönderilmedi.")
    else:
        print(f"Toplam {gonderilen_sayisi} adet yeni e-posta gönderildi.")


# --- KODU BAŞLAT ---
if __name__ == '__main__':
    # E-tabloyu kontrol et ve e-postaları gönder
    e_tabloyu_kontrol_et_ve_mail_at()
