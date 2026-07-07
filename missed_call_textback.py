#!/usr/bin/env python3
"""
MISSED-CALL TEXT-BACK SERVICE
=============================
When a customer calls your client's business and nobody answers,
this instantly texts that customer back so the lead doesn't call
the next competitor. Recovers jobs that would otherwise be lost.

HOW THE CALL FLOWS:
  Customer calls the business's Twilio number
    -> we forward the call to the owner's real cell
    -> if the owner ANSWERS: nothing else happens, normal call
    -> if the owner MISSES it: we auto-text the customer back
    -> customer replies -> we notify the owner so they can respond

Built to serve MANY clients from one deployment: each client is one
entry in the CLIENTS dict, keyed by their Twilio number.

REQUIREMENTS:  pip install flask twilio
RUN LOCALLY:   flask --app missed_call_textback run
DEPLOY:        any host with a public URL (Render, Railway, Fly.io)
"""

import os
import logging
from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Dial
from twilio.rest import Client

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)

# --- Twilio credentials (set these as environment variables, never hardcode) ---
TWILIO_SID  = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH = os.environ.get("TWILIO_AUTH_TOKEN")
twilio = Client(TWILIO_SID, TWILIO_AUTH)


# ======================================================================
# CLIENT CONFIG  —  add one block per business you sign.
# Key = the Twilio number that receives their calls (E.164 format).
# ======================================================================
CLIENTS = {
    "+15125550100": {
        "business_name": "Garcia Plumbing",
        "owner_phone":   "+15125550111",   # owner's real cell — calls forward here
        "ring_seconds":  18,               # keep BELOW the owner's voicemail pickup
        "textback": (
            "Hi! Thanks for calling Garcia Plumbing — sorry we missed you. "
            "Reply right here and we'll get back to you fast. "
            "What do you need help with?"
        ),
    },
    # "+15125550200": { ... next client ... },
}


@app.route("/voice", methods=["POST"])
def voice():
    """Incoming call -> forward to the owner. The 'action' fires after the
    dial attempt with the result, so we can text back on a miss."""
    to_number = request.form.get("To")
    cfg = CLIENTS.get(to_number)
    resp = VoiceResponse()

    if not cfg:
        resp.say("This number is not configured.")
        return _xml(resp)

    # answer_on_bridge keeps the caller hearing ringing until pickup and makes
    # the call-status reporting accurate.
    dial = Dial(
        timeout=cfg["ring_seconds"],
        action="/dial-status",
        answer_on_bridge=True,
    )
    dial.number(cfg["owner_phone"])
    resp.append(dial)
    return _xml(resp)


@app.route("/dial-status", methods=["POST"])
def dial_status():
    """Runs after the forward attempt. If the owner didn't answer, text the caller."""
    status    = request.form.get("DialCallStatus")   # completed / no-answer / busy / failed
    to_number = request.form.get("To")               # the Twilio (business) number
    caller    = request.form.get("From")             # the customer who called
    cfg = CLIENTS.get(to_number)

    if cfg and status != "completed":
        try:
            twilio.messages.create(to=caller, from_=to_number, body=cfg["textback"])
            app.logger.info(f"Text-back sent to {caller} for {cfg['business_name']} (status={status})")
        except Exception as e:
            app.logger.error(f"Text-back failed: {e}")

    return _xml(VoiceResponse())


@app.route("/sms", methods=["POST"])
def sms():
    """Customer replies to the text-back -> notify the owner with the number so
    they can call/text the lead directly. (v2: thread replies through a dashboard.)"""
    to_number = request.form.get("To")
    frm       = request.form.get("From")
    body      = request.form.get("Body", "")
    cfg = CLIENTS.get(to_number)

    if cfg:
        try:
            twilio.messages.create(
                to=cfg["owner_phone"],
                from_=to_number,
                body=f"↩️ Lead {frm} replied to {cfg['business_name']}:\n\"{body}\"\nText or call them back.",
            )
        except Exception as e:
            app.logger.error(f"Reply forward failed: {e}")

    return _xml(Response("<Response></Response>", mimetype="text/xml"))


@app.route("/health")
def health():
    return {"ok": True, "clients": len(CLIENTS)}


def _xml(resp):
    return Response(str(resp), mimetype="text/xml")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
