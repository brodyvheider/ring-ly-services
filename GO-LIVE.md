# GET IT LIVE TODAY — Missed-Call Text-Back

Follow these in order. Total hands-on time ~40 minutes. The only wait is A2P approval (1–3 days), and you can test before it clears.

Everything you need is in this folder: the app, dependencies, and deploy config.

---

## PHASE 1 — Twilio (15 min)

1. **Sign up** at [twilio.com](https://www.twilio.com) and verify your email + phone.
2. **Upgrade out of trial.** A trial account can only text *verified* numbers — useless for real customers. Add a payment method and a bit of funds (~$20 gets you started). This is required to text actual leads.
3. **Buy a phone number:** Console → Phone Numbers → Buy a number. Filter for **Voice + SMS** capable, local area code (512 for Austin). ~$1.15/mo. This is your test number today, your first client's number tomorrow.
4. **Grab your credentials:** Console dashboard → copy your **Account SID** and **Auth Token**. You'll paste these into Render next.

---

## PHASE 2 — Deploy the app (15 min)

5. **Put this folder in a GitHub repo.** Create a new repo, upload every file in this folder (the app, `requirements.txt`, `render.yaml`, `Procfile`, `.gitignore`, `.env.example`).
6. **Deploy to Render:** [render.com](https://render.com) → New → **Blueprint** → connect your repo. Render reads `render.yaml` automatically.
7. **Paste your secrets** when prompted: `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN`.
8. **Deploy.** In ~2 min you'll get a public URL like `https://missed-call-textback.onrender.com`.
9. **Confirm it's up:** visit `https://your-url.onrender.com/health` — you should see `{"ok": true, ...}`.

> **Plan note:** `render.yaml` is set to the **Starter ($7/mo)** plan on purpose — it stays awake 24/7. A sleeping free instance cold-starts too slowly and Twilio's webhook times out, so a real call could fail. Use `free` only while testing; switch to `starter` before any client relies on it.

---

## PHASE 3 — Connect Twilio to your app (5 min)

10. In Twilio, open your number's config page and set:
    - **Voice → "A call comes in":** Webhook → `https://your-url.onrender.com/voice` → HTTP **POST**
    - **Messaging → "A message comes in":** Webhook → `https://your-url.onrender.com/sms` → HTTP **POST**
    - Save.

---

## PHASE 4 — Register A2P 10DLC (do it now — approval takes 1–3 days)

11. Twilio Console → Messaging → **Regulatory Compliance / A2P 10DLC**. Register a **Brand** (your business info) and a **Campaign** (use case: customer care / notifications — "texting back customers who called us"). Small one-time + monthly carrier fees (verify current pricing in-console).
    - Until it's approved, texts to numbers other than your own verified ones may be filtered. **You can still fully test with your own phone today.** Register now so you're cleared by the time you sign a client.

---

## PHASE 5 — Test it end to end (5 min)

12. Open `missed_call_textback.py` and set the `CLIENTS` block to yourself:
    ```python
    CLIENTS = {
        "+1512XXXXXXX": {                     # your Twilio number
            "business_name": "Test Co",
            "owner_phone":   "+1512YYYYYYY",  # your personal cell
            "ring_seconds":  18,
            "textback": "Thanks for calling Test Co — sorry we missed you! Reply here and we'll get right back to you.",
        },
    }
    ```
    Commit + push (Render auto-redeploys).
13. **From a different phone,** call your Twilio number and let it ring out (don't answer your cell). Within a few seconds that phone should get the text-back. ✅
14. **Reply** to the text — your cell (the "owner") should get the lead-reply notification. ✅

If both work, the machine is live.

---

## PHASE 6 — Sign your first client

15. Buy them a Twilio number → add their block to `CLIENTS` → point that number's webhooks at your app → have them **forward their published business line** to the Twilio number (or put the Twilio number on their Google listing). Their missed calls now convert into texts.
16. Bill them with your Stripe $99/mo link. Offer the 14-day trial so recovered leads sell it for you.

---

## Quick cost math (so you know your margins)

| Item | Rough cost |
|------|-----------|
| Render (always-on) | $7/mo total, not per client |
| Twilio number | ~$1.15/mo per client |
| Texts | ~$0.008 each |
| Call forwarding | ~$0.015/min |
| A2P fees | small one-time + monthly, account-wide |

You charge **$99–149/mo per client.** After the first client covers your $7 Render bill, nearly every dollar is margin.

---

## If something breaks

- **No text-back fired?** The owner's voicemail probably answered first. Lower `ring_seconds` (try 15).
- **Texts not delivering to real customers?** A2P isn't approved yet, or the number isn't attached to the approved campaign.
- **First call after quiet hours failed?** You're on the free plan and it slept — switch to Starter.
- **Webhook errors in Twilio?** Check the Render logs; confirm the webhook URLs end in `/voice` and `/sms` and are set to POST.
