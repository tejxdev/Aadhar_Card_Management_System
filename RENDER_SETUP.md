# Render पर Deploy करने के लिए Guide

## समस्या
Local पर SQLite में data save हो रहा है, लेकिन Render पर ephemeral filesystem होने के कारण data persist नहीं हो रहा है।

## समाधान
Render पर secure और persistent database के लिए MySQL को configure करना होगा।

### Step 1: Render पर MySQL Database बनाएं
1. Render Dashboard में जाएं (https://dashboard.render.com)
2. **New +** बटन दबाएं
3. **MySQL** select करें
4. Information भरें:
   - **Name**: `aadhaar-mysql-db` (या कोई नाम)
   - **Database Name**: `aadhaar_db`
   - **Username**: `admin` (या custom)
   - **Region**: अपने nearest location select करें
   - **Plan**: Free tier select करें
5. **Create Database** दबाएं

### Step 2: Database Connection Details प्राप्त करें
Database create होने के बाद, आपको मिलेंगे:
- **Host** (Internal Server Address)
- **Port** (आमतौर पर 3306)
- **Database**
- **Username**
- **Password**

इन सभी को copy करके रखें।

### Step 3: Web Service को MySQL से Connect करें

अपने Web Service (Render में जहाँ Flask app deploy है) में जाएं:

1. **Settings** tab खोलें
2. **Environment Variables** section में जाएं
3. ये variables add करें (Database details से values लेकर):

```
MYSQL_HOST=<internal_server_address>
MYSQL_USER=<username>
MYSQL_PASSWORD=<password>
MYSQL_DATABASE=aadhaar_db
FLASK_SECRET_KEY=your-secret-key-here-make-it-strong
```

**उदाहरण:**
```
MYSQL_HOST=mysql-abc123.oregon-postgres.render.com
MYSQL_USER=admin
MYSQL_PASSWORD=abc123xyz456
MYSQL_DATABASE=aadhaar_db
FLASK_SECRET_KEY=MySecureSecret@123
```

### Step 4: Deploy करें
1. Environment variables सेट करने के बाद, web service को redeploy करें
2. **Logs** देखें कि कोई error तो नहीं है

### Step 5: App Access करें
- Render आपका public URL दिखाएगा (जैसे: `https://aadhaar-card-system.onrender.com`)
- उस पर जाएं
- Admin login करें:
  - Username: `admin`
  - Password: `admin123`

अब आप users add कर सकते हैं और data persistent रहेगा!

## Local Development

Local पर development के लिए, app automatically SQLite use करेगा। कोई extra setup की जरूरत नहीं।

## Security Notes

Production के लिए:
1. Admin credentials (`admin123`) को change करें
2. `FLASK_SECRET_KEY` को strong, random key से replace करें
3. MySQL password को strong बनाएं
4. Database backups लें regularly

## Troubleshooting

### Error: "Connection refused"
- Database URL और credentials check करें
- Make sure web service और database same region में हैं

### Error: "Access denied for user"
- Username और password correct हैं check करें
- Database user को proper permissions दें

### Data still not persisting
- Environment variables properly set हैं check करें
- Logs में errors देखें
