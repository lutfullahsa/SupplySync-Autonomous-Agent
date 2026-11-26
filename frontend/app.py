import os
import requests
import pandas as pd
import streamlit as st
from datetime import datetime, timezone

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")

st.set_page_config(
    page_title="SupplySync Autonomous Agent",
    page_icon="⚖️",
    layout="wide"
)

if "api_key" not in st.session_state:
    st.session_state["api_key"] = ""

with st.sidebar:
    ui_lang = st.radio("🌐 Language / Dil", ["TR", "EN"], horizontal=True)

TXT = {
    "TR": {
        "title": "⚖️ SupplySync Autonomous Agent — 3-Way Mutabakat & Karar Paneli",
        "caption": "Multi-Tenant ERP, Depo ve Tedarikçi Fatura Denetim Merkezi (TR / EN)",
        "login_hdr": "🔐 Firma Girişi (Tenant)",
        "api_lbl": "Tenant API Anahtarı (X-API-Key)",
        "logout_btn": "🚪 Çıkış Yap",
        "demo_hdr": "⚡ Hızlı Deneyim (Tek Tıkla Test)",
        "demo_btn": "🎲 Örnek Senaryo Yükle (Demo Data)",
        "reg_hdr": "🏢 Yeni Firma Kaydı Oluştur",
        "comp_lbl": "Şirket Ünvanı",
        "tax_lbl": "Vergi Numarası",
        "agent_lang": "Ajan Bildirim / Taslak Dili",
        "reg_btn": "Firma Kaydı Aç & Anahtar Üret",
        "reg_ok": "Firma oluşturuldu! API Anahtarınız:",
        "need_key": "👈 Başlamak için sol menüden mevcut **Tenant API Anahtarınızı** girin veya yeni bir test firması oluşturun.",
        "kpi_docs": "Denetlenen Belge",
        "kpi_auto": "Otonom Onaylanan",
        "kpi_rev": "İnceleme Bekleyen",
        "kpi_save": "Engellenen Kayıp / Sapma",
        "tabs": [
            "1️⃣ Mutabakat & Ajan Kararları",
            "2️⃣ Manuel Veri Girişi (PO / Depo / Fatura)",
            "3️⃣ Toplu CSV Yükleme",
            "4️⃣ Tolerans Kuralları, Tedarikçi & Karne"
        ],
        "guide_title": "🧭 İlk Kez Kullanıyorsanız: 4 Adımda Hızlı Başlangıç Rehberi",
        "guide_md": """
        1. **Hızlı Test:** Sol menüdeki **🎲 Örnek Senaryo Yükle** butonuna basarak tek tıkla hazır PO, Hasarlı Depo Fişi ve Hatalı Fatura oluşturabilirsiniz.
        2. **Tedarikçi Profili (4. Sekme):** Otomatik itiraz e-postası ve IBAN güvenlik kontrolü için tedarikçi **VKN, E-posta ve Onaylı IBAN** bilgisini tanımlayın.
        3. **Mutabakatı Tetikle (Bu Sekme):** Aşağıdaki listeden fatura numarasını seçip **Mutabakatı Çalıştır** butonuna basın.
        4. **Karar & İletişim:** Ajan analizini inceleyin, tek tıkla **İtiraz Maili Gönderin** ve onay/red kararınızı verin.
        """,
        "trig_hdr": "🔍 Belge Bazlı 3-Way Mutabakat Tetikle",
        "doc_sel": "Kayıtlı Fatura / İrsaliye Seçin",
        "doc_in": "Veya Belge Numarasını Manuel Yazın",
        "run_btn": "🚀 Mutabakatı Çalıştır",
        "logs_hdr": "📋 Mutabakat Kayıtları ve Ajan Çözüm Taslakları",
        "flt_lbl": "Duruma Göre Filtrele",
        "csv_dl": "📥 Denetim Raporunu İndir (CSV)",
        "no_logs": "Henüz mutabakat kaydı bulunmuyor.",
        "lbl_doc": "Belge",
        "lbl_role": "Sorumlu",
        "lbl_analysis": "Ajan Analizi",
        "lbl_diff": "Net Tutar Farkı",
        "lbl_days": "Yasal İtiraz Süresi",
        "lbl_days_unit": "gün",
        "draft_lbl": "✉️ Hazırlanan İtiraz / Revize E-posta Taslağı",
        "mail_in": "Alıcı E-posta (Tedarikçi / İlgili Birim)",
        "send_btn": "📧 İtiraz Maili Gönder",
        "note_in": "Yönetici Karar Notu",
        "app_btn": "✅ Onayla (Ödemeye Al)",
        "rej_btn": "❌ Reddet / İtiraz Et",
        "tab2_info": "📌 **Önemli Not:** İtiraz e-postalarının otomatik tedarikçi adresine gitmesi ve IBAN güvenlik kontrolü için önce **4. Sekmeden** tedarikçi **VKN, E-posta ve Onaylı IBAN** bilgilerini kaydedin."
    },
    "EN": {
        "title": "⚖️ SupplySync Autonomous Agent — 3-Way Reconciliation & Decision Hub",
        "caption": "Multi-Tenant ERP, Warehouse & Supplier Invoice Audit Center (EN / TR)",
        "login_hdr": "🔐 Tenant Login",
        "api_lbl": "Tenant API Key (X-API-Key)",
        "logout_btn": "🚪 Sign Out",
        "demo_hdr": "⚡ Quick Try (One-Click Demo)",
        "demo_btn": "🎲 Load Sample Scenario (Demo Data)",
        "reg_hdr": "🏢 Register New Company (Tenant)",
        "comp_lbl": "Company Name",
        "tax_lbl": "Tax ID",
        "agent_lang": "Agent Draft Language",
        "reg_btn": "Create Tenant & Generate Key",
        "reg_ok": "Tenant created! Your API Key:",
        "need_key": "👈 Enter your **Tenant API Key** in the left sidebar or register a new test company to begin.",
        "kpi_docs": "Audited Documents",
        "kpi_auto": "Auto / Shadow Approved",
        "kpi_rev": "Requires Review",
        "kpi_save": "Flagged Financial Variance",
        "tabs": [
            "1️⃣ Reconciliation & Agent Decisions",
            "2️⃣ Manual Data Entry (PO / Receipt / Invoice)",
            "3️⃣ Bulk CSV Upload",
            "4️⃣ Tolerance Rules, Vendor & Scorecard"
        ],
        "guide_title": "🧭 First Time Here? 4-Step Quick Start Guide",
        "guide_md": """
        1. **Instant Test:** Click **🎲 Load Sample Scenario** in the left sidebar to auto-generate a PO, Damaged Receipt, and Discrepant Invoice.
        2. **Vendor Profile (Tab 4):** Register the vendor's **Tax ID, Contact Email & Verified IBAN** for automated dispute emails and BEC fraud checks.
        3. **Run Reconciliation (This Tab):** Select an invoice from the dropdown below and click **Run Reconciliation**.
        4. **Review & Dispatch:** Inspect the AI agent's findings, send the **Dispute Email** in one click, and approve or reject the line.
        """,
        "trig_hdr": "🔍 Trigger Document 3-Way Reconciliation",
        "doc_sel": "Select Ingested Invoice / Waybill",
        "doc_in": "Or Type Document Number Manually",
        "run_btn": "🚀 Run Reconciliation",
        "logs_hdr": "📋 Reconciliation Logs & Agent Action Drafts",
        "flt_lbl": "Filter by Status",
        "csv_dl": "📥 Download Audit Report (CSV)",
        "no_logs": "No reconciliation logs yet.",
        "lbl_doc": "Doc",
        "lbl_role": "Owner",
        "lbl_analysis": "Agent Analysis",
        "lbl_diff": "Net Variance",
        "lbl_days": "Legal Dispute Window",
        "lbl_days_unit": "days left",
        "draft_lbl": "✉️ AI-Drafted Dispute / Credit Note Email",
        "mail_in": "Recipient Email (Vendor / Stakeholder)",
        "send_btn": "📧 Send Dispute Email",
        "note_in": "Reviewer Decision Note",
        "app_btn": "✅ Approve for Payment",
        "rej_btn": "❌ Reject / Dispute",
        "tab2_info": "📌 **Important:** Please register the vendor's **Tax ID, Email, and Verified IBAN** in **Tab 4** first to enable automatic email routing and IBAN fraud protection."
    }
}[ui_lang]

st.title(TXT["title"])
st.caption(TXT["caption"])

with st.sidebar:
    st.header(TXT["login_hdr"])
    key_input = st.text_input(TXT["api_lbl"], value=st.session_state["api_key"], type="password", placeholder="ss_live_...")
    if key_input != st.session_state["api_key"]:
        st.session_state["api_key"] = key_input

    if st.session_state["api_key"]:
        if st.button(TXT["logout_btn"], use_container_width=True):
            st.session_state["api_key"] = ""
            st.rerun()

        st.divider()
        st.subheader(TXT["demo_hdr"])
        if st.button(TXT["demo_btn"], use_container_width=True):
            d_res = requests.post(f"{API_BASE_URL}/ingest/demo-seed", headers={"X-API-Key": st.session_state["api_key"]})
            if d_res.status_code == 200:
                st.success(d_res.json().get("message", "OK"))
            else:
                st.error(d_res.text)

    st.divider()
    st.subheader(TXT["reg_hdr"])
    with st.form("register_tenant_form"):
        comp_name = st.text_input(TXT["comp_lbl"], placeholder="Acme Logistics Inc.")
        tax_id = st.text_input(TXT["tax_lbl"], placeholder="1234567890")
        pref_lang = st.selectbox(TXT["agent_lang"], ["TR", "EN"], index=0 if ui_lang == "TR" else 1)
        submitted_reg = st.form_submit_button(TXT["reg_btn"])
        
        if submitted_reg and comp_name and tax_id:
            try:
                res = requests.post(
                    f"{API_BASE_URL}/ingest/tenants/register",
                    json={"company_name": comp_name, "tax_id": tax_id, "preferred_lang": pref_lang},
                    timeout=5
                )
                if res.status_code == 200:
                    new_key = res.json()["api_key"]
                    st.session_state["api_key"] = new_key
                    st.success(TXT["reg_ok"])
                    st.code(new_key)
                else:
                    st.error(res.text)
            except Exception as e:
                st.error(f"API Connection Error: {e}")

api_key = st.session_state["api_key"]
if not api_key:
    st.info(TXT["need_key"])
    st.stop()

headers = {"X-API-Key": api_key}

kpi_res = requests.get(f"{API_BASE_URL}/reconcile/kpis", headers=headers)
if kpi_res.status_code == 200:
    kpis = kpi_res.json()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(TXT["kpi_docs"], kpis["total_documents"])
    k2.metric(TXT["kpi_auto"], kpis["auto_approved"])
    k3.metric(TXT["kpi_rev"], kpis["requires_review"])
    k4.metric(TXT["kpi_save"], f"{kpis['prevented_leakage']:,.2f}")

tab1, tab2, tab3, tab4 = st.tabs(TXT["tabs"])
with tab1:
    with st.expander(TXT["guide_title"], expanded=False):
        st.markdown(TXT["guide_md"])

    st.subheader(TXT["trig_hdr"])
    docs_res = requests.get(f"{API_BASE_URL}/reconcile/documents", headers=headers)
    doc_options = docs_res.json() if docs_res.status_code == 200 else []

    col_sel, col_man, col_btn = st.columns([2, 2, 1])
    with col_sel:
        selected_doc = st.selectbox(TXT["doc_sel"], [""] + doc_options)
    with col_man:
        manual_doc = st.text_input(TXT["doc_in"], placeholder="FTR-2026-001")
    with col_btn:
        st.write("")
        st.write("")
        run_btn = st.button(TXT["run_btn"], use_container_width=True)

    target_doc_no = manual_doc.strip() or selected_doc
    if run_btn and target_doc_no:
        resp = requests.post(f"{API_BASE_URL}/reconcile/run/{target_doc_no}", headers=headers)
        if resp.status_code == 200:
            st.success(f"{target_doc_no} OK!")
            st.rerun()
        else:
            try:
                st.error(resp.json().get("detail", resp.text))
            except Exception:
                st.error(resp.text)

    st.divider()
    st.subheader(TXT["logs_hdr"])
    status_filter = st.selectbox(
        TXT["flt_lbl"],
        ["ALL", "REQUIRES_REVIEW", "AUTO_APPROVED", "SHADOW_APPROVED", "AWAITING_RECEIPT", "REJECTED"]
    )
    params = {} if status_filter == "ALL" else {"status": status_filter}
    logs_resp = requests.get(f"{API_BASE_URL}/reconcile/logs", headers=headers, params=params)

    if logs_resp.status_code == 200:
        logs = logs_resp.json()
        if logs:
            csv_bytes = pd.DataFrame(logs).drop(columns=["draft_action_message"], errors="ignore").to_csv(index=False).encode("utf-8-sig")
            st.download_button(TXT["csv_dl"], data=csv_bytes, file_name="supplysync_audit_report.csv", mime="text/csv")
        else:
            st.warning(TXT["no_logs"])

        for item in logs:
            badge = "🔴" if item["status"] == "REQUIRES_REVIEW" else ("🟡" if item["status"] == "AWAITING_RECEIPT" else "🟢")
            exp_title = f"{badge} {TXT['lbl_doc']}: {item['document_number']} | PO: {item['po_number']} | SKU: {item['sku']} -> {item['status']} ({TXT['lbl_role']}: {item['assigned_role']})"
            with st.expander(exp_title):
                st.write(f"**{TXT['lbl_analysis']}:** {item['reasoning']}")
                st.write(f"**{TXT['lbl_diff']}:** {item['net_amount_diff']} | **{TXT['lbl_days']}:** {item['legal_dispute_days_left']} {TXT['lbl_days_unit']}")
                
                if item.get("draft_action_message"):
                    st.text_area(TXT["draft_lbl"], item["draft_action_message"], height=180, key=f"draft_{item['log_id']}")
                    em_col1, em_col2 = st.columns([3, 1])
                    with em_col1:
                        target_mail = st.text_input(TXT["mail_in"], value=item.get("vendor_email") or "", placeholder="billing@vendor.com", key=f"mail_{item['log_id']}")
                    with em_col2:
                        st.write("")
                        st.write("")
                        if st.button(TXT["send_btn"], key=f"send_{item['log_id']}", use_container_width=True):
                            em_res = requests.post(f"{API_BASE_URL}/reconcile/logs/{item['log_id']}/send-email", headers=headers, json={"recipient_email": target_mail})
                            if em_res.status_code == 200:
                                st.success(em_res.json().get("message", "Sent!"))
                            else:
                                try:
                                    st.error(em_res.json().get("detail", em_res.text))
                                except Exception:
                                    st.error(em_res.text)
                
                if item["status"] == "REQUIRES_REVIEW":
                    c1, c2, c3 = st.columns([2, 1, 1])
                    with c1:
                        rev_note = st.text_input(TXT["note_in"], key=f"note_{item['log_id']}")
                    with c2:
                        if st.button(TXT["app_btn"], key=f"app_{item['log_id']}"):
                            requests.post(f"{API_BASE_URL}/reconcile/logs/{item['log_id']}/decide", headers=headers, json={"action": "APPROVE", "reviewer_note": rev_note})
                            st.rerun()
                    with c3:
                        if st.button(TXT["rej_btn"], key=f"rej_{item['log_id']}"):
                            requests.post(f"{API_BASE_URL}/reconcile/logs/{item['log_id']}/decide", headers=headers, json={"action": "REJECT", "reviewer_note": rev_note})
                            st.rerun()
with tab2:
    st.info(TXT["tab2_info"])
    c_po, c_wh, c_inv = st.columns(3)
    with c_po:
        st.markdown("#### 📦 1. Purchase Order (PO)" if ui_lang == "EN" else "#### 📦 1. Satın Alma Siparişi (PO)")
        with st.form("po_form"):
            po_no = st.text_input("PO Number" if ui_lang == "EN" else "PO Numarası", "PO-1001")
            sup_name = st.text_input("Supplier Name" if ui_lang == "EN" else "Tedarikçi Adı", "ABC Supply Ltd.")
            sup_tax = st.text_input("Supplier Tax ID" if ui_lang == "EN" else "Tedarikçi VKN", "9876543210")
            sku = st.text_input("SKU", "SKU-500")
            prod_name = st.text_input("Product Name" if ui_lang == "EN" else "Ürün Adı", "Industrial Sensor")
            qty = st.number_input("Ordered Qty" if ui_lang == "EN" else "Sipariş Adedi", min_value=1.0, value=100.0)
            price = st.number_input("Unit Price" if ui_lang == "EN" else "Birim Fiyat", min_value=0.1, value=50.0)
            if st.form_submit_button("Save PO" if ui_lang == "EN" else "Siparişi Kaydet"):
                r = requests.post(f"{API_BASE_URL}/ingest/purchase-orders", headers=headers, json={
                    "po_number": po_no, "supplier_name": sup_name, "supplier_tax_id": sup_tax,
                    "items": [{"sku": sku, "product_name": prod_name, "ordered_qty": qty, "unit_price": price}]
                })
                if r.status_code == 200:
                    st.success("Saved!")
                else:
                    try:
                        st.error(r.json().get("detail", r.text))
                    except Exception:
                        st.error(r.text)

    with c_wh:
        st.markdown("#### 🏭 2. Warehouse Receipt" if ui_lang == "EN" else "#### 🏭 2. Depo Mal Kabul")
        with st.form("wh_form"):
            rec_no = st.text_input("Receipt No" if ui_lang == "EN" else "İrsaliye / Fiş No", "DEP-01")
            wh_po = st.text_input("Related PO No" if ui_lang == "EN" else "İlgili PO No", "PO-1001")
            wh_sku = st.text_input("SKU", "SKU-500")
            rec_qty = st.number_input("Received Qty" if ui_lang == "EN" else "Sağlam Gelen Adet", min_value=0.0, value=100.0)
            dmg_qty = st.number_input("Damaged Qty" if ui_lang == "EN" else "Hasarlı Adet", min_value=0.0, value=0.0)
            wh_note = st.text_input("Warehouse Note" if ui_lang == "EN" else "Depo Notu", "")
            if st.form_submit_button("Save Receipt" if ui_lang == "EN" else "Mal Kabul Kaydet"):
                r = requests.post(f"{API_BASE_URL}/ingest/warehouse-receipts", headers=headers, json={
                    "receipt_number": rec_no, "po_number": wh_po, "sku": wh_sku,
                    "received_qty": rec_qty, "damaged_qty": dmg_qty, "warehouse_note": wh_note
                })
                if r.status_code == 200:
                    st.success("Saved!")
                else:
                    try:
                        st.error(r.json().get("detail", r.text))
                    except Exception:
                        st.error(r.text)

    with c_inv:
        st.markdown("#### 🧾 3. Supplier Invoice" if ui_lang == "EN" else "#### 🧾 3. Tedarikçi Faturası")
        with st.form("inv_form"):
            inv_tax = st.text_input("Supplier Tax ID" if ui_lang == "EN" else "Tedarikçi VKN", "9876543210")
            inv_no = st.text_input("Invoice No" if ui_lang == "EN" else "Fatura No", "FTR-2026-001")
            inv_po = st.text_input("Related PO No" if ui_lang == "EN" else "İlgili PO No", "PO-1001")
            inv_sku = st.text_input("SKU", "SKU-500")
            b_qty = st.number_input("Billed Qty" if ui_lang == "EN" else "Faturalanan Adet", min_value=1.0, value=100.0)
            b_price = st.number_input("Billed Unit Price" if ui_lang == "EN" else "Fatura Birim Fiyat", min_value=0.1, value=50.0)
            b_vat = st.number_input("VAT (%)" if ui_lang == "EN" else "KDV (%)", value=20.0)
            decl_tot = st.number_input("Declared Gross Total" if ui_lang == "EN" else "Beyan Edilen KDV Dahil Toplam", value=6000.0)
            if st.form_submit_button("Save Invoice" if ui_lang == "EN" else "Faturayı Kaydet"):
                r = requests.post(f"{API_BASE_URL}/ingest/supplier-documents", headers=headers, json={
                    "supplier_tax_id": inv_tax, "document_number": inv_no, "po_number": inv_po,
                    "sku": inv_sku, "billed_qty": b_qty, "billed_unit_price": b_price,
                    "billed_vat_rate": b_vat, "declared_total_amount": decl_tot,
                    "issue_date": datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
                })
                if r.status_code == 200:
                    st.success("Saved!")
                else:
                    try:
                        st.error(r.json().get("detail", r.text))
                    except Exception:
                        st.error(r.text)

with tab3:
    st.subheader("📂 Bulk CSV Upload" if ui_lang == "EN" else "📂 Toplu Fatura / İrsaliye CSV Yükleme")
    uploaded_csv = st.file_uploader("Select CSV File" if ui_lang == "EN" else "CSV Dosyası Seçin", type=["csv"])
    if uploaded_csv and st.button("Import CSV" if ui_lang == "EN" else "CSV Verilerini İçeri Aktar"):
        files = {"file": (uploaded_csv.name, uploaded_csv.getvalue(), "text/csv")}
        res = requests.post(f"{API_BASE_URL}/ingest/supplier-documents/upload-csv", headers=headers, files=files)
        st.json(res.json())

with tab4:
    col_tol, col_ven, col_sc = st.columns(3)
    with col_tol:
        st.subheader("⚙️ Tolerances & SMTP" if ui_lang == "EN" else "⚙️ Tolerans & SMTP Ayarları")
        with st.form("tol_form"):
            q_tol = st.slider("Qty Tolerance (%)" if ui_lang == "EN" else "Miktar Toleransı (%)", 0.0, 10.0, 2.0)
            p_tol = st.slider("Price Tolerance (%)" if ui_lang == "EN" else "Birim Fiyat Toleransı (%)", 0.0, 10.0, 1.0)
            fx_tol = st.slider("FX Tolerance (%)" if ui_lang == "EN" else "Kur Farkı Toleransı (%)", 0.0, 10.0, 1.5)
            max_amt = st.number_input("Max Auto-Approve Amount" if ui_lang == "EN" else "Otonom Onay Parasal Tavanı", value=5000.0)
            sh_mode = st.checkbox("Shadow Mode (Dry-Run)" if ui_lang == "EN" else "Gölge Modu (Shadow Mode)", value=True)
            st.divider()
            st.markdown("**📧 Corporate SMTP Settings**" if ui_lang == "EN" else "**📧 Kurumsal E-posta (SMTP) Ayarları**")
            s_host = st.text_input("SMTP Host", placeholder="://gmail.com")
            s_port = st.number_input("SMTP Port", value=587, step=1)
            s_user = st.text_input("Sender Email" if ui_lang == "EN" else "Gönderici E-posta", placeholder="ap@company.com")
            s_pass = st.text_input("App Password" if ui_lang == "EN" else "Uygulama Şifresi", type="password")
            if st.form_submit_button("Save Settings" if ui_lang == "EN" else "Kuralları & SMTP'yi Kaydet"):
                payload = {"qty_tolerance_percent": q_tol, "price_tolerance_percent": p_tol, "fx_tolerance_percent": fx_tol, "max_auto_approve_amount": max_amt, "shadow_mode": sh_mode, "smtp_port": int(s_port)}
                if s_host:
                    payload["smtp_host"] = s_host
                if s_user:
                    payload["smtp_user"] = s_user
                if s_pass:
                    payload["smtp_password"] = s_pass
                r = requests.put(f"{API_BASE_URL}/ingest/tenants/tolerances", headers=headers, json=payload)
                if r.status_code == 200:
                    st.success("Saved!")
                else:
                    st.error(r.text)

    with col_ven:
        st.subheader("📇 Vendor Email & IBAN" if ui_lang == "EN" else "📇 Tedarikçi E-posta & IBAN")
        with st.form("vendor_form"):
            v_name = st.text_input("Vendor Name" if ui_lang == "EN" else "Tedarikçi Ünvanı", "ABC Supply Ltd.")
            v_tax = st.text_input("Tax ID" if ui_lang == "EN" else "Tedarikçi VKN", "9876543210")
            v_mail = st.text_input("Contact Email" if ui_lang == "EN" else "İletişim E-posta", "billing@abcsupply.com")
            v_iban = st.text_input("Verified IBAN" if ui_lang == "EN" else "Onaylı IBAN", "TR100001")
            if st.form_submit_button("Save Vendor" if ui_lang == "EN" else "Tedarikçi Bilgisi Kaydet"):
                r = requests.post(f"{API_BASE_URL}/ingest/vendors", headers=headers, json={"vendor_name": v_name, "tax_id": v_tax, "contact_email": v_mail, "verified_iban": v_iban})
                if r.status_code == 200:
                    st.success("Saved!")
                else:
                    st.error(r.text)

    with col_sc:
        st.subheader("📊 Vendor Scorecard" if ui_lang == "EN" else "📊 Tedarikçi Karnesi")
        sc_resp = requests.get(f"{API_BASE_URL}/reconcile/vendor-scorecard", headers=headers)
        if sc_resp.status_code == 200 and sc_resp.json():
            st.dataframe(pd.DataFrame(sc_resp.json()), use_container_width=True)
        else:
            st.info("No data yet." if ui_lang == "EN" else "Henüz yeterli veri yok.")
