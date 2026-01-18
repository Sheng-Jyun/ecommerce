import json
import os
import pymysql
import random
import string
import datetime

# connect to shipping_db
conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASS"],
    database=os.environ["DB_NAME"],   # shipping_db
    autocommit=True,
    cursorclass=pymysql.cursors.DictCursor,
)

BUSINESS_ID = os.environ.get("BUSINESS_ID", "MY_STORE_123")

def _gen_token():
    today = datetime.datetime.utcnow().strftime("%Y%m%d")
    suffix = ''.join(random.choices(string.hexdigits.upper(), k=8))
    return f"SHIP-{today}-{suffix}"

def lambda_handler(event, context):
    # EventBridge will put the shipping data into event["detail"]
    # Avoid logging full event payloads (may contain PII like address).
    try:
        has_detail = isinstance(event, dict) and isinstance(event.get("detail"), dict)
        print(f"[shipping] event received has_detail={has_detail}")
    except Exception:
        pass

    detail = event.get("detail") or {}

    address = detail.get("address")
    packets = int(detail.get("packets", 0))
    total_weight = float(detail.get("totalWeight", 0.0))

    if not address or packets <= 0:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "INVALID_SHIPPING_EVENT"})
        }

    token = _gen_token()

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO SHIPPING_REQUEST
            (BUSINESS_ID, ADDRESS, PACKETS, TOTAL_WEIGHT, TOKEN)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (BUSINESS_ID, address, packets, total_weight, token),
        )

    return {
        "statusCode": 200,
        "body": json.dumps({"shippingToken": token})
    }


