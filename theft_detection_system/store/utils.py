"""
Utility functions and constants for AI Theft Detection System.

This module contains:
- Detection zone definitions
- Media path helpers
- Detection logic utilities
- Visualization and state management utilities
"""

import os
from django.conf import settings
from django.utils.timezone import now

# ============================================================================
# COLOR CONSTANTS (BGR format for OpenCV)
# ============================================================================
COLORS = {
    'blue': (255, 0, 0),
    'green': (0, 255, 0),
    'red': (0, 0, 255),
    'yellow': (0, 255, 255),
    'orange': (0, 165, 255),
    'gray': (100, 100, 100),
}

# ============================================================================
# DETECTION ZONES - Define store layout for theft detection
# ============================================================================
# Format: (x, y, width, height)
DETECTION_ZONES = {
    'shelf': {
        'coords': (80, 120, 220, 250),
        'color': COLORS['blue'],
        'label': 'Shelf Zone',
        'frame_threshold': 8,       # Frames needed to count as suspicion
    },
    'billing': {
        'coords': (320, 120, 180, 200),
        'color': COLORS['yellow'],
        'label': 'Billing Zone',
        'frame_threshold': 0,
    },
    'exit': {
        'coords': (580, 100, 160, 260),
        'color': COLORS['orange'],
        'label': 'Exit Zone',
        'frame_threshold': 5,
    }
}

# Suspicious behavior thresholds
THEFT_DETECTION_THRESHOLDS = {
    'shelf_frames_min': 8,      # Min frames in shelf zone
    'billing_frames_max': 0,    # Max frames (0 = must not visit)
    'exit_frames_min': 5,       # Min frames at exit
}

# YOLO model configuration
YOLO_CONFIG = {
    'model_name': 'yolo11n.pt',
    'confidence_threshold': 0.4,
    'tracker': 'botsort.yaml',
    'target_class': 'person',
    'frame_resize': (800, 500),
}

# ============================================================================
# UI MESSAGE CONSTANTS
# ============================================================================
MESSAGES = {
    'alert_active': 'AUTO ALERT: Possible unpaid theft detected',
    'monitoring_active': 'Automatic Theft Monitoring Active',
    'people_tracked': 'People tracked: {}',
}


# ============================================================================
# MEDIA PATH HELPERS
# ============================================================================

def get_or_create_media_folder(folder_name):
    """
    Create media subfolder if it doesn't exist.

    Args:
        folder_name: Name of folder inside media/ (e.g., 'alerts', 'captures')

    Returns:
        str: Absolute path to the folder
    """
    folder_path = os.path.join(settings.BASE_DIR, 'media', folder_name)
    os.makedirs(folder_path, exist_ok=True)
    return folder_path


def generate_image_filename(prefix, extension='jpg'):
    """
    Generate timestamped image filename.

    Args:
        prefix: Filename prefix (e.g., 'alert', 'capture')
        extension: File extension without dot (default: 'jpg')

    Returns:
        str: Filename like 'alert_20260324_143025_123456.jpg'
    """
    timestamp = now().strftime('%Y%m%d_%H%M%S_%f')
    return f'{prefix}_{timestamp}.{extension}'


def save_image(frame, folder_name, filename):
    """
    Save OpenCV frame to media folder.

    Args:
        frame: OpenCV image frame
        folder_name: Subfolder in media/ (e.g., 'alerts')
        filename: Desired filename

    Returns:
        tuple: (success: bool, relative_path: str)
    """
    import cv2

    try:
        folder_path = get_or_create_media_folder(folder_name)
        full_path = os.path.join(folder_path, filename)
        cv2.imwrite(full_path, frame)
        relative_path = f'media/{folder_name}/{filename}'
        return True, relative_path
    except Exception as e:
        print(f"Error saving image: {e}")
        return False, ''


# ============================================================================
# DETECTION STATE MANAGEMENT
# ============================================================================

def initialize_person_state():
    """Create empty person tracking state."""
    return {
        'shelf_frames': 0,
        'billing_frames': 0,
        'exit_frames': 0,
        'alerted': False,
    }


def update_frame_counter(current_value, is_in_zone, max_value=None):
    """
    Update frame counter for a person in zone.

    Args:
        current_value: Current counter value
        is_in_zone: Whether person is currently in zone
        max_value: Optional max value to decrement to

    Returns:
        int: Updated counter value
    """
    if is_in_zone:
        return current_value + 1
    else:
        new_value = current_value - 1
        return max(new_value, max_value if max_value is not None else 0)


def point_in_zone(point_x, point_y, zone_coords):
    """
    Check if point is inside zone rectangle.

    Args:
        point_x: Point X coordinate
        point_y: Point Y coordinate
        zone_coords: Zone (x, y, width, height)

    Returns:
        bool: True if point is inside zone
    """
    zx, zy, zw, zh = zone_coords
    return zx <= point_x <= zx + zw and zy <= point_y <= zy + zh


def is_suspicious_behavior(state):
    """
    Detect if person's behavior is suspicious.

    Suspicious: In shelf zone long enough + never visited billing + left store

    Args:
        state: Person tracking state dict

    Returns:
        bool: True if behavior is suspicious
    """
    thresholds = THEFT_DETECTION_THRESHOLDS
    return (
        state['shelf_frames'] >= thresholds['shelf_frames_min'] and
        state['billing_frames'] <= thresholds['billing_frames_max'] and
        state['exit_frames'] >= thresholds['exit_frames_min']
    )


# ============================================================================
# BILLING/POS HELPER FUNCTIONS
# ============================================================================

def calculate_cart_totals(cart):
    """
    Calculate cart items details and total amount.

    Args:
        cart: Cart dictionary from session

    Returns:
        tuple: (cart_items list, total Decimal)
    """
    from decimal import Decimal

    cart_items = []
    total = Decimal('0.00')

    for product_id, item in cart.items():
        price = Decimal(item['price'])
        quantity = item['quantity']
        subtotal = price * quantity
        total += subtotal

        cart_items.append({
            'product_id': product_id,
            'name': item['name'],
            'barcode': item['barcode'],
            'price': price,
            'quantity': quantity,
            'subtotal': subtotal,
        })

    return cart_items, total


def add_to_session_cart(cart, product, request):
    """
    Add product to session cart.

    Args:
        cart: Current cart dict from session
        product: Product model instance
        request: Django request object

    Returns:
        dict: Updated cart
    """
    if str(product.id) in cart:
        cart[str(product.id)]['quantity'] += 1
    else:
        cart[str(product.id)] = {
            'name': product.name,
            'price': str(product.price),
            'quantity': 1,
            'barcode': product.barcode,
        }

    return cart
