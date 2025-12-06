# Multi-Tenant E-Commerce Platform

A scalable multi-tenant e-commerce backend system built with Django and Django REST Framework, enabling multiple vendors to manage their independent stores on a shared infrastructure.

## 🚀 Features

- **Multi-Tenancy**: Complete data isolation for each vendor/store
- **Role-Based Access Control (RBAC)**: Store Owner, Staff, and Customer roles with granular permissions
- **JWT Authentication**: Secure token-based authentication with tenant and role claims
- **RESTful APIs**: Comprehensive CRUD operations for products, orders, and customers
- **Tenant Isolation**: Each vendor can only access their own data
- **Order Management**: Complete order workflow with status tracking and inventory management
- **Permission System**: Flexible permission model for fine-grained access control

---

## 📋 Prerequisites

- Python 3.8+
- PostgreSQL 12+
- pip (Python package manager)
- Git

---

## 🛠️ Setup Instructions

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd ecommerce-platform
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
DB_ENGINE=django.db.backends.postgresql
DB_NAME=ecommerce
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=127.0.0.1
DB_PORT=5432

# CORS Settings
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

# JWT Settings
JWT_ACCESS_TOKEN_LIFETIME_HOURS=1
JWT_REFRESH_TOKEN_LIFETIME_DAYS=7
```

### 5. Create PostgreSQL Database

```bash
# Login to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE ecommerce;

# Exit PostgreSQL
\q
```

### 6. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Create Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 8. Run Development Server

```bash
python manage.py runserver
```

The server will start at `http://127.0.0.1:8000/`

---

## 📚 API Documentation

### Base URL
```
http://127.0.0.1:8000/api/
```

### Authentication Endpoints

#### 1. User Registration
```http
POST /api/register/
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "name": "John Doe",
  "mobile_number": "+1234567890",
  "password": "SecurePass123!",
  "password2": "SecurePass123!",
  "role_name": "customer",
  "tenant_id": 1
}
```

**Role Options:** `store_owner`, `staff`, `customer`

**Response:**
```json
{
  "message": "Registration successful",
  "tokens": {
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }
}
```

#### 2. User Login
```http
POST /api/login/
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response:**
```json
{
  "message": "Login successful",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "John Doe",
    "role": 2
  },
  "permissions": {
    "Products": ["view", "create", "edit"],
    "Orders": ["view", "create"]
  },
  "tokens": {
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }
}
```

---

### Tenant Management

#### 3. List/Create Tenants
```http
GET /api/tenants/
POST /api/tenants/
```

**POST Request Body:**
```json
{
  "store_name": "My Awesome Store",
  "domain": "mystore.com",
  "subdomain": "mystore",
  "contact_email": "contact@mystore.com",
  "contact_phone": "+1234567890"
}
```

#### 4. Tenant Detail
```http
GET /api/tenants/{id}/
PUT /api/tenants/{id}/
DELETE /api/tenants/{id}/
```

---

### Product Management

#### 5. List/Create Products
```http
GET /api/products/
POST /api/products/
```

**Headers:**
```
Authorization: JWT <access_token>
```

**POST Request Body:**
```json
{
  "name": "Laptop",
  "description": "High-performance laptop",
  "price": "999.99",
  "stock": 50,
  "sku": "LAP-001",
  "is_active": true,
  "assigned_staff_ids": [2, 3]
}
```

**Response:**
```json
{
  "id": 1,
  "tenant": 1,
  "tenant_name": "My Awesome Store",
  "name": "Laptop",
  "description": "High-performance laptop",
  "price": "999.99",
  "stock": 50,
  "sku": "LAP-001",
  "is_active": true,
  "is_in_stock": true,
  "assigned_staff_details": [
    {
      "id": 2,
      "email": "staff@store.com",
      "name": "Staff User"
    }
  ],
  "created_at": "2024-12-06T10:30:00Z",
  "updated_at": "2024-12-06T10:30:00Z"
}
```

#### 6. Product Detail
```http
GET /api/products/{id}/
PUT /api/products/{id}/
DELETE /api/products/{id}/
```

**Access Control:**
- **Store Owner**: Full access to all products
- **Staff**: Can edit only assigned products
- **Customer**: Read-only access to active products

---

### Customer Management

#### 7. List/Create Customers
```http
GET /api/customers/
POST /api/customers/
```

**POST Request Body:**
```json
{
  "address": "123 Main St",
  "city": "New York",
  "state": "NY",
  "pin_code": "10001",
  "country": "USA"
}
```

#### 8. Customer Detail
```http
GET /api/customers/{id}/
PUT /api/customers/{id}/
```

---

### Order Management

#### 9. List/Create Orders
```http
GET /api/orders/
POST /api/orders/
```

**POST Request Body (Customer only):**
```json
{
  "status": "pending",
  "notes": "Please deliver between 9 AM - 5 PM",
  "items": [
    {
      "product": 1,
      "quantity": 2
    },
    {
      "product": 5,
      "quantity": 1
    }
  ]
}
```

**Response:**
```json
{
  "id": 1,
  "tenant": 1,
  "tenant_name": "My Awesome Store",
  "order_number": "ORD-A1B2C3D4",
  "customer": 1,
  "customer_name": "John Doe",
  "customer_email": "john@example.com",
  "status": "pending",
  "total_amount": "2999.97",
  "notes": "Please deliver between 9 AM - 5 PM",
  "assigned_staff": null,
  "assigned_staff_name": null,
  "items": [
    {
      "id": 1,
      "product": 1,
      "product_name": "Laptop",
      "product_sku": "LAP-001",
      "quantity": 2,
      "price": "999.99",
      "subtotal": "1999.98",
      "created_at": "2024-12-06T10:30:00Z"
    },
    {
      "id": 2,
      "product": 5,
      "product_name": "Mouse",
      "product_sku": "MOU-001",
      "quantity": 1,
      "price": "999.99",
      "subtotal": "999.99",
      "created_at": "2024-12-06T10:30:00Z"
    }
  ],
  "is_completed": false,
  "item_count": 2,
  "created_at": "2024-12-06T10:30:00Z",
  "updated_at": "2024-12-06T10:30:00Z"
}
```

#### 10. Order Detail
```http
GET /api/orders/{id}/
PUT /api/orders/{id}/
```

#### 11. Update Order Status
```http
PATCH /api/orders/{id}/status/
```

**Request Body:**
```json
{
  "status": "shipped"
}
```

**Valid Statuses:** `pending`, `processing`, `shipped`, `delivered`, `cancelled`

**Access Control:**
- **Store Owner**: Can update any order in their store
- **Staff**: Can update assigned orders only
- **Customer**: Cannot update order status

---

## 🔐 Authentication

All authenticated endpoints require the JWT token in the header:

```http
Authorization: JWT <access_token>
```

### JWT Token Claims

The JWT token includes custom claims:

```json
{
  "user_id": 5,
  "tenant_id": 2,
  "role": "staff",
  "email": "user@store.com",
  "exp": 1234567890
}
```

### Token Refresh

To refresh an expired access token:

```http
POST /api/token/refresh/
```

**Request Body:**
```json
{
  "refresh": "your-refresh-token"
}
```

---

## 🏗️ Architecture & Implementation

### Multi-Tenancy Implementation

The platform implements **shared database with tenant discrimination** approach:

1. **Tenant Model**: Central table storing vendor information (store name, domain, subdomain)

2. **Foreign Key Association**: All core models (Product, Order, Customer) include a `tenant` foreign key

3. **Query-Level Filtering**: Every database query automatically filters by the authenticated user's tenant:
   ```python
   products = Product.objects.filter(tenant=request.user.tenant)
   ```

4. **Data Isolation**: Users can only access data belonging to their tenant, enforced at the view level

5. **Tenant Context in JWT**: JWT tokens include `tenant_id` claim for client-side tenant context

**Benefits:**
- Complete data isolation between vendors
- Single codebase serves multiple stores
- Cost-effective infrastructure sharing
- Easy to scale and add new tenants

### Role-Based Access Control (RBAC)

The system implements a comprehensive RBAC system with three layers:

#### 1. **Role Model**
Defines user roles: `store_owner`, `staff`, `customer`

#### 2. **Permission Model**
Granular permission control with three dimensions:
- **Role**: Which user type
- **MenuPage**: Which resource/feature (Products, Orders, etc.)
- **Action**: What operation (view, create, edit, delete)

Example:
```python
Permission(
    role="staff",
    menu_page="Products",
    action="edit",
    allowed=True
)
```

#### 3. **View-Level Enforcement**

Access control implemented in views:

```python
# Store owners see all products
if role_name == 'store_owner':
    products = Product.objects.filter(tenant=request.user.tenant)

# Staff see only assigned products
elif role_name == 'staff':
    products = Product.objects.filter(
        tenant=request.user.tenant,
        assigned_staff=request.user
    )

# Customers see only active products
elif role_name == 'customer':
    products = Product.objects.filter(
        tenant=request.user.tenant,
        is_active=True
    )
```

#### Access Control Matrix

| Resource | Store Owner | Staff | Customer |
|----------|-------------|-------|----------|
| **View Products** | All in store | Assigned only | Active only |
| **Create Products** | ✅ | ✅ | ❌ |
| **Edit Products** | ✅ | Assigned only | ❌ |
| **Delete Products** | ✅ | ❌ | ❌ |
| **View Orders** | All in store | Assigned only | Own only |
| **Create Orders** | ❌ | ❌ | ✅ |
| **Update Order Status** | ✅ | ✅ | ❌ |
| **View Customers** | All in store | All in store | Self only |
| **Manage Tenants** | Own tenant | ❌ | ❌ |

### Key Security Features

1. **Tenant Isolation**: Every query filtered by tenant to prevent cross-tenant access
2. **JWT Authentication**: Stateless token-based auth with tenant and role claims
3. **Permission Validation**: Role-based checks on every endpoint
4. **Password Validation**: Django's built-in validators ensure strong passwords
5. **CORS Protection**: Configurable allowed origins
6. **Input Validation**: DRF serializers validate all input data

---

## 📊 Database Schema

### Core Models

- **Tenant**: Store information and configuration
- **User**: Custom user model with email authentication
- **Role**: User role definitions
- **Permission**: Granular access control rules
- **Product**: Product catalog with tenant association
- **Customer**: Customer profiles with shipping information
- **Order**: Order management with status tracking
- **OrderItem**: Line items for orders

### Entity Relationships

```
Tenant (1) ─── (N) User
Tenant (1) ─── (N) Product
Tenant (1) ─── (N) Customer
Tenant (1) ─── (N) Order

User (1) ─── (1) Customer
User (N) ─── (N) Product (assigned_staff)
User (1) ─── (N) Order (assigned_staff)

Role (1) ─── (N) User
Role (1) ─── (N) Permission

Order (1) ─── (N) OrderItem
Product (1) ─── (N) OrderItem
```

---

## 🧪 Testing

### Run Tests

```bash
python manage.py test
```

### Test Coverage

```bash
pip install coverage
coverage run --source='.' manage.py test
coverage report
```

---

## 📦 Project Structure

```
E-commerce/
├── account/
│   ├── migrations/
│   ├── __init__.py
│   ├── models.py          # Database models
│   ├── serializers.py     # DRF serializers
│   ├── views.py           # API views
│   ├── urls.py            # URL routing
│   └── admin.py           # Admin interface
├── ecommerce/
│   ├── __init__.py
│   ├── settings.py        # Project settings
│   ├── urls.py            # Main URL configuration
│   ├── wsgi.py
│   └── asgi.py
├── .env                   # Environment variables
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

---

## 🚀 Deployment

### Production Checklist

1. **Update Environment Variables:**
   ```env
   DEBUG=False
   SECRET_KEY=<generate-new-secret-key>
   ALLOWED_HOSTS=yourdomain.com
   ```

2. **Configure Database:**
   - Use production PostgreSQL instance
   - Set strong database credentials

3. **Static Files:**
   ```bash
   python manage.py collectstatic
   ```

4. **Security Settings:**
   - Enable HTTPS
   - Configure CORS allowed origins
   - Set secure cookie flags

5. **Run Migrations:**
   ```bash
   python manage.py migrate
   ```

### Deployment Options

- **AWS EC2** with Gunicorn + Nginx
- **Heroku** (with PostgreSQL add-on)
- **Docker** containerization
- **DigitalOcean** App Platform

---

## 🐛 Troubleshooting

### Common Issues

**1. Database Connection Error**
```
Solution: Verify PostgreSQL is running and credentials in .env are correct
```

**2. JWT Token Invalid**
```
Solution: Ensure token is included in header as: Authorization: JWT <token>
```

**3. Permission Denied**
```
Solution: Check user role and tenant association
```

**4. Migration Errors**
```bash
# Reset migrations (development only)
python manage.py migrate --fake account zero
python manage.py migrate account
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License.

---

## 👥 Authors

- **Your Name** - *Initial work*

---

## 🙏 Acknowledgments

- Django & Django REST Framework documentation
- JWT authentication with SimpleJWT
- Multi-tenancy design patterns

---

## 📧 Support

For issues and questions:
- Create an issue on GitHub
- Email: support@yourdomain.com

---

**Happy Coding! 🎉**