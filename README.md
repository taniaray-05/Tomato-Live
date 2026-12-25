# 🍅 Tomato Live
### Order Dispatch & Live Tracking Backend

A Python-based backend prototype for food delivery management, rider dispatch, GPS location updates, and live order tracking.

Built with **FastAPI, PostgreSQL, and Redis**, Tomato Live demonstrates backend development concepts through an asynchronous food delivery application.

---

## 🚀 Project Overview

Tomato Live simulates the backend operations of a food delivery platform.

The application is designed to manage food orders, maintain rider location information, generate dispatch offers, process mock payment webhooks, and provide live order updates.

The project focuses on REST API development, database management, authentication, caching, data validation, and asynchronous programming.

## ✨ Key Features

- **Authentication & Authorization** — JWT-based authentication and role management.
- **Order Management** — Create orders and manage order status.
- **Idempotency** — Support safe order creation requests.
- **Rider Location Updates** — Store rider GPS coordinates.
- **Redis GEO Integration** — Store geographical rider location data.
- **Rider Dispatch** — Generate offers for nearby available riders.
- **Offer Management** — View and accept delivery offers.
- **Payment Webhooks** — Verify mock payment events using HMAC signatures.
- **Live Order Tracking** — Stream order updates using Server-Sent Events (SSE).
- **Customer Support API** — Provide order-related support responses.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| PostgreSQL | Relational database |
| SQLAlchemy | Asynchronous database ORM |
| Redis | Location storage, presence, and dispatch queue |
| JWT | Authentication |
| Pydantic | Data validation |
| Uvicorn | ASGI server |
| Pytest | Automated testing |

## 🏗️ System Architecture

```text
          Client Applications
                  |
                  v
           FastAPI Backend
                  |
          +-------+-------+
          |               |
          v               v
      PostgreSQL         Redis
          |               |
          |          GEO Location
          |          Rider Presence
          |          Dispatch Queue
          |               |
          +-------+-------+
                  |
                  v
           Dispatch Worker
                  |
                  v
             Rider Offers
                  |
                  v
          Live Order Tracking
                 (SSE)
```

## 📂 Project Structure

```text
Tomato-Live-New/
│
├── app/
│   ├── config.py
│   ├── db.py
│   ├── errors.py
│   ├── main.py
│   ├── models.py
│   └── redis_client.py
│
├── tests/
│   └── test_smoke.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites

Install the following before running the project:

- Python 3.11 or higher
- PostgreSQL
- Redis
- Git

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Tomato-Live-New
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your environment file:

```bash
cp .env.example .env
```

Update the database credentials and replace the example secrets with your own values.

Load the environment variables in Ubuntu/WSL:

```bash
set -a
source .env
set +a
```

### 5. Start PostgreSQL and Redis

```bash
sudo service postgresql start
sudo service redis-server start
```

Make sure the PostgreSQL database and user configured in `DATABASE_URL` exist.

### 6. Run the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📖 API Documentation

After starting the application, access the interactive API documentation:

| Resource | URL |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

## 🔗 Main API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/eval/actors` | Create evaluation actors |
| POST | `/api/orders` | Create a new order |
| GET | `/api/orders/{order_id}` | Retrieve order details |
| POST | `/api/orders/{order_id}/status` | Update order status |
| POST | `/api/riders/{rider_id}/location` | Update rider location |
| GET | `/api/riders/{rider_id}/offers` | Retrieve rider offers |
| POST | `/api/riders/{rider_id}/offers/{offer_id}/accept` | Accept a dispatch offer |
| POST | `/api/payments/webhook` | Process signed payment events |
| GET | `/api/orders/{order_id}/track` | Stream live order updates |
| POST | `/api/support/ask` | Order-related support |

## 🧪 Testing

Run the test suite:

```bash
pytest -q
```

## 🔐 Security Considerations

- Store credentials and application secrets in `.env`.
- Never upload `.env`, JWT tokens, or `actors.json`.
- Use strong, unique secrets outside local development.
- Disable evaluation actor creation on public deployments using `EVAL_ENABLED=false`.
- The payment webhook is a mock integration and does not process real payments.

## 🚧 Current Development Status

Tomato Live is a learning and technical evaluation prototype. Further implementation and testing are required before production deployment.

Planned improvements include:

- Automatic rider reassignment after offer expiration.
- Transactional outbox processing.
- Accurate route-based ETA calculation.
- High-concurrency dispatch testing.
- Database migrations using Alembic.
- Comprehensive integration and end-to-end testing.
- AI-powered customer support integration.

The customer support endpoint currently uses deterministic response templates rather than an external AI model.

## 🎯 Learning Outcomes

This project provides practical experience with:

- Developing asynchronous REST APIs using FastAPI.
- Connecting PostgreSQL with SQLAlchemy.
- Integrating Redis for location and queue management.
- Implementing JWT authentication.
- Handling webhook signature verification.
- Designing order management and dispatch workflows.
- Implementing real-time updates using SSE.
- Writing automated tests using Pytest.

## 👩‍💻 Author

**Tania Ray**

---

⭐ Thank you for exploring Tomato Live!
