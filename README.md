# healthchecker-ai

[English](#english) · [Türkçe](#türkçe)

AI-powered Linux assessment report generator using **Semantic Kernel** and a
**local LLM** (LM Studio). It collects system data from a Linux host — locally or
over SSH — and produces a professional **Markdown** report.

![healthchecker-ai in action](ss.png)

---

## English

### What it does

`healthchecker-ai` runs a fixed set of **read-only** commands against a Linux
target, collects the output across many categories (system, security,
certificates, network, and more), and then uses a **local LLM** to turn that raw
data into a structured, professional assessment report.

- **Target:** the local machine or a remote server over **SSH**.
- **Local & private:** the model runs on your own machine via LM Studio — no data
  ever leaves your network.
- **Deterministic collection + AI analysis:** data gathering is a fixed, tested
  command set; the LLM is used **only** for analysis and report writing. The model
  never runs commands on your system. This makes reports reproducible and safe.
- **Every category is analyzed:** the LLM must comment on every collected
  category — even healthy ones get an explicit `Info` note, so nothing is skipped.
- **Output:** an English Markdown report by default, an optional translated copy
  (e.g. Turkish) with `--translate`, and an optional machine-readable JSON export
  with `--json`. The raw command output is included as an appendix.

### Architecture

```
collectors                  analysis (Semantic Kernel + LLM)        reporting
  ┌───────────────┐            ┌──────────────────┐            ┌─────────────┐
  │ LocalExecutor │            │  LM Studio        │            │  Markdown   │
  │ SSHExecutor   │ ─ data ──▶ │  (OpenAI-compat.) │ ─ analysis▶│  report(.md)│
  └───────────────┘            └──────────────────┘            └─────────────┘
```

Layers:

- `executors/` — `LocalExecutor` (subprocess) and `SSHExecutor` (paramiko).
- `collectors/` — category-based collectors (system, resources, storage, network,
  users, services, packages, security, logs, time sync, containers, hardware,
  certificates). Registered via `@register`.
- `kernel/` — Semantic Kernel + the LM Studio service, plus LLM analysis/translation.
- `report/` — formats data for the LLM, assembles Markdown, and exports JSON.
- `engine.py` — `collect -> analyze -> report` orchestration.
- `cli.py` — `typer`-based command line.

### Collectors

| Name | What it checks |
| :--- | :--- |
| `system` | OS, kernel, uptime, virtualization, reboots |
| `cpu_memory` | CPU, memory, swap, load, top processes |
| `storage` | Filesystems, inodes, block devices, RAID/LVM |
| `network` | Interfaces, routes, listening ports, DNS |
| `users` | Logins, privileged accounts, password policy |
| `services` | Running/failed units, cron, timers |
| `packages` | Package manager, pending updates, reboot-required |
| `security` | Firewall, SSH config, SELinux/AppArmor, sysctl, SUID |
| `logs` | Journal errors, dmesg, OOM events, failed logins |
| `time_sync` | timedatectl, chrony, ntpd, timesyncd |
| `containers` | Docker / Podman containers and images |
| `hardware` | dmidecode, sensors, lspci, disk SMART health |
| `certificates` | TLS certs: self-signed & expiry, files + local ports |

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

> Note: the `semantic-kernel` dependency is pinned to the `1.22.x` line. Newer
> releases (1.23+) pull heavy core dependencies such as `aiortc`/`av` for realtime
> audio/video, which this text-only tool does not need.

### Configuration

All settings live in `config/config.yaml` (the active, highest-priority source
after CLI flags):

```bash
cp config/config.example.yaml config/config.yaml
```

```yaml
llm:
  base_url: "http://192.168.1.47:1234/v1"
  api_key: "lm-studio"
  model_id: "qwen/qwen3-coder-next"
  temperature: 0.2
  max_tokens: 8192
  request_timeout: 900

output_dir: "./reports"
collectors: []        # empty = all collectors
translate_to: []      # e.g. ["tr"] to always also produce Turkish

targets:
  local:
    mode: local
  web01:
    mode: ssh
    host: 10.0.0.10
    username: root
    key_filename: ~/.ssh/id_ed25519
    sudo: true
    known_hosts_policy: reject
```

Configuration precedence (low → high): code defaults → environment variables
(`HC_` prefix) → `config/config.yaml` → CLI flags.

### Usage

```bash
healthcheck collectors                 # list registered collectors
healthcheck targets                    # list configured targets
healthcheck check-llm                  # test the LLM connection

healthcheck run --target local                     # assess the local machine
healthcheck run --target local --translate tr      # English + Turkish report
healthcheck run --target local --json              # also write a JSON export
healthcheck run --target web01                     # assess a remote SSH server
healthcheck run -t local --only security,certificates --no-raw
healthcheck run -t local --no-llm                  # collect only, no LLM
```

Reports are written to `./reports/` as `assessment_<target>_<timestamp>.md`.
Translations go next to them as `…<lang>.md`, and JSON as `….json`.

> Some checks (passwordless accounts, failed logins, SUID scan, dmidecode, etc.)
> require root/sudo. On SSH targets, set `sudo: true`. Without privileges the
> report marks those items as "data unavailable".

### Adding a new collector

Create a module under `src/healthcheck/collectors/`, define a `Collector`
subclass decorated with `@register`, and import it in `collectors/__init__.py`.
It is automatically included in the flow.

### Notes

- Data collection is read-only; it never modifies the system.
- Always cross-check the LLM output against the raw-data appendix.

---

## Türkçe

### Ne yapar?

`healthchecker-ai`, bir Linux hedefine karşı sabit ve **yalnızca okuma yapan** bir
komut seti çalıştırır, çıktıları birçok kategoride (sistem, güvenlik, sertifikalar,
ağ ve daha fazlası) toplar ve ardından bu ham veriyi **yerel bir LLM** kullanarak
yapılandırılmış, profesyonel bir değerlendirme raporuna dönüştürür.

- **Hedef:** yerel makine ya da **SSH** ile uzak bir sunucu.
- **Yerel & gizli:** model LM Studio üzerinden kendi makinenizde çalışır — hiçbir
  veri ağınızdan dışarı çıkmaz.
- **Deterministik toplama + yapay zekâ analizi:** veri toplama sabit ve test edilmiş
  bir komut setidir; LLM **yalnızca** analiz ve rapor yazımı için kullanılır. Model
  sisteminizde komut çalıştırmaz. Bu, raporları tekrar üretilebilir ve güvenli kılar.
- **Her kategori yorumlanır:** LLM, toplanan her kategoriyi yorumlamak zorundadır —
  sağlıklı olanlar bile açık bir `Info` notu alır, böylece hiçbir alan atlanmaz.
- **Çıktı:** varsayılan İngilizce Markdown rapor, `--translate` ile isteğe bağlı
  çevrilmiş kopya (örn. Türkçe) ve `--json` ile isteğe bağlı makine-okur JSON. Ham
  komut çıktıları ek bölüm olarak eklenir.

### Mimari

```
toplama (collectors)        analiz (Semantic Kernel + LLM)      raporlama
  ┌───────────────┐            ┌──────────────────┐            ┌─────────────┐
  │ LocalExecutor │            │  LM Studio        │            │  Markdown   │
  │ SSHExecutor   │ ─ veri ──▶ │  (OpenAI uyumlu)  │ ─ analiz ▶ │  rapor (.md)│
  └───────────────┘            └──────────────────┘            └─────────────┘
```

Katmanlar:

- `executors/` — `LocalExecutor` (subprocess) ve `SSHExecutor` (paramiko).
- `collectors/` — kategori bazlı veri toplayıcılar (sistem, kaynak, depolama, ağ,
  kullanıcılar, servisler, paketler, güvenlik, loglar, zaman senkronu, konteynerler,
  donanım, sertifikalar). `@register` ile kaydedilir.
- `kernel/` — Semantic Kernel + LM Studio servisi ve LLM analiz/çeviri mantığı.
- `report/` — veriyi LLM için biçimlendirir, Markdown'ı birleştirir ve JSON üretir.
- `engine.py` — `topla -> analiz et -> raporla` orkestrasyonu.
- `cli.py` — `typer` tabanlı komut satırı.

### Collector'lar

| Ad | Ne kontrol eder |
| :--- | :--- |
| `system` | İşletim sistemi, kernel, uptime, sanallaştırma, yeniden başlatmalar |
| `cpu_memory` | CPU, bellek, swap, yük, en çok kaynak tüketen süreçler |
| `storage` | Dosya sistemleri, inode, blok aygıtları, RAID/LVM |
| `network` | Arayüzler, rotalar, dinlenen portlar, DNS |
| `users` | Girişler, ayrıcalıklı hesaplar, parola politikası |
| `services` | Çalışan/hatalı birimler, cron, timer'lar |
| `packages` | Paket yöneticisi, bekleyen güncellemeler, reboot gerekli mi |
| `security` | Güvenlik duvarı, SSH yapılandırması, SELinux/AppArmor, sysctl, SUID |
| `logs` | Journal hataları, dmesg, OOM olayları, başarısız girişler |
| `time_sync` | timedatectl, chrony, ntpd, timesyncd |
| `containers` | Docker / Podman konteynerleri ve imajları |
| `hardware` | dmidecode, sensörler, lspci, disk SMART sağlığı |
| `certificates` | TLS sertifikaları: self-signed & süre dolumu, dosyalar + yerel portlar |

### Kurulum

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

> Not: `semantic-kernel` bağımlılığı `1.22.x` çizgisine sabitlenmiştir. Daha yeni
> sürümler (1.23+) gerçek-zamanlı ses/görüntü için `aiortc`/`av` gibi ağır çekirdek
> bağımlılıklar getirir; bu metin tabanlı araç bunlara ihtiyaç duymaz.

### Yapılandırma

Tüm ayarlar `config/config.yaml` içinde tutulur (CLI bayraklarından sonra en yüksek
öncelikli, aktif kaynak):

```bash
cp config/config.example.yaml config/config.yaml
```

```yaml
llm:
  base_url: "http://192.168.1.47:1234/v1"
  api_key: "lm-studio"
  model_id: "qwen/qwen3-coder-next"
  temperature: 0.2
  max_tokens: 8192
  request_timeout: 900

output_dir: "./reports"
collectors: []        # boş = tüm collector'lar
translate_to: []      # örn. ["tr"] her zaman Türkçe de üretir

targets:
  local:
    mode: local
  web01:
    mode: ssh
    host: 10.0.0.10
    username: root
    key_filename: ~/.ssh/id_ed25519
    sudo: true
    known_hosts_policy: reject
```

Yapılandırma önceliği (düşük → yüksek): kod varsayılanları → ortam değişkenleri
(`HC_` öneki) → `config/config.yaml` → CLI bayrakları.

### Kullanım

```bash
healthcheck collectors                 # kayıtlı collector'ları listele
healthcheck targets                    # tanımlı hedefleri listele
healthcheck check-llm                  # LLM bağlantısını test et

healthcheck run --target local                     # yerel makineyi değerlendir
healthcheck run --target local --translate tr      # İngilizce + Türkçe rapor
healthcheck run --target local --json              # JSON dışa aktarımı da yaz
healthcheck run --target web01                     # SSH ile uzak sunucu
healthcheck run -t local --only security,certificates --no-raw
healthcheck run -t local --no-llm                  # yalnızca topla, LLM yok
```

Raporlar `./reports/` altına `assessment_<hedef>_<zaman>.md` olarak yazılır.
Çeviriler yanına `…<dil>.md`, JSON ise `….json` olarak yazılır.

> Bazı denetimler (parolasız hesaplar, başarısız girişler, SUID taraması, dmidecode
> vb.) root/sudo gerektirir. SSH hedeflerinde `sudo: true` ayarlayın. Yetki yoksa
> rapor bu öğeleri "data unavailable" olarak işaretler.

### Yeni collector ekleme

`src/healthcheck/collectors/` altında bir modül oluşturup `@register` ile bir
`Collector` alt sınıfı tanımlayın ve `collectors/__init__.py` içine import edin.
Otomatik olarak akışa dahil olur.

### Notlar

- Veri toplama yalnızca okuma amaçlıdır; sistemde asla değişiklik yapmaz.
- LLM çıktısını her zaman ham veri ekiyle karşılaştırarak doğrulayın.
