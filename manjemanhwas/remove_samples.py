import os
import sys

# Ensure project root is on sys.path (manage.py lives in the same folder as this script)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'manjemanhwas.settings')
import django
django.setup()

from manje.models import Series
from django.contrib.auth import get_user_model

# Delete series with 'Sample' in the title
qs = Series.objects.filter(title__icontains='Sample')
print('Found sample series:', list(qs.values_list('id', 'title')))
if qs.exists():
    qs.delete()
    print('Sample series deleted.')
else:
    print('No sample series found.')

# Delete user 'aran' if present
User = get_user_model()
users = User.objects.filter(username='aran')
print('Found users:', list(users.values_list('id', 'username')))
if users.exists():
    users.delete()
    print("User 'aran' deleted.")
else:
    print("No user 'aran' found.")

print('Cleanup complete.')
