import json, os, pymysql, random, string, datetime

conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASS"],
    database=os.environ["DB_NAME"],
    autocommit=True,
    cursorclass=pymysql.cursors.DictCursor,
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

def _gen_token():
    today = datetime.datetime.utcnow().strftime("%Y%m%d")
    suffix = ''.join(random.choices(string.hexdigits.upper(), k=8))
    return f"PAY-{today}-{suffix}"

def _extract_payload(event):
    """Support both body-json and body string/dict."""
    # 1) Legacy mapping: body-json
    if isinstance(event.get("body-json"), dict):
        return event["body-json"]

    # 2) body may be a JSON string or dict
    raw = event.get("body")
    if isinstance(raw, str):
        try:
            return json.loads(raw or "{}")
        except Exception:
            return {}
    if isinstance(raw, dict):
        return raw

    # 3) fallback
    if isinstance(event, dict):
        return event
    return {}

def lambda_handler(event, context):
    # Be tolerant: default to POST if missing
    method = (
        event.get("httpMethod")
        or event.get("requestContext", {}).get("httpMethod")
        or "POST"
    ).upper()

    if method == "OPTIONS":
        return _resp(200, {"message": "ok"})
    if method != "POST":
        return _resp(405, {"error": "METHOD_NOT_ALLOWED"})

    data = _extract_payload(event)
    payment = data.get("payment") or {}

    method_name = payment.get("method")
    last4 = payment.get("last4")
    amount = float(data.get("amount", 0.0))

    if not method_name or not last4:
        return _resp(400, {"error": "MISSING_PAYMENT_INFO"})

    token = _gen_token()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO PAYMENT_TRANSACTION
                (PAYMENT_METHOD, CARD_LAST4, AMOUNT, TOKEN)
                VALUES (%s, %s, %s, %s)
                """,
                (method_name, last4, amount, token),
            )

        return _resp(201, {"status": "APPROVED", "paymentToken": token})
    except Exception as e:
        return _resp(500, {"error": str(e)})
    

