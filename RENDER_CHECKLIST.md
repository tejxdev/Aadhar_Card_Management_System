# Render Deployment Checklist

## ✅ Code Changes (Already Done)
- [x] Fixed psycopg2 import error
- [x] Updated database configuration
- [x] Removed psycopg2-binary from requirements.txt
- [x] Added proper error handling

## 📋 Before Pushing to Render

### 1. Commit Changes
```bash
git add .
git commit -m "Fix Render deployment - psycopg2 error fix and MySQL support"
git push
```

### 2. Choose Database Option

#### Option A: Use MySQL (Recommended for Persistent Data)
- Render पर फ्री MySQL database मिलता है
- Data permanent रहता है
- Production के लिए safe है

#### Option B: Use SQLite (Development Only)
- Local testing के लिए
- Data restart पर loss हो जाता है
- Render पर use न करें

## 🚀 If Using MySQL Setup on Render

### Step 1: Create MySQL Database
1. Go to: https://dashboard.render.com
2. Click **+ New** button
3. Select **MySQL**
4. Fill details:
   - Name: `aadhaar-mysql-db`
   - Database: `aadhaar_db`
   - Region: Your nearest location
5. Click **Create**

### Step 2: Get Connection Details
From MySQL dashboard:
- Copy **Internal Server Address**
- Copy **Username**
- Copy **Password**

### Step 3: Update Web Service
In your Flask web service on Render:
1. Go to **Settings**
2. Find **Environment Variables**
3. Add these:

| Key | Value |
|-----|-------|
| MYSQL_HOST | `<internal-server-address>` |
| MYSQL_USER | `<username>` |
| MYSQL_PASSWORD | `<password>` |
| MYSQL_DATABASE | `aadhaar_db` |
| FLASK_SECRET_KEY | `MyStrongSecret@12345` |

4. Click **Save**

### Step 4: Manual Trigger Redeploy
1. Go to your Web Service
2. Click **Manual Deploy** or do `git push` again
3. Wait for deployment to complete
4. Check **Logs** for any errors

## ✅ After Deployment

### Test Your App
1. Open your Render URL (e.g., https://aadhaar.onrender.com)
2. Login with:
   - Username: `admin`
   - Password: `admin123`
3. Try to add a user
4. Refresh page - user should still be there (if MySQL is connected)

### Verify Database Connection
Check logs:
- Should see: `[DB] Tables initialized successfully using mysql`
- If error, check MySQL variables are correct

## 🔒 Security Checklist

Before going live:
- [ ] Change admin password from `admin123`
- [ ] Update FLASK_SECRET_KEY to strong random string
- [ ] Update MySQL password
- [ ] Use HTTPS only (Render provides this)
- [ ] Set up database backups

## 📱 Domain Configuration

To add custom domain:
1. In Render settings, add your domain
2. Update DNS records as shown
3. SSL certificate auto-configured

## 🆘 Troubleshooting

### Error: Cannot connect to database
- [ ] Verify MYSQL_* variables are set correctly
- [ ] Check MySQL database is still active
- [ ] Verify credentials

### Error: Still shows 0 records
- [ ] Check logs for database errors
- [ ] Verify MYSQL_HOST uses Internal Server Address (not external)

### App runs but no database
- [ ] If MYSQL variables not set, app uses SQLite (ephemeral)
- [ ] Set MYSQL_* variables to fix

---

Everything is ready! Just set up MySQL on Render and you're good to go.
