import json
import os
import pymysql

# We'll create the connection lazily
conn = None

def get_conn():
    """Get (or create) a global DB connection with a short timeout."""
    global conn
    if conn and conn.open:
        return conn

    conn = pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASS"],
        database=os.environ["DB_NAME"],
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=3,
    )
    return conn


def _resp(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,GET",
        },
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    # Fallback: if httpMethod is missing (Lambda console test), treat as GET
    raw_method = event.get("httpMethod")
    method = (raw_method or "GET").upper()

    print(f"[inventory] event httpMethod={raw_method!r} -> using method={method}")

    # CORS preflight
    if method == "OPTIONS":
        return _resp(200, {"message": "ok"})

    if method != "GET":
        return _resp(405, {"error": "METHOD_NOT_ALLOWED"})

    try:
        db = get_conn()

        with db.cursor() as cur:
            cur.execute(
                """
                SELECT ID, NAME, DESCRIPTION, PRICE, AVAILABLE_QTY
                FROM INVENTORY
                """
            )
            rows = cur.fetchall()

        items = [
            {
                "id": row["ID"],
                "name": row["NAME"],
                "description": row.get("DESCRIPTION"),
                "price": float(row["PRICE"]),
                "availableQty": int(row["AVAILABLE_QTY"]),
            }
            for row in rows
        ]

        return _resp(200, {"items": items})

    except Exception as e:
        print("[inventory] ERROR:", repr(e))
        return _resp(500, {"error": str(e)})

