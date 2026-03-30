# Quick Start Guide

## 5-Minute Setup

### Step 1: Activate Virtual Environment

```bash
cd theft_detection_system
venv\Scripts\activate
```

### Step 2: Install Dependencies (if not already done)

```bash
pip install django opencv-python ultralytics pillow
```

### Step 3: Run Migrations

```bash
python manage.py migrate
```

### Step 4: Create Admin User

```bash
python manage.py createsuperuser
# Enter username: admin
# Enter password: (choose strong password)
```

### Step 5: Start Server

```bash
python manage.py runserver
```

### Step 6: Access Application

- Desktop: http://127.0.0.1:8000
- Login: use your superuser credentials
- Admin Panel: http://127.0.0.1:8000/admin

## First Steps After Login

### 1. Add Products

1. **Login** with superuser account
2. **Go to Products** → Click "Add New Product"
3. **Fill in:**
   - Name: "Test Product"
   - Barcode: "123456789"
   - Price: "100"
   - Stock: "50"
4. **Save and repeat** for multiple products

### 2. Test Billing

1. Click **Billing** in navbar
2. Scan/enter barcode: `123456789`
3. Click "Add Product"
4. Click "Checkout & Complete Sale"
5. Check if stock reduced in Products page

### 3. Test Monitoring

1. Click **Monitoring** in navbar
2. **If camera available:**
   - You should see live video feed
   - Blue/Yellow/Orange zones overlay
   - System detects persons
3. **Manual Alert:**
   - Click "Trigger Manual Alert"
   - Image saved and alert logged
4. Click **View All Alerts** to see history

### 4. Check Admin Panel

1. Go to `/admin/`
2. Login again
3. View all Products, Sales, and Alerts
4. Edit/delete records directly

## Troubleshooting

### Port Already in Use

```bash
# Use different port
python manage.py runserver 8001
# Then access http://127.0.0.1:8001
```

### Camera Not Working

- Ensure camera is not in use by other apps
- Try: `python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera OK' if cap.isOpened() else 'Camera ERROR')"`

### Database Issues

```bash
# Reset database completely
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

### Import Errors

```bash
# Update packages
pip install --upgrade django opencv-python ultralytics
```

## File Locations & Paths

```
Media Files (Evidence):
→ media/alerts/              # Auto & manual alert images
→ media/captures/            # Screenshot captures

Database:
→ db.sqlite3                 # SQLite database file

Model:
→ yolo11n.pt               # YOLO weights (auto-download if missing)

Logs:
→ Check console output during operation
```

## Common Test Scenarios

### Scenario 1: Basic Billing

1. Product in inventory ✓
2. Add via barcode ✓
3. Checkout reduces stock ✓
4. Sale recorded ✓

### Scenario 2: Manual Alert

1. Monitoring page loads ✓
2. Trigger Alert button works ✓
3. Image saved in media/alerts ✓
4. Alert appears in Alert List ✓
5. Mark as Resolved ✓

### Scenario 3: Live Detection (Camera Required)

1. Monitoring page shows live feed ✓
2. System detects persons ✓
3. Zones overlay correctly ✓
4. Person tracking with ID ✓

## Next: Production Deployment

When ready for production (not now):

1. Set DEBUG=False in settings.py
2. Use PostgreSQL instead of SQLite
3. Configure proper ALLOWED_HOSTS
4. Enable HTTPS/SSL
5. Use environment variables for secrets
6. Deploy on AWS/Azure/Heroku
7. Monitor with logging tools

## Support

For issues:

1. Check terminal output for error messages
2. Read full README.md
3. Verify Django version: `python -m django --version`
4. Verify YOLO: `python -c "from ultralytics import YOLO; print('YOLO OK')"`
5. Check camera: `python -c "import cv2; print(cv2.__version__)"`

---

**Happy Testing!** 🚀
