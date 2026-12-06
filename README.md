# Procurement Agent

Satın alma ve şantiye maliyeti verilerini güvenli biçimde sorgulayan karar destek paneli. Claude ile AI agent katmanı için tasarlanmış bir altyapı: **salt-okunur veritabanı rolü**, **doğrulamalı sorgu katmanı** ve **denetim günlüğü** hazır.

> **Durum:** Panel ve güvenlik altyapısı çalışıyor. Serbest metinle soru soran Claude agent katmanı (tool use) çalışıyor; her cevapla birlikte kullanılan SQL gösterilir. Veriler tamamen kurgusaldır.

## Ekran görüntüleri

| Bütçe durumu | Çimento: fiyat ve teslimat | Bekleyen teklifler |
|---|---|---|
| ![Bütçe](docs/screenshots/budget.png) | ![Çimento](docs/screenshots/cement.png) | ![Bekleyen](docs/screenshots/pending.png) |

**Claude agent:** serbest metinle soru sorulur; agent salt-okunur SQL yazar, cevapla birlikte kullandığı sorgu ve gerçek satır sayısı gösterilir.

![Claude agent](docs/screenshots/agent.png)

**Haftalık rapor** (`/report.html`): bütçe riski, en çok harcama yapılan tedarikçiler ve karar bekleyen teklifler tek sayfada; SQL ve kural tabanlı cümlelerle üretilir, yapay zekâ kullanmaz. Yazdırılabilir.

![Haftalık rapor](docs/screenshots/report.png)

Verideki hikâyeler bilinçli kurgulandı: İzmir ve Antalya projeleri bütçeyi aşıyor; Uludağ Çimento en ucuz ama en yavaş, Sağlam Beton en pahalı ama en hızlı tedarikçi. Bu, "en ucuz mu en hızlı mı?" gibi gerçek bir karar ikilemi yaratır.

## Mimari

```mermaid
flowchart LR
    U[Kullanıcı / Tarayıcı] --> F[Web paneli<br/>HTML + JS]
    F --> A[FastAPI]
    A --> Q[Sorgu katmanı<br/>doğrulama · satır sınırı · log]
    Q -->|agent_ro<br/>salt-okunur| D[(PostgreSQL 16)]
    A --> C[Claude API<br/>tool use]
    C --> Q
```

Claude SQL'i kendisi çalıştırmaz: sadece "şu sorguyu çalıştır" isteği üretir, bu isteği **sorgu katmanı** doğrulayıp çalıştırır. Veritabanına erişen tek nokta burası.

## Güvenlik modeli

Bir dil modeli yanlış anlayabilir veya kandırılabilir. Bu yüzden "agent'a DELETE yazma" demek yerine garantiyi veritabanına bırakıyoruz:

| Katman | Ne yapar | Doğrulama |
|---|---|---|
| `GRANT` yetkileri | Rol yalnızca 5 tabloda `SELECT` yapabilir | `DELETE`/`INSERT` → `permission denied`, `DROP` → `must be owner` |
| `statement_timeout = 5s` | Ağır sorguyu keser | `pg_sleep(10)` iptal edilir |
| `CONNECTION LIMIT 5` | Bağlantı sayısını sınırlar | Rol tanımında |
| `default_transaction_read_only` | İkinci emniyet | Oturum içinden kapatılabilir, bu yüzden tek başına güvenilmez; kapatılsa bile `GRANT` engeller |
| Sorgu doğrulayıcı | Tek ifade, yalnızca `SELECT`/`WITH`, yasak kelime taraması | `WITH x AS (DELETE ...)` yakalanır |
| Sonuç sınırı | En fazla 100 satır, `truncated` bayrağı | Bağlam ve maliyet kontrolü |
| Denetim günlüğü | Her sorgu `logs/queries.jsonl` dosyasına yazılır | Başarılı ve reddedilen sorgular |

Şifreler `.env` dosyasında tutulur ve repoya girmez; `.env.example` gereken değişkenleri gösterir.

## Teknolojiler

Python · FastAPI · PostgreSQL 16 · Docker Compose · psycopg 3 · düz HTML/JS (bağımlılıksız panel)

## Kurulum

```bash
git clone https://github.com/sumeyyeisen/procurement-agent.git
cd procurement-agent

# 1) Ortam değişkenleri
cp .env.example .env
# .env içinde iki şifreyi doldurun, örn: openssl rand -hex 16
# Serbest soru kutusu için ANTHROPIC_API_KEY ekleyin (isteğe bağlı; anahtarsız panel ve rapor çalışır)

# 2) Veritabanı (tablolar ve salt-okunur rol otomatik oluşur)
docker compose up -d
sleep 20                             # ilk kurulumda veritabanının hazırlanmasını bekleyin

# 3) Backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python seed.py                       # kurgusal veriyi yükler
uvicorn main:app --port 8000
```

Panel: http://localhost:8000 · API dokümantasyonu: http://localhost:8000/docs

> Veritabanı dışarıya **5433** portundan açılır (yerel PostgreSQL ile çakışmamak için).

## Proje yapısı

```
db/init/            Şema ve salt-okunur rol betikleri (ilk kurulumda çalışır)
backend/db.py       Güvenli sorgu katmanı
backend/queries.py  Hazır sorular
backend/main.py     FastAPI uygulaması
backend/seed.py     Kurgusal veri üretici
frontend/           Web paneli
```

## Testler

```bash
cd backend
pip install -r requirements-dev.txt
pytest -v          # entegrasyon testleri için önce: docker compose up -d
```

33 test: birim testleri sorgu doğrulayıcıyı, entegrasyon testleri satır sınırını, zaman aşımını, denetim günlüğünü ve **doğrulayıcı atlatılsa bile veritabanının yazmayı engellediğini** kontrol eder. Testler sırasında `SELECT ... INTO` ile tablo oluşturmanın doğrulayıcıdan geçtiği fark edilip kapatıldı.

## Değerlendirme

`backend/eval_agent.py`, `backend/evals/questions.json` içindeki her soru için doğru cevabı bağımsız bir SQL ile hesaplar ve agent'ın cevabında bu değerlerin geçip geçmediğini kontrol eder. Cevabı veritabanında olmayan sorularda (`"expect": "no_data"`) agent'ın veri olmadığını söylemesini ve sayı uydurmamasını bekler.

```bash
cd backend
python eval_agent.py     # ANTHROPIC_API_KEY ve çalışan veritabanı gerekir
```

Son çalıştırma: **6 sorudan 6'sı doğru.** Bu bir kalite garantisi değil, regresyon kontrolüdür:
- Set küçüktür ve soruları geliştirici yazmıştır.
- Kontrol, doğru değerin cevapta geçip geçmediğine bakar; yorumun doğruluğunu ölçmez.
- Cevapsız soru kontrolü anahtar kelimeye dayanır.

## Bilinen sınırlamalar

- `/api/ask` için kimlik doğrulama yok; yalnızca istek sınırı var (dakikada 5, günde 50 soru, bellek içi, sunucu yeniden başlayınca sıfırlanır). İnternete açılacaksa kimlik doğrulama ve paylaşılan bir sınırlayıcı (ör. Redis) eklenmelidir.
- Sorgu doğrulayıcı kural tabanlıdır ve zararsız bazı sorguları da reddedebilir (ör. metin değeri olarak `update`). Kural tabanlı kontrol kusursuz olamaz; asıl güvenlik garantisi veritabanı yetkilerindedir (`agent_ro` rolü).
- Dil modeli sayıları yanlış söyleyebilir. Bu yüzden her cevapla birlikte kullanılan SQL ve gerçek satır sayısı gösterilir, tüm sorgular denetim günlüğüne yazılır.
- Agent'ın şema bilgisi `agent.py` içinde elle yazılıdır; şema değişirse güncellenmelidir.
- Canlı agent testi yalnızca bir soruyu ve tek bir anahtar kelimeyi kontrol eder; cevap kalitesi elle değerlendirilmiştir.

## Yol haritası

- [x] Şema, kurgusal veri, salt-okunur rol
- [x] Güvenli sorgu katmanı ve denetim günlüğü
- [x] Web paneli ve hazır sorular
- [x] Claude tool use ile serbest metin soruları
- [x] Haftalık yönetici raporu (kural tabanlı, `/report.html`)
- [x] Otomatik testler (sorgu doğrulayıcı ve veritabanı yetkileri)

## Geliştirme süreci

Bu proje Claude ile birlikte, adım adım geliştirildi. Mimari kararlar (rol ve yetki modeli, katmanlı koruma, veri tasarımı) üzerinde tartışarak ilerledim ve güvenlik iddialarının her birini gerçek komutlarla test ettim.
