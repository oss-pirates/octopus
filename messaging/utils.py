import re


def format_sms_costs(costs):
    costs = costs / 100
    return f"{costs:.2f}".replace(".", ",")


def cleanup_phone(phone):
    phone = phone.replace(" ", "")
    if phone.startswith("0042"):
        phone = "+420" + phone[5:]
    if len(phone) == 9:
        phone = "+420" + phone
    return phone


def phone_is_valid(phone):
    return re.match(r"^\+420\d{9}$", phone) is not None


def calc_ratio(count, total):
    return round(count / total * 100) if total else 0
