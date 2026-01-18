import json
import os
import pymysql
import datetime
import random
import string
import urllib.request
import urllib.error
import boto3

events = boto3.client("events")
EVENT_BUS_NAME = os.environ.get("SHIPPING_BUS", "ShippingBus")

# ---------- DB connection using env vars ----------
conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASS"],
    database=os.environ["DB_NAME"],
    autocommit=False,
    cursorclass=pymysql.cursors.DictCursor,
)

PAYMENT_URL = os.environ.get(
    "PAYMENT_URL",
    # fallback: hard-code if you want, but better to use env var
    "https://ybfzpctey6.execute-api.us-east-2.amazonaws.com/dev/payment",
)

def _resp(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST",
        },
        "body": json.dumps(body),
    }

def _confirm():
    today = datetime.datetime.utcnow().strftime("%Y%m%d")
    suffix = ''.join(random.choices(string.hexdigits.upper(), k=6))
    return f"ORD-{today}-{suffix}"

def _extract_payload(event):
    # helpful for debugging in CloudWatch
    print("EVENT:", json.dumps(event))

    # 1) legacy mapping: body-json
    if isinstance(event.get("body-json"), dict):
        return event["body-json"]

    raw_body = event.get("body")

    # 2) proxy integration: body is JSON string
    if isinstance(raw_body, str):
        try:
            return json.loads(raw_body or "{}")
        except Exception:
            return {}

    # 3) body is already dict
    if isinstance(raw_body, dict):
        return raw_body

    # 4) fallback: whole event
    if isinstance(event, dict):
        return event

    return {}

def _send_shipping_event(order_id, items, shipping):
    """
    Send asynchronous shipping event via EventBridge.
    Each line item => 1 packet.
    Each unit has weight 1.0 lb -> totalWeight = sum(qty).
    """
    packets = len(items)
    total_weight = float(sum(int(it.get("qty", 0)) for it in items))

    detail = {
        "orderId": order_id,
        "address": shipping.get("address"),
        "packets": packets,
        "totalWeight": total_weight,
    }

    print("Sending shipping event:", detail)

    events.put_events(
        Entries=[
            {
                "Source": "order.service",
                "DetailType": "order.ship",
                "Detail": json.dumps(detail),
                "EventBusName": EVENT_BUS_NAME,
            }
        ]
    )


def _call_payment_service(payment, amount):
    """
    Call the Payment microservice synchronously.
    Expect JSON like: { "status": "APPROVED", "paymentToken": "PAY-..." }
    """
    payload = {
        "payment": {
            "method": payment.get("method"),
            "last4": payment.get("last4"),
        },
        "amount": float(amount),
    }

    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        PAYMENT_URL,
        data=data_bytes,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req) as resp:
            resp_body = resp.read().decode("utf-8") or "{}"
            outer = json.loads(resp_body)

            # handle both direct and wrapped Lambda shape
            inner = outer
            if isinstance(outer, dict) and "body" in outer and not outer.get("paymentToken") and not outer.get("status"):
                try:
                    inner = json.loads(outer["body"])
                except Exception:
                    inner = outer

            return {
                "http_status": resp.getcode(),
                "body": inner,
            }

    except urllib.error.HTTPError as e:
        # if payment service returns e.g. 400, 500
        try:
            err_body = e.read().decode("utf-8")
        except Exception:
            err_body = ""
        print("Payment HTTPError:", e.code, err_body)
        return {
            "http_status": e.code,
            "body": {"error": err_body or str(e)},
        }
    except Exception as e:
        print("Payment call failed:", str(e))
        return {
            "http_status": 500,
            "body": {"error": str(e)},
        }

def lambda_handler(event, context):
    """
    Order placement Lambda.
    We assume API Gateway already routes POST /order-processing/order here.
    """

    # CORS preflight
    method = (event.get("httpMethod") or "").upper()
    if method == "OPTIONS":
        return _resp(200, {"message": "ok"})

    # DO NOT enforce method == POST here; API GW already does that.

    data = _extract_payload(event)

    items = data.get("items") or []
    payment = data.get("payment") or {}
    shipping = data.get("shipping") or {}

    if not items:
        return _resp(400, {"error": "NO_ITEMS"})

    # ---------- compute total amount from items ----------
    # Here we trust frontend pass price; you could also re-query DB to be strict.
    total_amount = 0.0
    for it in items:
        price = float(it.get("price", 0.0))
        qty   = int(it.get("qty", 0))
        total_amount += price * qty

    # ---------- call Payment microservice ----------
    pay_result = _call_payment_service(payment, total_amount)
    print("Payment result:", pay_result)

    if pay_result["http_status"] not in (200, 201):
        return _resp(502, {
            "error": "PAYMENT_SERVICE_ERROR",
            "details": pay_result["body"],
        })

    body = pay_result["body"]
    if body.get("status") != "APPROVED" or not body.get("paymentToken"):
        return _resp(400, {
            "error": "PAYMENT_DECLINED_OR_INVALID",
            "details": body,
        })

    payment_token = body["paymentToken"]

    try:
        with conn.cursor() as cur:
            # ---------- 1) PAYMENT_INFO (NO card details here) ----------
            cur.execute(
                """
                INSERT INTO PAYMENT_INFO (PAYMENT_METHOD, PAYMENT_TOKEN)
                VALUES (%s, %s)
                """,
                (payment.get("method"), payment_token),
            )
            payment_id = cur.lastrowid

            # ---------- 2) SHIPPING_INFO ----------
            cur.execute(
                """
                INSERT INTO SHIPPING_INFO (RECIPIENT_NAME, FULL_ADDRESS)
                VALUES (%s, %s)
                """,
                (shipping.get("name"), shipping.get("address")),
            )
            shipping_id = cur.lastrowid

            # ---------- 3) CUSTOMER_ORDER ----------
            cur.execute(
                """
                INSERT INTO CUSTOMER_ORDER
                (CUSTOMER_NAME, CUSTOMER_EMAIL,
                 SHIPPING_INFO_ID_FK, PAYMENT_INFO_ID_FK, STATUS)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    shipping.get("name"),
                    None,  # if you pass email, put here
                    shipping_id,
                    payment_id,
                    "New",
                ),
            )
            order_id = cur.lastrowid

            # ---------- 4) Check stock + line items + deduct (still DB-based) ----------
            insufficient = []

            for it in items:
                iid = str(it.get("id"))
                qty = int(it.get("qty", 0))

                # lookup inventory (for Lab 9 you could replace this with an HTTP call)
                cur.execute(
                    "SELECT NAME, AVAILABLE_QTY FROM INVENTORY WHERE ID = %s",
                    (iid,),
                )
                row = cur.fetchone()

                if not row:
                    insufficient.append(
                        {"id": iid or "UNKNOWN", "requested": qty, "available": 0}
                    )
                    continue

                available = int(row["AVAILABLE_QTY"])
                if qty <= 0 or qty > available:
                    insufficient.append(
                        {"id": iid, "requested": qty, "available": available}
                    )
                    continue

                # insert line item
                cur.execute(
                    """
                    INSERT INTO CUSTOMER_ORDER_LINE_ITEM
                    (ITEM_ID, ITEM_NAME, QUANTITY, CUSTOMER_ORDER_ID_FK)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (iid, row["NAME"], qty, order_id),
                )

                # deduct inventory
                cur.execute(
                    """
                    UPDATE INVENTORY
                    SET AVAILABLE_QTY = AVAILABLE_QTY - %s
                    WHERE ID = %s
                    """,
                    (qty, iid),
                )

            # any insufficient → rollback & 409
            if insufficient:
                conn.rollback()
                return _resp(
                    409,
                    {
                        "status": "REJECTED",
                        "error": "insufficient_inventory",
                        "details": insufficient,
                    },
                )

        # everything OK → commit
        conn.commit()

        # ---- NEW: send async shipping event ----
        try:
            _send_shipping_event(order_id, items, shipping)
        except Exception as e:
            # Do NOT fail the order if shipping event fails; just log it
            print("Failed to send shipping event:", e)

        return _resp(
            201,
            {
                "status": "ACCEPTED",
                "confirmation": _confirm(),
            },
        )



    except Exception as e:
        conn.rollback()
        return _resp(500, {"error": str(e)})
