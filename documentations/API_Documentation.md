# SalesAgent API Documentation

**Framework:** Flask
**API Style:** REST / JSON
**Database:** SQLite
**AI:** Groq
**Base URL:** `http://localhost:5000`
**API Prefix:** `/api`

---

## 1. Overview

SalesAgent provides REST APIs for an AI-assisted sales management system. The API supports:

* AI customer conversations
* Product retrieval and recommendations
* Customer and CRM management
* Lead qualification and conversation intelligence
* Quotations and PDF generation
* Bookings
* Dashboard analytics
* AI-generated follow-up suggestions

Requests containing a body should use:

```http
Content-Type: application/json
```

---

# 2. API Endpoints

| Method | Endpoint                              | Purpose                        |
| ------ | ------------------------------------- | ------------------------------ |
| GET    | `/api/products`                       | Retrieve products              |
| POST   | `/api/chat`                           | AI sales conversation          |
| GET    | `/api/customers`                      | List/search customers          |
| GET    | `/api/customers/{id}`                 | Get customer details           |
| GET    | `/api/customers/{id}/bookings`        | Get customer bookings          |
| GET    | `/api/customers/{id}/quotations`      | Get customer quotations        |
| GET    | `/api/bookings`                       | List bookings                  |
| POST   | `/api/bookings`                       | Create booking                 |
| GET    | `/api/bookings/types`                 | Get booking types              |
| PATCH  | `/api/bookings/{id}`                  | Update booking                 |
| POST   | `/api/quotations`                     | Create quotation               |
| GET    | `/api/quotations/{id}/pdf`            | Download quotation PDF         |
| GET    | `/api/dashboard/stats`                | Dashboard statistics           |
| GET    | `/api/dashboard/popular-products`     | Popular products               |
| GET    | `/api/dashboard/recent-conversations` | Recent conversations           |
| POST   | `/api/dashboard/followups`            | Generate follow-up suggestions |

---

# 3. Product API

## Get Products

```http
GET /api/products
```

Returns products from the product catalogue.

### Example Response

```json
[
  {
    "id": 1,
    "name": "Example Product",
    "category": "Electronics",
    "description": "Example product description",
    "specifications": "Example specifications",
    "price": 25000,
    "stock": 10
  }
]
```

**Response:** `200 OK`

---

# 4. AI Chat API

## Send Customer Message

```http
POST /api/chat
```

The main AI endpoint handles customer identification, conversation history, product retrieval, AI response generation, CRM updates, conversation intelligence, and lead scoring.

### Request

```json
{
  "phone": "9000000000",
  "message": "I am looking for a laptop under 50000"
}
```

Optional fields include `name`, `email`, `budget`, and `conversation_id`.

### Response

```json
{
  "answer": "Here are some products that may match your requirements.",
  "retrieved": [
    {
      "id": 1,
      "name": "Example Laptop",
      "price": 47999
    }
  ],
  "customer_id": 1,
  "conversation_id": 1,
  "customer": {
    "id": 1,
    "lead_status": "Warm",
    "lead_score": 30
  }
}
```

**Success:** `200 OK`
**Validation error:** `400 Bad Request`
**AI service failure:** `502 Bad Gateway`

---

# 5. Customer API

## List/Search Customers

```http
GET /api/customers
```

Optional search:

```http
GET /api/customers?search=9000000000
```

## Get Customer

```http
GET /api/customers/{customer_id}
```

Returns CRM information such as customer details, budget, product interest, lead status, score, and conversation summary.

**Not found:** `404 Not Found`

## Customer Bookings

```http
GET /api/customers/{customer_id}/bookings
```

## Customer Quotations

```http
GET /api/customers/{customer_id}/quotations
```

---

# 6. Booking API

## Get Booking Types

```http
GET /api/bookings/types
```

Example:

```json
[
  "Appointment",
  "Delivery",
  "Installation"
]
```

## List Bookings

```http
GET /api/bookings
```

## Create Booking

```http
POST /api/bookings
```

### Request

```json
{
  "customer_id": 1,
  "booking_type": "Installation",
  "scheduled_date": "2026-08-25 10:00",
  "notes": "Installation requested"
}
```

Required fields:

* `customer_id`
* `booking_type`
* `scheduled_date`

**Response:** `201 Created`

## Update Booking

```http
PATCH /api/bookings/{booking_id}
```

```json
{
  "status": "Completed"
}
```

Supported statuses include:

```text
Scheduled
Completed
Cancelled
```

---

# 7. Quotation API

## Create Quotation

```http
POST /api/quotations
```

### Request

```json
{
  "customer_id": 1,
  "items": [
    {
      "product_id": 1,
      "qty": 2
    }
  ],
  "discount": 10,
  "tax": 18
}
```

### Calculation

```text
Item Total = Price × Quantity
Subtotal = Sum of Item Totals
Discount Amount = Subtotal × Discount %
Taxable Amount = Subtotal - Discount
Tax Amount = Taxable Amount × Tax %
Total = Taxable Amount + Tax
```

### Response

```json
{
  "id": 15,
  "subtotal": 75000,
  "discount": 7500,
  "tax": 12150,
  "total": 79650,
  "pdf_url": "/api/quotations/15/pdf"
}
```

**Response:** `201 Created`

## Download Quotation PDF

```http
GET /api/quotations/{quote_id}/pdf
```

Successful response:

```http
200 OK
Content-Type: application/pdf
```

---

# 8. Dashboard API

## Statistics

```http
GET /api/dashboard/stats
```

Example:

```json
{
  "total_customers": 125,
  "total_enquiries": 348,
  "hot_leads": 22,
  "warm_leads": 48,
  "cold_leads": 55
}
```

## Popular Products

```http
GET /api/dashboard/popular-products
```

Returns products ranked using enquiry information.

## Recent Conversations

```http
GET /api/dashboard/recent-conversations
```

Returns recently active customer conversations.

## Follow-Up Suggestions

```http
POST /api/dashboard/followups
```

Generates AI-assisted follow-up suggestions for relevant inactive conversations. Suggestions should be reviewed before being sent to customers.

---

# 9. Lead Scoring

SalesAgent uses rule-based lead scoring.

Typical signals include:

| Signal                            | Score |
| --------------------------------- | ----: |
| Budget above configured threshold |   +30 |
| Urgency detected                  |   +40 |
| Quotation requested               |   +20 |
| Repeat interaction                |   +10 |

Typical classification:

```text
Score >= 70 → Hot
Score >= 40 → Warm
Score < 40  → Cold
```

These values represent the configured business rules and may vary by implementation.

---

# 10. Product Retrieval and RAG

The AI chat uses product retrieval to provide relevant product information.

```text
Customer Message
       ↓
Product Retrieval
       ↓
Relevant Product Context
       ↓
Prompt Construction
       ↓
Groq LLM
       ↓
AI Response
```

Product name, category, description, specifications, FAQ, budget, and conversation context can contribute to retrieval.

---

# 11. Conversation Intelligence

The application can extract information from conversations, including:

* Customer name
* Email
* Phone
* Budget
* Interested product
* Urgency
* Quotation request
* Conversation summary

The extracted information can be used for CRM updates and lead qualification.

---

# 12. Error Handling

The API uses standard HTTP status codes:

| Status | Meaning                |
| ------ | ---------------------- |
| `200`  | Successful request     |
| `201`  | Resource created       |
| `400`  | Invalid request        |
| `404`  | Resource not found     |
| `502`  | AI/LLM service failure |

Typical error format:

```json
{
  "error": "Description of the error"
}
```

---

# 13. Environment Configuration

Typical environment variables:

```env
GROQ_API_KEY=your_api_key
GROQ_MODEL=llama-3.3-70b-versatile
SQLITE_DB_PATH=database/sales_agent.db
REPORTS_DIR=reports
UPLOADS_DIR=uploads
CURRENCY_SYMBOL=₹
DEFAULT_TAX_PERCENT=18
```

**Never commit real API keys or secrets to source control.**

---

# 14. End-to-End API Workflow

A typical sales workflow is:

```text
GET /api/products
        ↓
POST /api/chat
        ↓
Customer & Lead Qualification
        ↓
POST /api/quotations
        ↓
GET /api/quotations/{id}/pdf
        ↓
POST /api/bookings
        ↓
PATCH /api/bookings/{id}
        ↓
POST /api/dashboard/followups
```

---

# 15. API Testing

The API can be tested using **Postman, cURL, Insomnia, Python requests, or automated Flask tests**.

Example:

```python
import requests

response = requests.post(
    "http://localhost:5000/api/chat",
    json={
        "phone": "9000000000",
        "message": "Show me products under 50000"
    }
)

print(response.status_code)
print(response.json())
```

The values shown are fictional placeholders.

---

# 16. Production Recommendations

Before production deployment, consider:

* Authentication and authorization
* Role-based access control
* Input validation
* API rate limiting
* HTTPS
* CORS configuration
* Secure secret management
* PostgreSQL or another production database for higher workloads
* Logging and monitoring

---

# 17. Complete API Reference

```text
PRODUCTS
GET     /api/products

CHAT
POST    /api/chat

CUSTOMERS
GET     /api/customers
GET     /api/customers/{id}
GET     /api/customers/{id}/bookings
GET     /api/customers/{id}/quotations

BOOKINGS
GET     /api/bookings
POST    /api/bookings
GET     /api/bookings/types
PATCH   /api/bookings/{id}

QUOTATIONS
POST    /api/quotations
GET     /api/quotations/{id}/pdf

DASHBOARD
GET     /api/dashboard/stats
GET     /api/dashboard/popular-products
GET     /api/dashboard/recent-conversations
POST    /api/dashboard/followups
```

## Conclusion

The SalesAgent API provides a unified backend for **AI sales conversations, product retrieval/RAG, CRM, lead qualification, quotations, bookings, analytics, and AI-assisted follow-ups**, using Flask, SQLite, and Groq.
