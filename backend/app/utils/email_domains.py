"""Reject personal mailbox providers for company sign-up."""

FREE_EMAIL_DOMAINS = frozenset({
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "yahoo.in", "ymail.com",
    "outlook.com", "hotmail.com", "live.com", "msn.com", "icloud.com", "me.com", "mac.com",
    "aol.com", "proton.me", "protonmail.com", "gmx.com", "gmx.net", "mail.com", "zoho.com",
    "yandex.com", "yandex.ru", "rediffmail.com", "tutanota.com", "fastmail.com", "hey.com",
    "mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com", "temp-mail.org",
})


def is_work_email(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].lower().strip()
    return bool(domain) and domain not in FREE_EMAIL_DOMAINS
