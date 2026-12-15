from __future__ import annotations

import base64
import json
import os
import urllib.request
import uuid
from decimal import Decimal


def _post(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def create_payment_link(amount: Decimal, customer: str, phone: str | None, reference: str, dry_run: bool) -> str:
    key, secret = os.environ.get("RAZORPAY_KEY_ID"), os.environ.get("RAZORPAY_KEY_SECRET")
    if dry_run or not (key and secret):
        return f"https://rzp.io/l/{uuid.uuid5(uuid.NAMESPACE_URL, reference).hex[:8]}"
    auth = base64.b64encode(f"{key}:{secret}".encode()).decode()
    payload = {"amount": int(amount * 100), "currency": "INR", "reference_id": reference,
               "description": f"Invoice {reference}", "customer": {"name": customer, "contact": phone or ""},
               "notify": {"sms": False, "email": False}, "reminder_enable": False}
    return _post("https://api.razorpay.com/v1/payment_links", payload, {"Authorization": f"Basic {auth}"})["short_url"]


def send_whatsapp(phone: str, message: str, dry_run: bool) -> dict:
    token, phone_id = os.environ.get("WHATSAPP_TOKEN"), os.environ.get("WHATSAPP_PHONE_ID")
    if dry_run or not (token and phone_id):
        return {"dry_run": True, "to": phone, "message": message}
    payload = {"messaging_product": "whatsapp", "to": f"91{phone}", "type": "text", "text": {"body": message}}
    return _post(f"https://graph.facebook.com/v21.0/{phone_id}/messages", payload, {"Authorization": f"Bearer {token}"})
