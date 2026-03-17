# Database Configuration Options

## Current Setup

```
Your Aadhaar Card Management System
│
├─ Local Development (SQLite)
│  └─ python app.py
│     ├─ Automatically uses SQLite
│     ├─ Data stored in aadhaar.db
│     └─ Perfect for testing
│
└─ Render Deployment Options
   │
   ├─ Option 1: MySQL (RECOMMENDED) ✅
   │  ├─ Render के Free MySQL database
   │  ├─ Data permanent रहता है
   │  ├─ Production-ready
   │  └─ Best for long-term use
   │
   ├─ Option 2: PostgreSQL (Complex)
   │  ├─ Extra dependencies (psycopg2)
   │  ├─ Can have import errors
   │  └─ Not recommended for now
   │
   └─ Option 3: SQLite (NOT RECOMMENDED) ❌
      ├─ Data ephemeral है
      ├─ Restart पर loss हो जाता है
      └─ Testing के लिए ही ठीक है
```

## How Your App Chooses Database

```
┌─────────────────────────────────────┐
│  App starts (Flask initialization)  │
└────────────┬────────────────────────┘
             │
    ┌────────▼────────┐
    │ DATABASE_URL    │
    │ exists?         │
    └────────┬────────┘
        ┌────┴──────┐
        │ नहीं      │ हाँ (Postgres)
        │            │
        ▼            ▼
    ┌────────────┐  PostgreSQL connect
    │ MYSQL_*   │  (requires psycopg2)
    │ variables │
    │ exist?    │
    └────┬─────┘
    ┌────┴──────┐
    │ नहीं      │ हाँ
    │            │
    ▼            ▼
  SQLite    MySQL connect
(Local)     (Render)
```

## Data Persistence Comparison

| Feature | SQLite (Local) | MySQL (Render) |
|---------|---|---|
| Data Persistence | ✅ Permanent | ✅ Permanent |
| Production Ready | ❌ No | ✅ Yes |
| Backup Easy | ❌ File-based | ✅ Database tools |
| Performance | ✅ Good (small) | ✅ Better (scalable) |
| Free on Render | ✅ Yes | ✅ Yes (free tier) |
| Setup Complexity | ✅ Zero | ⚠️ Low |
| Restore from Backup | ⚠️ Manual | ✅ Easy |

## Environment Variables Setup

### Option 1: Render with MySQL (Recommended)

```bash
# In Render Environment Variables
MYSQL_HOST=internal-server-address.render.com
MYSQL_USER=admin
MYSQL_PASSWORD=secure_password
MYSQL_DATABASE=aadhaar_db
FLASK_SECRET_KEY=your_secret_key
```

### Option 2: Local Development (Default)

```bash
# Nothing to set! App auto-uses SQLite
# Just run: python app.py
```

## Quick Reference: Which Option to Choose?

### 🎯 For Testing/Development
```bash
# Local पर SQLite use करें
python app.py
# No configuration needed
```

### 🚀 For Production on Render
```bash
# MySQL setup करें और ये variables set करें:
MYSQL_HOST=...
MYSQL_USER=...
MYSQL_PASSWORD=...
MYSQL_DATABASE=aadhaar_db
```

### 📚 For Learning
```bash
# SQLite से शुरु करें
# फिर MySQL setup करके production ready बनाएं
```

## Testing Connection

### Check if MySQL is Connected
```python
# Python में:
from db_config import get_db_type, get_connection

db_type = get_db_type()
print(f"Using: {db_type}")  # Should print: 'mysql' on Render

# Try making a connection
conn = get_connection()
print("✅ Connected!")
conn.close()
```

### Check Logs on Render
```
[DB] Tables initialized successfully using mysql
```
या
```
[DB] Tables initialized successfully using sqlite
```

---

**Your Setup is Flexible:** Local पर SQLite, Render पर MySQL - दोनों seamlessly काम करेंगे!
