import gspread
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.exceptions import RefreshError
import os
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SCOPES = ['https://www.googleapis.com/auth/gmail.send']
TOKEN_DOSYASI = 'token.json' 

SERVICE_ACCOUNT_DOSYASI = 'credentials.json'
E_TABLO_ADI = "Başlıksız form (Yanıtlar)"
CALISMA_SAYFASI_ADI = "Form Yanıtları 1"

def gmail_servisi_olustur():
    creds = None
    if os.path.exists(TOKEN_DOSYASI):
        creds = Credentials.from_authorized_user_file(TOKEN_DOSYASI, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(None) 
            except RefreshError:
                os.remove(TOKEN_DOSYASI)
                return gmail_servisi_olustur() 
            except Exception as e:
                print(f"Token yenileme hatasi: {e}")
                os.remove(TOKEN_DOSYASI)
                return gmail_servisi_olustur()
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secret.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open(TOKEN_DOSYASI, 'w') as token:
            token.write(creds.to_json())
    
    service = build('gmail', 'v1', credentials=creds)
    return service

def e_posta_gonder(servis, kime_eposta, kime_isim):
    try:
        mesaj = MIMEMultipart()
        mesaj['to'] = kime_eposta
        mesaj['from'] = 'me' 
        mesaj['subject'] = f"Devrim Otomasyonu Başarılı, {kime_isim}!"
        
        govde = f"""
        Merhaba {kime_isim},

        Bu, Selin İrem Fodul'un "Devrim Otomasyonu" projem kapsamında gönderilen
        otomatik bir e-postadır.
        
        Saygılar,
        Selin 
        """
        
        mesaj.attach(MIMEText(govde, 'plain'))
        raw_mesaj = base64.urlsafe_b64encode(mesaj.as_bytes()).decode('utf-8')
        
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
    
    try:
        sa = gspread.service_account(filename=SERVICE_ACCOUNT_DOSYASI)
        sh = sa.open(E_TABLO_ADI)
        worksheet = sh.worksheet(CALISMA_SAYFASI_ADI)
        print("E-Tabloya başarıyla bağlanıldı.")
    except Exception as e:
        print(f"HATA: E-Tabloya bağlanılamadı. '{E_TABLO_ADI}' veya '{CALISMA_SAYFASI_ADI}' adını kontrol et.")
        print(f"Hata detayı: {e}")
        return
    print("Gmail servisi oluşturuluyor... (İlk çalıştırmada tarayıcıda izin gerekebilir)")
    try:
        gmail_service = gmail_servisi_olustur()
        print("Gmail servisi hazır.")
    except Exception as e:
        print(f"HATA: Gmail servisi oluşturulamadı. 'client_secret.json' dosyanı kontrol et.")
        print(f"Hata detayı: {e}")
        return
    try:
        veriler = worksheet.get_all_records()
    except Exception as e:
        print(f"HATA: E-Tablodan veriler okunamadı. Sütun başlıklarınıkontrol et.")
        print(f"Hata detayı: {e}")
        return
        
    print(f"{len(veriler)} adet kayıt bulundu.")
    
    gonderilen_sayisi = 0
    satir_numarasi = 1 

    for satir in veriler:
        satir_numarasi += 1
        
        isim = satir.get('İsim')
        eposta = satir.get('E-posta')
        durum = satir.get('DURUM')
        
        if isim is None or eposta is None or durum is None:
            print(f"UYARI: {satir_numarasi}. satırda 'İsim', 'E-posta' veya 'DURUM'başlığı yok. Atlanıyor.")
            continue
            
        if durum == "":
            print(f"Yeni kayıt bulundu: {isim} ({eposta}). E-posta gönderiliyor...")

            basarili_mi = e_posta_gonder(gmail_service, eposta, isim)
            
            if basarili_mi:
                try:
                    durum_sutun_harfi = gspread.utils.rowcol_to_a1(1, worksheet.find('DURUM').col)[0]
                    worksheet.update_acell(f"{durum_sutun_harfi}{satir_numarasi}", "E-posta Gönderildi")
                    
                    print(f"E-Tabloda {isim} için DURUM güncellendi.")
                    gonderilen_sayisi += 1
                except Exception as e:
                    print(f"UYARI: E-posta gönderildi ama E-Tabloda DURUM güncellenemedi: {e}")
            
            else:
                print(f"E-posta gönderilemediği için {isim} için DURUM güncellenmedi.")

        else:
            pass
            
    print("Otomasyon Tamamlandı")
    if gonderilen_sayisi == 0:
        print("Yeni e-posta gönderilmedi.")
    else:
        print(f"Toplam {gonderilen_sayisi} adet yeni e-posta gönderildi.")

if __name__ == '__main__':
    e_tabloyu_kontrol_et_ve_mail_at()
