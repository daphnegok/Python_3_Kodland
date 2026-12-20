# Task Manager Discord Bot

## 1. Proje Hakkında

Task Manager Discord Bot, küçük ekiplerin görevlerini Discord kanalları üzerinden yönetebilmesi amacıyla geliştirilmiş, Python tabanlı bir uygulamadır. Uygulama; görev oluşturma, görevleri listeleme, görev silme ve görevleri tamamlandı olarak işaretleme işlevlerini sunar. Görev kayıtları SQLite veritabanında kalıcı olarak saklanır.

Tamamlanan görevler için `!celebrate` komutu kullanılarak Reve API aracılığıyla bir kutlama görseli oluşturulması ve ilgili Discord kanalında paylaşılması hedeflenmiştir. Görsel üretimi için geçerli bir Reve API anahtarı ve erişilebilir bir API servisi gereklidir.

## 2. Özellikler

- Görev ekleme ve benzersiz görev numarası oluşturma.
- Kayıtlı görevleri tamamlanma durumlarıyla birlikte listeleme.
- Görevleri görev numarasına göre silme.
- Görevleri tamamlandı olarak işaretleme.
- Tamamlanmış görevler için Reve API üzerinden kutlama görseli üretme ve Discord kanalında paylaşma.
- Görev verilerini SQLite veritabanında saklama.
- Temel veritabanı işlemleri ve Discord komutları için pytest tabanlı otomatik testler.

## 3. Kullanılan Teknolojiler

- Python 3.10 veya üzeri
- discord.py 2.x
- SQLite3 (Python standart kütüphanesi)
- Requests
- python-dotenv
- pytest

## 4. Proje Dizini

```text
task_manager_bot/
├── bot.py
├── database.py
├── images/
│   └── .gitkeep
├── tests/
│   ├── test_add_task.py
│   ├── test_delete_task.py
│   ├── test_show_tasks.py
│   ├── test_complete_task.py
│   └── test_bot_commands.py
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── run_tests.py
```

`tasks.db` dosyası uygulama ilk kez çalıştırıldığında otomatik oluşturulur. `DATABASE_NAME` ortam değişkeni tanımlanırsa veritabanı dosya adı değiştirilebilir.

## 5. Kurulum

### 5.1. Depoyu indirme

Projeyi GitHub üzerinden klonlayın veya proje klasörünü bilgisayarınıza indirin:

```bash
git clone <GITHUB_REPOSITORY_URL>
cd task_manager_bot
```

`<GITHUB_REPOSITORY_URL>` alanını projenin GitHub depo adresiyle değiştirin.

### 5.2. Sanal ortam oluşturma

Windows:

```powershell
py -m venv .venv
.venv\Scripts\activate
```

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5.3. Bağımlılıkları yükleme

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 6. Discord Botunun Yapılandırılması

1. [Discord Developer Portal](https://discord.com/developers/applications) üzerinden bir uygulama oluşturun.
2. Uygulamanın **Bot** bölümünden bot hesabını oluşturun ve bot tokenini alın.
3. **Bot > Privileged Gateway Intents** bölümünde **Message Content Intent** seçeneğini etkinleştirin. Uygulama, `!` önekli komutları okuyabilmek için bu ayrıcalıklı intent'e ihtiyaç duyar.
4. OAuth2 URL Generator üzerinden botu sunucunuza ekleyin. En azından mesaj görüntüleme, mesaj gönderme ve dosya ekleme izinlerini verin.
5. Proje ana dizinindeki `.env.example` dosyasını `.env` adıyla kopyalayın.
6. `.env` dosyasındaki alanları kendi anahtarlarınızla doldurun:

```env
DISCORD_TOKEN=Discord_bot_tokeniniz
REVE_API_KEY=Reve_API_anahtariniz
REVE_API_URL=https://api.reve.com/v1/image/create
```

`REVE_API_URL` alanı isteğe bağlıdır; belirtilmediğinde uygulama yukarıdaki varsayılan adresi kullanır. Reve API erişiminiz veya API anahtarınız yoksa temel görev yönetimi komutlarını kullanabilirsiniz; `!celebrate` komutu görsel oluşturamaz.

**Güvenlik uyarısı:** `.env` dosyasını, Discord bot tokenini veya Reve API anahtarını GitHub'a yüklemeyin. Bu bilgiler gizli tutulmalıdır. Token yanlışlıkla paylaşıldıysa Discord Developer Portal üzerinden yenileyin.

## 7. Botu Başlatma

Sanal ortam etkin ve `.env` dosyası yapılandırılmış durumdayken proje ana dizininde aşağıdaki komutu çalıştırın:

```bash
python bot.py
```

Bot başarıyla Discord'a bağlandığında terminalde oturum açma bilgisi görüntülenir. Komutlar, botun bulunduğu ve gerekli izinlere sahip olduğu bir metin kanalında kullanılabilir.

## 8. Kullanılabilir Komutlar

| Komut | Açıklama | Örnek |
|---|---|---|
| `!add_task <description>` | Açıklaması belirtilen yeni bir görev oluşturur. | `!add_task Prepare sprint report` |
| `!show_tasks` | Kayıtlı tüm görevleri ve tamamlanma durumlarını listeler. | `!show_tasks` |
| `!complete_task <task_id>` | Belirtilen görevi tamamlandı olarak işaretler. | `!complete_task 1` |
| `!delete_task <task_id>` | Belirtilen görevi veritabanından siler. | `!delete_task 1` |
| `!celebrate <task_id>` | Tamamlanmış görev için Reve API aracılığıyla kutlama görseli oluşturur ve kanalda paylaşır. | `!celebrate 1` |

`task_id`, `!show_tasks` komutunun çıktısında görüntülenen pozitif tam sayı görev kimliğidir. `!celebrate` komutu yalnızca tamamlanmış görevler için çalışır.

## 9. Testleri Çalıştırma

Testler gerçek proje veritabanını kullanmaz. Her test, pytest tarafından sağlanan geçici dizin (`tmp_path`) içinde izole bir SQLite veritabanı oluşturur. Böylece test verileri uygulamanın gerçek görev kayıtlarını etkilemez.

Tüm testleri çalıştırmak için aşağıdaki komutlardan biri kullanılabilir:

```bash
python run_tests.py
```

veya:

```bash
python -m pytest -v
```

Testler; görev ekleme, silme, listeleme ve tamamlama işlemlerinin başarılı ve hatalı durumlarını kapsar. `test_bot_commands.py` dosyası Discord komutlarının yanıtlarını ve kutlama komutunun temel akışlarını sahte (mock) bağlam ve geçici dosyalar kullanarak sınar. Bu otomatik testler gerçek Discord sunucusuna bağlanmaz ve Reve servisinde canlı görsel üretimi gerçekleştirmez.

## 10. Hata Giderme

- **Bot komutlara yanıt vermiyor:** Developer Portal'da Message Content Intent'in etkin olduğunu ve botun sunucuya gerekli izinlerle eklendiğini kontrol edin.
- **Bot başlatılamıyor:** `.env` dosyasının proje ana dizininde bulunduğunu ve `DISCORD_TOKEN` değerinin doğru olduğunu kontrol edin.
- **`!celebrate` görsel oluşturamıyor:** `REVE_API_KEY` değerini, API erişimini ve `REVE_API_URL` ayarını kontrol edin. API kaynaklı hatalar bot tarafından kanala bildirilebilir.
- **Bağımlılık hatası alınıyor:** Sanal ortamın etkin olduğunu ve `pip install -r requirements.txt` komutunun başarıyla tamamlandığını doğrulayın.

## 11. Lisans ve Katkı

Bu depo eğitim ve yazılım geliştirme amacıyla hazırlanmıştır. Katkıda bulunmadan önce değişikliklerin test edilmesi ve gizli kimlik bilgilerinin kaynak kod deposuna eklenmemesi önerilir.
