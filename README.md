# ⚖️ SupplySync Autonomous Agent — Enterprise 3-Way Reconciliation & AP Automation

**`Python 3.12`** • **`FastAPI`** • **`LangGraph + MCP`** • **`Streamlit`** • **`Docker`** • **`Pytest Passing`**


> 🎥 **Watch the 2-Minute Product Walkthrough (Loom Demo):** [👉 Click here to watch the Loom Demo Video](https://www.loom.com/share/6ae4ab085b134269aa2ffe8b1a833b68)


**[🇬🇧 English](#-english-documentation) | [🇹🇷 Türkçe](#-türkçe-dokümantasyon)**

---

## 🇬🇧 English Documentation

### 📌 Executive Summary
**SupplySync Autonomous Agent** is a production-grade, **Multi-Tenant** enterprise platform that automates **3-Way Matching** (Purchase Order ↔ Warehouse Receipt ↔ Supplier Invoice/Waybill), detects financial and compliance anomalies, and drafts/sends bilingual (`EN`/`TR`) dispute communications using **LangGraph** and **Model Context Protocol (MCP)**.

Unlike naive prototype matchers that fail in real-world ERP environments, SupplySync was engineered from the ground up to resolve **5 critical architectural objections** and deliver **5 high-value enterprise AP automation capabilities**.

---

### 🛡️ 1. How We Solved the 5 Critical ERP & Legal Objections

| # | Real-World ERP Objection | SupplySync Architectural Solution |
| :- | :--- | :--- |
| **1** | **Partial Deliveries & Multi-Invoice Blindness** *(1-to-Many)* | Calculates cumulative warehouse receipts via `SUM(received_qty)` per PO & SKU instead of naive single-row checks—preventing false shortage alarms on split truck deliveries (`60 + 40 = 100`). |
| **2** | **Duplicate Invoices & Credit Notes** | Enforces database-level unique constraints (`uq_prevent_duplicate_line`), blocks re-submissions (`DUPLICATE_BLOCKED`), and natively supports `CREDIT_NOTE` adjustments linked via `reference_doc_number`. |
| **3** | **Unit of Measure (UOM) & Vendor SKU Mismatches** | Uses a dedicated `ProductAlias` mapping engine (`supplier_sku` → `internal_sku` with `uom_conversion_factor`) so `10 Boxes` automatically reconciles against `100 Pieces`. |
| **4** | **Non-PO Freight, Pallet & Handling Surcharges** | Separates `is_freight_line` charges and evaluates them against tenant-specific `max_freight_allowance` thresholds without rejecting valid product lines. |
| **5** | **Turkish Commercial Law: 7-Day Statutory Dispute Window** | Tracks document `issue_date` to compute remaining statutory objection days (`legal_dispute_days_left`), triggering high-priority alerts when `<= 2 days` remain. |

---

### 🚀 2. Five High-Value Enterprise Features Included

1. **⏳ Grace Period / Timing Mismatch Protection (`AWAITING_RECEIPT`):** If an invoice arrives before the truck reaches the dock, the agent holds the document for a configurable `receipt_wait_hours` (default `48h`) instead of issuing premature rejections.
2. **👻 Shadow Mode / Dry-Run (`SHADOW_APPROVED`):** Allows newly onboarded enterprises to run the agent in non-intrusive simulation mode—proving accuracy before enabling automated ERP write-backs.
3. **🔀 Dynamic Approval Chain Routing:** Automatically routes discrepancies to the exact accountable stakeholder (`WAREHOUSE_LEAD`, `BUYER`, `FINANCE_MANAGER`, or `CFO` for high-value variances).
4. **🚨 IBAN / Bank Account Change Fraud Detection (BEC Shield):** Compares incoming invoice IBANs against `VendorProfile.verified_iban`. Any mismatch immediately halts payment and escalates to the `CFO`, even if amounts match 100%.
5. **📊 Vendor Error Scorecard & Multi-Tenant SMTP Dispatch:** Tracks per-vendor variance rates and allows each tenant to configure their own corporate SMTP server from the UI to send agent-drafted dispute emails with one click.

---

### 🏗️ Tech Stack & Architecture
* **Backend & API:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic V2, PostgreSQL / SQLite
* **Autonomous Agent & AI Tooling:** LangGraph State Machine, LangChain, OpenAI (`gpt-4o-mini` with deterministic fallback), FastMCP Server (`app/mcp_server/server.py`)
* **Frontend Control Panel:** Streamlit Multi-Tenant Dashboard (`frontend/app.py`)
* **DevOps & Quality:** Docker, Docker Compose, Pytest, GitHub Actions CI

---

### ⚡ Quick Start (Local Setup)

```bash
# 1. Clone & activate virtual environment
git clone https://github.com/lutfullahsa/SupplySync-Autonomous-Agent.git
cd SupplySync-Autonomous-Agent
python -m venv .venv
.\.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run automated verification tests
pytest -v

# 4. Start FastAPI Backend (Terminal 1)
\$env:DATABASE_URL="sqlite:///./supplysync_local.db"; uvicorn app.main:app --reload

# 5. Start Streamlit Control Panel (Terminal 2)
streamlit run frontend/app.py
```
### ✨ Latest Release: Enterprise Hardening & UX Upgrades (v1.1)
* **🔒 Encrypted Tenant SMTP Credentials:** Corporate SMTP passwords are symmetrically encrypted at rest using **Fernet (`cryptography`)** before database persistence.
* **⚡ Non-Blocking Background Email Dispatch:** Dispute notifications run asynchronously via FastAPI `BackgroundTasks`, eliminating UI freezes during SMTP handshakes.
* **🚀 SQL Query & Idempotency Optimization:** Eliminated N+1 queries on audit log listings using SQL `outerjoin`, added `skip`/`limit` pagination, and enforced idempotent re-runs without duplicate open logs.
* **📊 Executive KPI Cards & One-Click Demo Seeder:** Added real-time KPI metrics (*Audited Docs, Auto-Approved, Requires Review, Flagged Financial Variance*), a pre-populated document selector dropdown, CSV audit report export, and a **1-Click Sample Scenario** generator in the sidebar.
* **🌐 100% Full-Stack Bilingual (`EN` / `TR`) Localization:** Unified centralized `i18n` translation layer across backend API exceptions, reconciliation engine findings, AI dispute drafts, and Streamlit UI components.


---
## 🇹🇷 Türkçe Dokümantasyon

### 📌 Yönetici Özeti
**SupplySync Autonomous Agent**, satın alma siparişleri (**PO**), depo mal kabul irsaliyeleri (**Warehouse Receipt**) ve tedarikçi faturaları (**Supplier Invoice**) arasındaki **3-Way Mutabakat** sürecini otonom hale getiren, çok kiracılı (**Multi-Tenant**) kurumsal bir finans ve tedarik zinciri denetim platformudur.

Piyasadaki basit prototiplerin aksine; gerçek hayat ERP operasyonlarında karşılaşılan **5 kritik veritabanı/mevzuat itirazını** ve kurumsal şirketlerin talep ettiği **5 yüksek değerli otomasyon senaryosunu** eksiksiz olarak çözer.

---

### 🛡️ 1. Çözülen 5 Kritik Veritabanı ve Mevzuat İtirazı

| # | Gerçek Hayat İtirazı | SupplySync Mimari Çözümü |
| :- | :--- | :--- |
| **1** | **Parçalı Teslimat & Çoklu Fatura Körlüğü** | Tekil satır yerine `SUM(received_qty)` ile kümülatif depo teslimat toplamını hesaplar; parçalı sevkiyatlarda (`60 + 40 = 100`) yanlış eksik mal alarmı üretmez. |
| **2** | **Mükerrer Fatura & İade/Fiyat Farkı Faturaları** | `uq_prevent_duplicate_line` veritabanı kısıtı ile mükerrer kayıtları engeller (`DUPLICATE_BLOCKED`) ve `CREDIT_NOTE` / `reference_doc_number` yapısıyla iade faturalarını yönetir. |
| **3** | **Birim (UOM) ve Tedarikçi SKU Uyuşmazlığı** | `ProductAlias` eşleştirme tablosu (`supplier_sku` → `internal_sku` ve `uom_conversion_factor`) sayesinde tedarikçinin `10 Koli` kestiği faturayı `100 Adet` siparişle hatasız eşleştirir. |
| **4** | **Fatura Üstü Ek Masraflar (Navlun, Palet, Sigorta)** | `is_freight_line` satırlarını ürün kalemlerinden ayırır ve firmanın belirlediği `max_freight_allowance` limitine göre otonom değerlendirir. |
| **5** | **Türkiye Mevzuatı: 7 Günlük Yasal İtiraz Süresi** | Fatura düzenlenme tarihinden (`issue_date`) itibaren kalan yasal itiraz süresini (`legal_dispute_days_left`) takip eder; son 2 güne girildiğinde kritik uyarı üretir. |

---

### 🚀 2. Eklenen 5 Yüksek Değerli Kurumsal Özellik

1. **⏳ Zaman Uyumsuzluğu Koruması (`AWAITING_RECEIPT`):** Fatura kamyon depoya varmadan önce kesildiyse belgeyi hemen reddetmez; tanımlanan bekleme süresi (`receipt_wait_hours`, varsayılan 48 saat) boyunca mal kabul beklemeye alır.
2. **👻 Gölge Modu / Simülasyon (`SHADOW_APPROVED`):** Yeni katılan kurumsal firmaların ERP verilerine müdahale etmeden sistemin karar doğruluğunu test etmesini sağlar.
3. **🔀 Dinamik Onay Zinciri Yönlendirmesi:** Uyuşmazlık türüne ve tutarına göre kaydı doğrudan ilgili yetkiliye (`WAREHOUSE_LEAD`, `BUYER`, `FINANCE_MANAGER` veya yüksek tutarlarda `CFO`) yönlendirir.
4. **🚨 IBAN / Banka Hesabı Değişikliği Dolandırıcılık Kalkanı:** Faturadaki IBAN ile kayıtlı `VendorProfile.verified_iban` uyuşmazsa, tutar birebir doğru olsa dahi ödemeyi durdurup doğrudan `CFO` onayına düşürür.
5. **📊 Tedarikçi Hata Karnesi & Firma Bazlı SMTP Gönderimi:** Tedarikçilerin hata oranlarını raporlar ve her firmanın kendi kurumsal SMTP ayarını arayüzden tanımlayarak tek tıkla itiraz e-postası göndermesini sağlar.

---

### 🔌 MCP (Model Context Protocol) & API Yetenekleri
* **REST API & Swagger UI:** `http://localhost:8000/docs`
* **Streamlit Karar Paneli:** `http://localhost:8501`
* **MCP AI Araçları (`app/mcp_server/server.py`):** Claude Desktop veya Cursor gibi AI asistanlarının doğrudan mutabakat sorgulaması (`check_reconciliation_status`), fatura işlemesi (`ingest_invoice_via_ai`) ve onay/red kararı vermesi (`decide_discrepancy_via_ai`) için hazır MCP sunucusu içerir.
### ✨ Son Güncelleme: Kurumsal Güvenlik & Kullanıcı Deneyimi İyileştirmeleri (v1.1)
* **🔒 Şifreli Firma SMTP Kimlik Bilgileri:** Müşterilerin kurumsal SMTP uygulama şifreleri veritabanına yazılmadan önce **Fernet (`cryptography`)** algoritmasıyla simetrik olarak şifrelenir.
* **⚡ Arka Plan Asenkron E-posta Gönderimi:** İtiraz bildirimleri FastAPI `BackgroundTasks` üzerinde arka planda işlenerek gönderim sırasında arayüzün donması engellenir.
* **🚀 SQL Sorgu & Tekrar Çalıştırma Optimizasyonu:** Denetim kayıtları listelemesinde N+1 sorgu problemi SQL `outerjoin` ile giderildi, `skip`/`limit` sayfalama eklendi ve aynı belgeye tekrar mutabakat çalıştırıldığında mükerrer açık log oluşması engellendi.
* **📊 Yönetici KPI Kartları & Tek Tıkla Demo Veri Üretici:** Panelin en üstüne 4 canlı KPI kartı (*Denetlenen Belge, Otonom Onaylanan, İnceleme Bekleyen, Engellenen Kayıp*), kayıtlı fatura açılır listesi, CSV rapor indirme ve sol menüye **🎲 Örnek Senaryo Yükle** butonu eklendi.
* **🌐 Uçtan Uca %100 Çift Dilli (`TR` / `EN`) Mimari:** Backend API hata mesajları, mutabakat motoru bulguları, AI ajan e-posta taslakları ve Streamlit arayüz bileşenleri merkezi `i18n` katmanıyla tam uyumlu hale getirildi.
