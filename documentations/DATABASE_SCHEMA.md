# SalesAgent MVP — Database Schema Documentation

## 1. Overview

The SalesAgent MVP uses **SQLite** as its relational database management system.

The database stores information related to:

- Customers and sales-related information
- Products and product catalogue data
- Customer enquiries
- Customer conversations and chat messages
- Lead qualification information
- Customer bookings
- Product quotations
- Products already displayed within a conversation

The schema is initialized programmatically when the application starts. SQLite foreign-key enforcement is enabled to maintain referential integrity between related records.



## 2. Database Design

The database is organized around the customer-sales interaction lifecycle.

The main entities are:

- **Customer** — stores customer information
- **Product** — stores the product catalogue
- **Enquiry** — records customer questions related to products
- **Conversation** — represents a customer chat session
- **Message** — stores individual messages exchanged in a conversation
- **Lead** — stores lead qualification and scoring information
- **Booking** — stores customer bookings
- **Quotation** — stores generated quotation information
- **Shown Product** — tracks products already presented during a conversation

---

## 3. Entity Relationship Overview

```text
                         ┌──────────────┐
                         │  customers   │
                         └──────┬───────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
              ▼                 ▼                 ▼
       ┌────────────┐   ┌──────────────┐   ┌────────────┐
       │ enquiries  │   │ conversations│   │   leads    │
       └─────┬──────┘   └──────┬───────┘   └────────────┘
             │                 │
             ▼                 ▼
       ┌────────────┐    ┌────────────┐
       │  products  │    │  messages  │
       └────────────┘    └────────────┘
             ▲                 │
             │                 │
             │                 ▼
             │          ┌───────────────┐
             └──────────│ shown_products│
                        └───────────────┘


                         ┌──────────────┐
                         │  customers   │
                         └──────┬───────┘
                                │
                     ┌──────────┴──────────┐
                     ▼                     ▼
              ┌────────────┐       ┌─────────────┐
              │  bookings  │       │ quotations  │
              └────────────┘       └─────────────┘
```

---


# 4. Customers Table

### Table Name

`customers`

### Purpose

Stores information about customers who interact with the SalesAgent system, including contact details and sales-related information.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique customer identifier |
| `name` | TEXT | — | Customer name |
| `phone` | TEXT | UNIQUE | Customer phone number |
| `email` | TEXT | — | Customer email address |
| `budget` | REAL | — | Customer's stated budget |
| `interested_product` | TEXT | — | Product the customer is interested in |
| `lead_status` | TEXT | Default: `Cold` | Current lead classification |
| `lead_score` | INTEGER | Default: `0` | Numerical lead score |
| `conversation_summary` | TEXT | — | Summary of the customer's conversation |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Record creation timestamp |
| `updated_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Last update timestamp |


# 5. Products Table

### Table Name

`products`

### Purpose

Stores the product catalogue used by the SalesAgent application.

Product information can be retrieved by the search service and used as context for customer interactions.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique product identifier |
| `name` | TEXT | NOT NULL | Product name |
| `category` | TEXT | — | Product category |
| `description` | TEXT | — | Product description |
| `specifications` | TEXT | — | Product specifications |
| `faq` | TEXT | — | Frequently asked questions and answers |
| `price` | REAL | — | Product price |
| `stock` | INTEGER | Default: `0` | Available stock quantity |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Record creation timestamp |



---

# 6. Enquiries Table

### Table Name

`enquiries`

### Purpose

Stores customer questions or enquiries related to products.

An enquiry can be associated with both a customer and a product.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique enquiry identifier |
| `customer_id` | INTEGER | Foreign Key | Customer who submitted the enquiry |
| `product_id` | INTEGER | Foreign Key | Product associated with the enquiry |
| `question` | TEXT | — | Customer's question |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Enquiry creation timestamp |

### Relationships

- One customer can have multiple enquiries.
- One product can be associated with multiple enquiries.

---

# 7. Conversations Table

### Table Name

`conversations`

### Purpose

Represents individual chat sessions between a customer and the SalesAgent.

A customer may have multiple conversations.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique conversation identifier |
| `customer_id` | INTEGER | Foreign Key | Customer associated with the conversation |
| `started_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Conversation start timestamp |
| `last_active_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Most recent activity timestamp |


### Relationship

```text
One Customer
    │
    ├── Conversation 1
    ├── Conversation 2
    └── Conversation 3
```

This is a **one-to-many** relationship.

---

# 8. Messages Table

### Table Name

`messages`

### Purpose

Stores individual messages exchanged during a conversation, allowing the application to preserve conversation history.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique message identifier |
| `conversation_id` | INTEGER | Foreign Key | Conversation containing the message |
| `role` | TEXT | — | Message sender: `user` or `assistant` |
| `content` | TEXT | — | Message content |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Message creation timestamp |


### Relationship

One conversation can contain multiple messages.


---

# 9. Leads Table

### Table Name

`leads`

### Purpose

Stores lead qualification information associated with customers.

The table contains a numerical score, a categorical status, and a human-readable explanation of the score.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique lead identifier |
| `customer_id` | INTEGER | Foreign Key | Customer associated with the lead |
| `score` | INTEGER | — | Lead qualification score |
| `status` | TEXT | — | Lead classification |
| `reason` | TEXT | — | Human-readable explanation of the lead score |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Lead creation timestamp |



---

# 10. Bookings Table

### Table Name

`bookings`

### Purpose

Stores bookings made by customers.

The schema supports booking types such as appointments, deliveries, and installations.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique booking identifier |
| `customer_id` | INTEGER | Foreign Key | Customer making the booking |
| `booking_type` | TEXT | — | Type of booking |
| `scheduled_date` | TEXT | — | Scheduled date/time |
| `notes` | TEXT | — | Additional booking information |
| `status` | TEXT | Default: `Scheduled` | Current booking status |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Booking creation timestamp |


### Booking Types

The schema identifies:

- `Appointment`
- `Delivery`
- `Installation`


---

# 11. Quotations Table

### Table Name

`quotations`

### Purpose

Stores quotation information generated for customers, including pricing information and the path to the generated quotation PDF.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment | Unique quotation identifier |
| `customer_id` | INTEGER | Foreign Key | Customer associated with the quotation |
| `items_json` | TEXT | — | Serialized list of quotation items |
| `subtotal` | REAL | — | Total before discount and tax |
| `discount` | REAL | — | Discount applied |
| `tax` | REAL | — | Tax amount |
| `total` | REAL | — | Final quotation amount |
| `pdf_path` | TEXT | — | Path to generated quotation PDF |
| `created_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Quotation creation timestamp |



### `items_json`

The `items_json` field stores a serialized list of quotation items.

Each item is expected to contain information such as:

```json
{
    "product_id": 1,
    "name": "Example Product",
    "qty": 2,
    "price": 25000
}
```

A quotation can contain multiple products:


### Important Relationship Note

Although each quotation item can contain a `product_id`, there is **no formal foreign-key constraint** from `quotations.items_json` to `products.id`.

The product relationship inside the JSON data is maintained at the application level rather than through a database foreign key.

---

# 12. Shown Products Table

### Table Name

`shown_products`

### Purpose

Tracks which products have already been displayed as suggestion cards within a particular conversation.

This prevents the same product from repeatedly being attached to subsequent replies in the same conversation.

### Schema

| Column | Data Type | Constraints / Default | Description |
|---|---|---|---|
| `conversation_id` | INTEGER | NOT NULL, Foreign Key | Conversation in which the product was shown |
| `product_id` | INTEGER | NOT NULL, Foreign Key | Product that was shown |
| `shown_at` | TEXT | Default: `CURRENT_TIMESTAMP` | Timestamp when the product was shown |

### Primary Key

The table uses a composite primary key:

```text
(conversation_id, product_id)
```

This ensures that the same product cannot be recorded more than once for the same conversation.

---

# 13. Foreign-Key Relationships

Foreign-key enforcement is explicitly enabled using:

```sql
PRAGMA foreign_keys = ON;
```

The complete foreign-key relationship map is:

| Child Table | Foreign Key | Parent Table | Parent Key |
|---|---|---|---|
| `enquiries` | `customer_id` | `customers` | `id` |
| `enquiries` | `product_id` | `products` | `id` |
| `conversations` | `customer_id` | `customers` | `id` |
| `messages` | `conversation_id` | `conversations` | `id` |
| `leads` | `customer_id` | `customers` | `id` |
| `bookings` | `customer_id` | `customers` | `id` |
| `quotations` | `customer_id` | `customers` | `id` |
| `shown_products` | `conversation_id` | `conversations` | `id` |
| `shown_products` | `product_id` | `products` | `id` |

---

# 14. Relationship Model

```text
CUSTOMERS
   │
   ├──< ENQUIRIES >── PRODUCTS
   │
   ├──< CONVERSATIONS
   │          │
   │          ├──< MESSAGES
   │          │
   │          └──< SHOWN_PRODUCTS >── PRODUCTS
   │
   ├──< LEADS
   │
   ├──< BOOKINGS
   │
   └──< QUOTATIONS
```

The `<` notation represents a one-to-many relationship.

Examples:

- One customer → Many conversations
- One conversation → Many messages
- One customer → Many bookings
- One customer → Many quotations
- One product → Many enquiries
- One conversation → Many shown products

---

# 15. Primary Keys

| Table | Primary Key |
|---|---|
| `customers` | `id` |
| `products` | `id` |
| `enquiries` | `id` |
| `conversations` | `id` |
| `messages` | `id` |
| `leads` | `id` |
| `bookings` | `id` |
| `quotations` | `id` |
| `shown_products` | `conversation_id`, `product_id` |

Most tables use an integer auto-incrementing primary key.

The `shown_products` table uses a composite primary key consisting of `conversation_id` and `product_id`.

---

# 17. Constraints

The schema uses several database constraints to maintain data integrity.

### Primary Key

Primary keys uniquely identify records.

Example:

```sql
id INTEGER PRIMARY KEY AUTOINCREMENT
```

### NOT NULL

`NOT NULL` ensures that required values are supplied.

Examples:

```sql
name TEXT NOT NULL
```

in `products`, and:

```sql
conversation_id INTEGER NOT NULL
product_id INTEGER NOT NULL
```

in `shown_products`.

### UNIQUE

The customer's phone number is unique:

```sql
phone TEXT UNIQUE
```

This prevents duplicate customer phone numbers.

### DEFAULT

Default values provide an initial value when no explicit value is supplied.

| Field | Default |
|---|---|
| `customers.lead_status` | `Cold` |
| `customers.lead_score` | `0` |
| `products.stock` | `0` |
| `bookings.status` | `Scheduled` |
| Timestamp fields | `CURRENT_TIMESTAMP` |

### FOREIGN KEY

Foreign keys establish relationships between related records and help maintain referential integrity.

---

# 18. Timestamp Management

The schema uses SQLite's:

```sql
CURRENT_TIMESTAMP
```

for automatic timestamp initialization.

Timestamp fields include:

- `customers.created_at`
- `customers.updated_at`
- `products.created_at`
- `enquiries.created_at`
- `conversations.started_at`
- `conversations.last_active_at`
- `messages.created_at`
- `leads.created_at`
- `bookings.created_at`
- `quotations.created_at`
- `shown_products.shown_at`

The `customers` table includes both creation and update timestamp fields.

---

# 19. Database Initialization

The database schema is defined in the `SCHEMA` constant in the database module.

The `init_db()` function initializes the database:

```python
def init_db() -> None:
    # Creates all tables if they do not already exist.
    with get_connection() as conn:
        conn.executescript(SCHEMA)
```

Each table is created using:

```sql
CREATE TABLE IF NOT EXISTS
```

This makes database initialization safe to execute when the application starts because existing tables are not recreated.

---

# 20. Database Connection Management

Database connections are managed through the `get_connection()` context manager.

The connection-management process is:

1. Ensure the database directory exists.
2. Create a SQLite connection.
3. Configure row access by column name.
4. Enable SQLite foreign-key enforcement.
5. Yield the connection to the calling code.
6. Commit the transaction after successful execution.
7. Close the connection.

This centralizes SQLite connection handling and prevents database connection logic from being duplicated throughout the service layer.

---

# 21. Data Integrity Considerations

The schema provides several mechanisms for maintaining data integrity:

- Primary keys provide unique record identification.
- Foreign keys maintain relationships between related entities.
- The unique phone constraint prevents duplicate customer phone numbers.
- `NOT NULL` constraints ensure required fields are populated.
- Default values provide sensible initial states.
- The composite primary key in `shown_products` prevents duplicate product-display records within a conversation.
- Foreign-key enforcement is explicitly enabled using `PRAGMA foreign_keys = ON`.

---

# 22. Complete Database Reference

| Table | Primary Key | Main Foreign Keys | Main Purpose |
|---|---|---|---|
| `customers` | `id` | — | Customer information |
| `products` | `id` | — | Product catalogue |
| `enquiries` | `id` | `customer_id`, `product_id` | Customer product enquiries |
| `conversations` | `id` | `customer_id` | Chat sessions |
| `messages` | `id` | `conversation_id` | Conversation messages |
| `leads` | `id` | `customer_id` | Lead scoring and classification |
| `bookings` | `id` | `customer_id` | Customer bookings |
| `quotations` | `id` | `customer_id` | Generated quotations |
| `shown_products` | `conversation_id`, `product_id` | `conversation_id`, `product_id` | Tracks products already shown |

---

## 23. Source of Schema

This documentation is based on the database schema implemented in the SalesAgent MVP's SQLite database module.

The `SCHEMA` SQL definition in the source code is the implementation-level source of truth for the tables, columns, constraints, defaults, and foreign-key relationships described in this document.

Any future changes to the database structure should be reflected in both the implementation and this documentation.
