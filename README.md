# 🎨 Art Gallery Management Telegram Bot

A Telegram bot for managing an Art Gallery system using Python and PostgreSQL.

This bot allows an administrator to manage artists, artworks, clients, and sales directly through Telegram with authentication and database integration.

---

## 🚀 Features

- 🔐 Admin Login System (Session-based authentication)
- 👩‍🎨 Add & View Artists
- 🖼 Add & View Artworks
- 👥 Add & View Clients
- 💰 Register Artwork Sales
- 📊 View Sold Artworks
- 🔄 Automatic Artwork Status Update (available → sold)
- 🗄 PostgreSQL Database Integration
- 🧠 Business Logic Validation (no duplicate sales, existence checks)

---

## 🛠 Technologies Used

- Python 3.x
- pyTelegramBotAPI (telebot)
- PostgreSQL
- psycopg2
- Environment Variables (.env)
---

## 📦 Installation

### 1️⃣ Clone Repository

▶️ Running the Bot
python app.py
If successful, you should see:

Art Gallery Bot Running...
## 🗂 Database Structure
### The bot automatically creates the following tables:

### Artists
- id (Primary Key)

- name

- bio

- created_at

### Artworks
- id (Primary Key)

- title

- artist_id (Foreign Key → artists.id)

- price

- status (default: 'available')

- created_at

### Clients
- id (Primary Key)

- full_name

- phone

- email

- created_at

### Sales
- id (Primary Key)

- artwork_id (Foreign Key → artworks.id)

- client_id (Foreign Key → clients.id)

- sale_date

## 🧠 Business Logic Rules
- An artwork must exist before it can be sold.

- A client must exist before registering a sale.

- An artwork cannot be sold twice.

- Artwork status automatically changes to sold after sale.

- Foreign keys enforce relational integrity.

## 📋 Bot Menu Options
- ورود

- نمایش آثار

- افزودن اثر

- نمایش هنرمندان

- افزودن هنرمند

- نمایش مشتریان

- افزودن مشتری

- ثبت فروش

- آثار فروخته شده

- خروج

## ⚙️ System Flow
- User starts bot

- Logs in using ADMIN_USERNAME=admin and ADMIN_PASSWORD=1234

- Session stored in memory

- Admin can perform CRUD-like operations

- Sales update artwork status automatically

- Logout removes access

### 📌 Important Notes
#### Sessions are stored in memory (not persistent).

#### If the bot restarts, login sessions are cleared.

#### Designed for educational and academic purposes.

## 👨‍💻 Project Type
### University Database Project
### Focus: Relational Modeling + Business Logic + Telegram Interface

