from odoo import models, fields, api
import requests
import json

class AccountMove(models.Model):
    _inherit = "account.move"

    webhook_sent = fields.Boolean("Webhook Sent", default=False)

    @api.model
    def create(self, vals):
        record = super(AccountMove, self).create(vals)
        # Don't send webhook on creation yet (unpaid invoices)
        return record

    def write(self, vals):
        res = super(AccountMove, self).write(vals)
        for rec in self:
            # Check if payment_state changed to 'paid' and webhook not sent yet
            if rec.payment_state == 'paid' and not rec.webhook_sent:
                rec.send_payment_webhook()
        return res

    def send_payment_webhook(self):
        url = "https://https://slimy-lights-boil.loca.lt/api/payments/webhook"
        payload = {
            "event_type": "payment.status.updated",
            "data": {
                "reference": self.name,
                "invoice_id": self.id,
                "amount": float(self.amount_total),
                "currency": self.currency_id.name if self.currency_id else None,
                "payment_state": self.payment_state,
                "partner": self.partner_id.name if self.partner_id else None,
                "invoice_date": str(self.invoice_date),
                "invoice_date_due": str(self.invoice_date_due),
            }
        }
        headers = {"Content-Type": "application/json"}

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            if response.status_code == 200:
                self.webhook_sent = True
                self.message_post(
                    body=f"✅ Webhook sent to {url} (Status {response.status_code})"
                )
            else:
                self.message_post(
                    body=f"❌ Webhook failed: {response.status_code} - {response.text}"
                )
        except Exception as e:
            self.message_post(body=f"❌ Webhook exception: {str(e)}")
