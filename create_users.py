import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User

# Create admin user
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser(username='admin', email='admin@example.com', password='admin123')
    print("✅ Created admin user")
    print("   Username: admin")
    print("   Password: admin123")
else:
    print("ℹ️  Admin user already exists")

# Create test user
if not User.objects.filter(username='test').exists():
    User.objects.create_user(username='test', email='test@example.com', password='test123')
    print("✅ Created test user")
    print("   Username: test")
    print("   Password: test123")
else:
    print("ℹ️  Test user already exists")

# List all users
print("\n📋 All Users:")
for user in User.objects.all():
    print(f"   - {user.username} (staff: {user.is_staff})")
