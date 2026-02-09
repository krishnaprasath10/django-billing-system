# Billing System – Django Mini Project

## Overview

This project is a simple web-based billing system built using Django. It is designed for small shops to handle daily billing operations such as creating invoices, managing product stock, calculating item-wise tax, handling cash payments, and storing customer purchase history.

The project focuses on clean **Model–View separation**, readable and maintainable code, proper **try/except error handling**, and a production-style backend structure without heavy UI styling.

---

## Features

### Product Management
- Maintain a product catalog with:
  - `name`
  - `product_id` (string, unique)
  - `available_stocks`
  - `unit_price`
  - `tax_percentage`
- Products can be created and updated using the Django Admin panel.

---

### Billing Page (Page 1)

**Form Inputs**
- Customer email
- Dynamic product rows:
  - Product ID
  - Quantity
- Cash denominations available in the shop:
  - 500, 50, 20, 10, 5, 2, 1
- Cash paid by the customer

**On clicking “Generate Bill”**
- Validates all inputs with clear error messages
- Ensures:
  - Product ID exists
  - Quantity is valid
  - Sufficient stock is available
- Calculates:
  - Purchase price per item
  - Item-wise tax
  - Total price per item (with tax)
  - Total price without tax
  - Total tax
  - Net price
  - Rounded-down net price
- Ensures `cash_paid >= rounded_net_price`
- Computes balance and denomination breakdown using a greedy algorithm
- Saves:
  - Purchase
  - Purchase items
  - Balance denomination details
- Sends invoice email (console backend for development)
- Email failures are logged and do not interrupt billing

---

### Billing Details Page (Page 2)

Displays:
- Customer email
- Item-wise details:
  - Product ID
  - Unit price
  - Quantity
  - Purchase price
  - Tax %
  - Tax amount
  - Total price (with tax)

**Summary Section**
- Total price without tax
- Total tax
- Net price
- Rounded-down net price
- Cash paid
- Balance to return

**Balance Denomination**
- Shows number of notes/coins returned for each denomination

---

### Previous Purchases
- List all purchases
- Optional filtering by customer email
- Each purchase shows:
  - Full invoice details
  - Item breakdown
  - Tax and balance denomination details
- Acts as a simple customer purchase history

---

## Technology Stack
- Python 3.x
- Django 5.x
- SQLite (default, can be changed to MySQL/PostgreSQL)
- HTML templates
- Minimal JavaScript (dynamic product rows)

---

## Installation

### 1. Clone the Repository
```bash
git clone <your-git-url> billing-system

2. Create and Activate Virtual Environment
python -m venv venv
venv\Scripts\activate

3. Install Dependencies
pip install -r requirements.txt

4. Apply Migrations
python manage.py makemigrations
python manage.py migrate

5. Create Superuser
python manage.py createsuperuser

6. Run Development Server
python manage.py runserver


Open:

http://127.0.0.1:8000/



Usage
1. Add Products

Go to:
http://127.0.0.1:8000/admin/


Login using superuser credentials
Add products with:
product_id (e.g., P001, 1001)
name
available_stocks
unit_price
tax_percentage


2. Generate a Bill
Open billing page:
http://127.0.0.1:8000/


Enter:
Customer email
Product ID and quantity
Available denomination counts
Cash paid
Click Generate Bill
If valid
Bill is created
Stock is updated
Invoice is displayed
Email is printed in console
If invalid
Clear error message is shown
Form is redisplayed


3. View Previous Purchases

Visit:
http://127.0.0.1:8000/purchases/

Filter by customer email (optional)
Click any purchase to view full invoice details