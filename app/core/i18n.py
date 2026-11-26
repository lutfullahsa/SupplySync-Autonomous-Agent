MESSAGES = {
    "doc_not_found": {
        "EN": "Supplier document '{doc}' was not found.",
        "TR": "{doc} numaralı tedarikçi belgesi bulunamadı."
    },
    "log_not_found": {
        "EN": "Reconciliation log record not found.",
        "TR": "Mutabakat kaydı bulunamadı."
    },
    "invalid_action": {
        "EN": "Action must be either APPROVE or REJECT.",
        "TR": "Aksiyon sadece APPROVE veya REJECT olabilir."
    },
    "draft_not_found": {
        "EN": "No dispute draft message found for this record.",
        "TR": "Gönderilecek itiraz taslağı bulunamadı."
    },
    "vendor_email_missing": {
        "EN": "Vendor email not found. Please enter a recipient email address.",
        "TR": "Tedarikçi e-posta adresi bulunamadı. Lütfen alıcı adresini girin."
    },
    "email_queued": {
        "EN": "Dispute email has been queued for background delivery to {email}.",
        "TR": "İtiraz e-postası {email} adresine arka planda gönderilmek üzere kuyruğa alındı."
    },
    "email_simulated": {
        "EN": "Email dispatch simulated (SMTP not configured). Configure corporate SMTP in Tab 4 for live delivery.",
        "TR": "SMTP ayarları tanımlanmadığı için e-posta gönderimi simüle edildi. Gerçek gönderim için 4. Sekmeden SMTP bilgilerinizi girin."
    },
    "demo_seeded": {
        "EN": "Sample enterprise scenario (Vendor + PO + Damaged Receipt + Discrepant Invoice) loaded! Document: {doc}",
        "TR": "Örnek kurumsal senaryo (Tedarikçi + Sipariş + Hasarlı İrsaliye + Hatalı Fatura) yüklendi! Belge: {doc}"
    }
}

def t(key: str, is_en: bool = False, **kwargs) -> str:
    lang = "EN" if is_en else "TR"
    template = MESSAGES.get(key, {}).get(lang, key)
    return template.format(**kwargs) if kwargs else template
