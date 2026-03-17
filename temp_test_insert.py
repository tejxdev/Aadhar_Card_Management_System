from db_config import get_connection

conn = get_connection()
cur = conn.cursor()
try:
    cur.execute(
        "INSERT INTO users (name,dob,gender,address,phone,aadhaar_number,photo_path,fingerprint_path) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        ('Test User', '2000-01-01', 'Male', 'Test', '1234567890', '999999999999', 'uploads/test.jpg', 'uploads/testfp.jpg')
    )
    conn.commit()
    print('inserted', cur.lastrowid)
    cur.execute('SELECT id, photo_path, fingerprint_path FROM users WHERE id=%s', (cur.lastrowid,))
    print(cur.fetchone())
except Exception as e:
    print('error', e)
finally:
    conn.close()
