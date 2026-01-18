# E‑Commerce Serverless Demo

Course project e‑commerce demo with a React frontend and a small set of AWS Lambda (Python) “microservices” backed by MySQL (RDS). The UI supports browsing inventory, adding to cart, checkout (shipping + payment), order creation, and basic order views.

## High‑Level Architecture

- **Frontend (React / CRA)** calls **API Gateway** endpoints.
- **Lambda functions (Python)** handle inventory, payment, shipping, and order processing.
- **MySQL (RDS)** stores inventory, orders, payments, and shipping requests.
- **EventBridge** is used for async shipping events (order → shipping).

## Tech Stack

- **Frontend:** React, react-router-dom, Create React App (`react-scripts`)
- **Backend:** AWS Lambda (Python), `pymysql`, `boto3`
- **Database:** MySQL (RDS), SQL schema dumps in `database/`

## Repository Layout

```
ecommerce/
  lambda/                 # AWS Lambda handlers (Python)
  src/                    # React app
  public/                 # static assets
  database/               # MySQL schema dumps (ignored by default)
  build/                  # production build output (ignored by default)
```

## Services (Lambda)

The `lambda/` folder contains four handlers:

- `lambda_inventoryHandler.py` — returns inventory items
- `lamnda_orderHandler.py` — creates orders, calls payment, writes order data, emits shipping event
- `lambda_payment-service.py` — records a payment transaction and returns a payment token
- `lambda_shipping-service.py` — consumes shipping events and writes shipping requests

## Environment Variables

### Frontend (React)

Frontend env vars are build-time variables embedded into the browser bundle. They are **not secrets**.

- Copy `.env.example` → `.env.local` and fill in the `REACT_APP_*` values.
- The frontend reads configuration from `src/config.js`.

Key variables:

```dotenv
REACT_APP_API_BASE=https://your-api-id.execute-api.your-region.amazonaws.com/dev
REACT_APP_INVENTORY_BASE=
REACT_APP_ORDER_BASE=
REACT_APP_CHAT_BASE=
REACT_APP_TEMPLATES_BASE=
REACT_APP_API_KEY=
```

### Backend (AWS Lambda)

Backend env vars must be configured in **Lambda environment variables** (or Secrets Manager). Do **not** commit real secrets.

Shared DB settings (used by all lambdas):

```dotenv
DB_HOST=...
DB_USER=...
DB_PASS=...
DB_NAME=...
```

Other Lambda settings:

- Order: `PAYMENT_URL`, `SHIPPING_BUS`
- Shipping: `BUSINESS_ID`

Placeholders for all of the above are included in `.env.example`.

## Local Development

### Prerequisites

- Node.js (recommended: 18+)
- npm

### Run the frontend

```bash
npm install
npm start
```

Open http://localhost:3000

## Database

Schemas/dumps live in `database/`:

- `database/ecommerce_schema.sql`
- `database/paymentdb_schema.sql`
- `database/shipping_schema.sql`

Note: this repo currently ignores `database/` and `build/` via `.gitignore`.

## Security Notes (GitHub / Secrets)

- Never commit `.env` files containing real credentials.
- Endpoints (API Gateway URLs) are typically not secrets, but this repo uses placeholders in `.env.example` to avoid publishing specific API IDs.
- Avoid logging full request payloads in Lambda (addresses, tokens, etc.).

## Scripts

- `npm start` — run dev server
- `npm test` — run tests (CRA)
- `npm run build` — production build

## License

Educational use only.

