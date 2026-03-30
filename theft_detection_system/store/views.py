"""
Store views for AI-Based Theft Detection System.

Features:
- Live video monitoring with YOLO person detection
- 3-zone theft detection (Shelf -> Billing -> Exit)
- Real-time alert generation for suspicious behavior
- Product inventory and billing/POS system
- Alert management and resolution tracking
"""

import os
from decimal import Decimal

import cv2
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import StreamingHttpResponse
from django.shortcuts import redirect, render
from ultralytics import YOLO

from .models import Product, Sale, SaleItem, TheftAlert
from .utils import (
    COLORS,
    DETECTION_ZONES,
    MESSAGES,
    THEFT_DETECTION_THRESHOLDS,
    YOLO_CONFIG,
    add_to_session_cart,
    calculate_cart_totals,
    generate_image_filename,
    initialize_person_state,
    is_suspicious_behavior,
    point_in_zone,
    save_image,
    update_frame_counter,
)

# ============================================================================
# CONSTANTS
# ============================================================================

CAMERA_NOT_AVAILABLE_MSG = "Camera not available."
CAMERA_ERROR_MSG = "⚠ Failed to capture image. Check camera connection."
CART_EMPTY_MSG = "⚠ Cart is empty. Add products first."
PRODUCT_NOT_FOUND_MSG = "⚠ Product not found."
MANUAL_ALERT_MSG = "Manual theft alert triggered by admin"
MANUAL_ALERT_TITLE = "🚨 Manual Theft Alert Triggered!"
IMAGE_CAPTURE_SUCCESS_MSG = "✓ Image captured successfully."
IMAGE_CAPTURE_ERROR_MSG = "Failed to save image."
CHECKOUT_SUCCESS_MSG = "✓ Checkout complete! Sale #{} created. Total: ₨{}"
CHECKOUT_SECTION_ERROR_MSG = "Item not found in cart."

# ============================================================================
# GLOBAL STATE - Camera and YOLO model (initialized once on startup)
# ============================================================================

camera = None
yolo_model = None
person_states = {}


# ============================================================================
# CAMERA & YOLO INITIALIZATION
# ============================================================================

def initialize_camera():
    """
    Initialize camera capture object on first use.

    Returns:
        cv2.VideoCapture or None if initialization fails
    """
    global camera
    if camera is None:
        camera = cv2.VideoCapture(0)
    return camera


def initialize_yolo():
    """
    Initialize YOLO model for person detection on first use.

    Returns:
        YOLO model instance or None if initialization fails
    """
    global yolo_model
    if yolo_model is None:
        try:
            yolo_model = YOLO(YOLO_CONFIG['model_name'])
        except Exception as e:
            print(f"Error loading YOLO model: {e}")
            yolo_model = None
    return yolo_model


# ============================================================================
# VIDEO FRAME GENERATION & THEFT DETECTION
# ============================================================================

def draw_detection_zones(frame):
    """
    Draw visual zone rectangles on video frame.

    Areas marked:
    - Shelf (Blue): Product display area
    - Billing (Yellow): Checkout counter
    - Exit (Orange): Store exit

    Args:
        frame: OpenCV frame array

    Returns:
        OpenCV frame with zones drawn as rectangles
    """
    for zone_name, zone_info in DETECTION_ZONES.items():
        coords = zone_info['coords']
        color = zone_info['color']
        label = zone_info['label']

        zx, zy, zw, zh = coords
        cv2.rectangle(frame, (zx, zy), (zx + zw, zy + zh), color, 2)
        cv2.putText(
            frame, label, (zx, zy - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
        )

    return frame


def process_person_detection(frame, box, yolo_model):
    """
    Process single person detection and update tracking state.

    Checks:
    - Zone occupancy (shelf, billing, exit)
    - Frame counters for each zone
    - Suspicious behavior pattern

    Args:
        frame: OpenCV frame
        box: YOLO detection box object
        yolo_model: YOLO model instance

    Returns:
        tuple: (
            alert_triggered: bool,
            box_color: tuple,
            display_text: str,
            tracking_state: dict
        )
    """
    global person_states

    # Extract detection info
    cls_id = int(box.cls[0])
    label = yolo_model.names[cls_id]

    # Only process persons
    if label != str(YOLO_CONFIG['target_class']):
        return False, None, None, None

    # Validate tracking ID
    if box.id is None:
        return False, None, None, None

    track_id = int(box.id[0])
    conf = float(box.conf[0])
    x1, y1, x2, y2 = map(int, box.xyxy[0])
    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2

    # Initialize person state if new
    if track_id not in person_states:
        person_states[track_id] = initialize_person_state()

    state = person_states[track_id]

    # Check zone occupancy for all zones
    shelf_coords = DETECTION_ZONES['shelf']['coords']
    billing_coords = DETECTION_ZONES['billing']['coords']
    exit_coords = DETECTION_ZONES['exit']['coords']

    in_shelf = point_in_zone(center_x, center_y, shelf_coords)
    in_billing = point_in_zone(center_x, center_y, billing_coords)
    in_exit = point_in_zone(center_x, center_y, exit_coords)

    # Update frame counters
    state['shelf_frames'] = update_frame_counter(state['shelf_frames'], in_shelf)
    state['billing_frames'] = update_frame_counter(
        state['billing_frames'], in_billing
    )
    state['exit_frames'] = update_frame_counter(state['exit_frames'], in_exit)

    # Check for suspicious behavior
    alert_triggered = False
    if is_suspicious_behavior(state) and not state['alerted']:
        alert_triggered = True
        state['alerted'] = True

    # Choose display color and text
    if alert_triggered:
        box_color = COLORS['red']
        text = f"ID {track_id} SUSPICIOUS ALERT!"
    else:
        box_color = COLORS['green']
        text = f"ID {track_id} ({conf:.2f})"

    return alert_triggered, box_color, text, state


def create_theft_alert(frame, track_id, state):
    """
    Create theft alert in database with evidence image.

    Args:
        frame: OpenCV frame to save as evidence
        track_id: Detected person tracking ID
        state: Person tracking state dictionary

    Returns:
        bool: True if alert created successfully
    """
    try:
        # Generate and save evidence image
        filename = generate_image_filename('theft_alert')
        success, image_path = save_image(frame, 'alerts', filename)

        if not success:
            return False

        # Create alert record
        alert_msg = (
            f"Suspicious activity detected! Person ID {track_id} "
            f"entered shelf zone without purchasing and exited store."
        )
        TheftAlert.objects.create(
            message=alert_msg,
            image=image_path
        )

        return True

    except Exception as e:
        print(f"Error creating theft alert: {e}")
        return False


def draw_person_tracking(frame, box, yolo_model, box_color, text, state, track_id):
    """
    Draw person bounding box and tracking information on frame.

    Displays:
    - Bounding box with color coding
    - Tracking ID and confidence
    - Zone frame counters

    Args:
        frame: OpenCV frame
        box: YOLO detection box
        yolo_model: YOLO model
        box_color: Box color (BGR tuple)
        text: Display text with ID and info
        state: Person tracking state
        track_id: Person's tracking ID

    Returns:
        OpenCV frame with annotations
    """
    x1, y1, x2, y2 = map(int, box.xyxy[0])
    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2

    # Draw bounding box
    cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)

    # Draw tracking box center
    cv2.circle(frame, (center_x, center_y), 5, box_color, -1)

    # Draw person ID and confidence
    cv2.putText(
        frame, text, (x1, y1 - 10),
        cv2.FONT_HERSHEY_SIMPLEX, 0.65, box_color, 2
    )

    # Draw zone frame counters
    debug_text = (
        f"S:{state['shelf_frames']} "
        f"B:{state['billing_frames']} "
        f"E:{state['exit_frames']}"
    )
    cv2.putText(
        frame, debug_text, (x1, y2 + 20),
        cv2.FONT_HERSHEY_SIMPLEX, 0.5, box_color, 2
    )

    return frame


def draw_system_status(frame, alert_triggered):
    """
    Draw system status and tracked people count on frame.

    Shows:
    - Monitoring status (active/alert)
    - Number of people currently tracked

    Args:
        frame: OpenCV frame
        alert_triggered: Whether alert was triggered this frame

    Returns:
        OpenCV frame with status drawn
    """
    # Status message and color
    if alert_triggered:
        status_msg = MESSAGES['alert_active']
        status_color = COLORS['red']
    else:
        status_msg = MESSAGES['monitoring_active']
        status_color = COLORS['green']

    cv2.putText(
        frame, status_msg, (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2
    )

    # Tracked people count
    people_count = len(person_states)
    people_msg = MESSAGES['people_tracked'].format(people_count)
    cv2.putText(
        frame, people_msg, (10, frame.shape[0] - 20),
        cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLORS['gray'], 2
    )

    return frame


def generate_frames():
    """
    Generate video frames with YOLO person detection and theft detection.

    Main loop:
    - Captures frames from camera
    - Runs YOLO detection with tracking
    - Updates person states and checks for suspicious behavior
    - Draws annotations and zones
    - Yields MJPEG frames

    Yields:
        bytes: MJPEG frame boundary and JPEG data
    """
    global person_states

    # Initialize services
    camera = initialize_camera()
    yolo_model = initialize_yolo()

    if camera is None or yolo_model is None:
        return

    while True:
        success, frame = camera.read()
        if not success:
            break

        # Resize frame for processing
        frame = cv2.resize(frame, YOLO_CONFIG['frame_resize'])

        # Draw detection zones
        frame = draw_detection_zones(frame)

        # Run YOLO detection with tracking
        results = yolo_model.track(
            frame,
            persist=True,
            conf=YOLO_CONFIG['confidence_threshold'],
            tracker=YOLO_CONFIG['tracker']
        )

        frame_alert_triggered = False

        # Process detections
        if results and results[0].boxes is not None:
            for box in results[0].boxes:
                alert, box_color, text, state = process_person_detection(
                    frame, box, yolo_model
                )

                if state is None:
                    continue

                track_id = int(box.id[0])

                # Create alert if suspicious behavior detected
                if alert:
                    frame_alert_triggered = True
                    create_theft_alert(frame, track_id, state)

                # Draw person annotations
                frame = draw_person_tracking(
                    frame, box, yolo_model, box_color, text, state, track_id
                )

        # Draw system status
        frame = draw_system_status(frame, frame_alert_triggered)

        # Encode and yield MJPEG frame
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n'
        )


# ============================================================================
# VIEW FUNCTIONS - Available to users
# ============================================================================

# --- Video Monitoring ---

@login_required
def camera_feed(request):
    """
    Stream live video feed as MJPEG.

    Returns:
        StreamingHttpResponse: MJPEG video stream
    """
    return StreamingHttpResponse(
        generate_frames(),
        content_type='multipart/x-mixed-replace; boundary=frame'
    )


@login_required
def monitoring_page(request):
    """
    Display live video monitoring page.

    Returns:
        HttpResponse: Rendered monitoring template
    """
    return render(request, 'store/monitoring.html')


@login_required
def capture_image(request):
    """
    Manually capture screenshot from live camera feed.

    POST: Captures current frame and saves to media folder

    Returns:
        HttpResponseRedirect: Redirect to monitoring page with message
    """
    camera = initialize_camera()

    if camera is None:
        messages.error(request, CAMERA_NOT_AVAILABLE_MSG)
        return redirect('monitoring')

    success, frame = camera.read()

    if not success:
        messages.error(request, CAMERA_ERROR_MSG)
    else:
        filename = generate_image_filename('capture')
        success, _ = save_image(frame, 'captures', filename)

        if success:
            messages.success(request, IMAGE_CAPTURE_SUCCESS_MSG)
        else:
            messages.error(request, IMAGE_CAPTURE_ERROR_MSG)

    return redirect('monitoring')


@login_required
def trigger_alert(request):
    """
    Manually trigger theft alert with evidence image.

    POST: Captures current frame and creates alert record

    Returns:
        HttpResponseRedirect: Redirect to monitoring page with message
    """
    camera = initialize_camera()
    image_path = ''

    if camera is None:
        messages.error(request, CAMERA_NOT_AVAILABLE_MSG)
        return redirect('monitoring')

    success, frame = camera.read()

    if success:
        filename = generate_image_filename('manual_alert')
        success, image_path = save_image(frame, 'alerts', filename)

    if success:
        try:
            TheftAlert.objects.create(
                message=MANUAL_ALERT_MSG,
                image=image_path
            )
            messages.error(request, MANUAL_ALERT_TITLE)
        except Exception as e:
            messages.error(request, f"Error creating alert: {str(e)}")
    else:
        messages.error(request, IMAGE_CAPTURE_ERROR_MSG)

    return redirect('monitoring')


# --- Product Management ---

@login_required
def product_list(request):
    """
    Display all products in inventory.

    Context:
        - products: All products ordered by newest first

    Returns:
        HttpResponse: Rendered product list template
    """
    products = Product.objects.all().order_by('-created_at')
    context = {'products': products}
    return render(request, 'store/product_list.html', context)


# --- Billing/POS System ---

@login_required
def billing_view(request):
    """
    Handle billing/POS system with barcode scanning.

    Features:
    - Add products to cart by barcode
    - View cart with item details and totals
    - Remove items from cart
    - Scan feedback via messages

    GET: Display cart with current items
    POST: Process barcode scan and add product

    Context:
        - cart_items: Items in shopping cart
        - total: Total cart value

    Returns:
        HttpResponse: Rendered billing template
    """
    cart = request.session.get('cart', {})

    if request.method == 'POST':
        barcode = request.POST.get('barcode', '').strip()

        if not barcode:
            messages.error(request, "Please scan or enter a barcode.")
            return redirect('billing')

        try:
            product = Product.objects.get(barcode=barcode)

            # Check stock availability
            if not product.is_in_stock():
                messages.error(
                    request,
                    f"Sorry, {product.name} is out of stock."
                )
            else:
                # Add to cart
                cart = add_to_session_cart(cart, product, request)
                request.session['cart'] = cart
                messages.success(request, f"✓ {product.name} added to bill.")

        except Product.DoesNotExist:
            messages.error(
                request,
                f"Barcode '{barcode}' not found in system."
            )

        return redirect('billing')

    # Calculate and display cart
    cart_items, total = calculate_cart_totals(cart)

    context = {
        'cart_items': cart_items,
        'total': total
    }
    return render(request, 'store/billing.html', context)


@login_required
def remove_from_cart(request, product_id):
    """
    Remove product from shopping cart.

    Args:
        product_id: ID of product to remove

    Returns:
        HttpResponseRedirect: Redirect to billing page
    """
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        product_name = cart[str(product_id)]['name']
        del cart[str(product_id)]
        request.session['cart'] = cart
        messages.warning(request, f"✓ {product_name} removed from bill.")
    else:
        messages.error(request, CHECKOUT_SECTION_ERROR_MSG)

    return redirect('billing')


@login_required
def checkout_view(request):
    """
    Complete sale transaction and reduce product stock.

    Operations:
    - Validates cart is not empty
    - Creates Sale record
    - Creates SaleItem records for each product
    - Reduces product stock
    - Clears shopping cart session
    - Displays confirmation message

    Returns:
        HttpResponseRedirect: Redirect to billing page
    """
    cart = request.session.get('cart', {})

    if not cart:
        messages.error(request, CART_EMPTY_MSG)
        return redirect('billing')

    try:
        # Create sale record
        sale = Sale.objects.create(total_amount=0)
        total = Decimal('0.00')

        # Process each cart item
        for product_id, item in cart.items():
            try:
                product = Product.objects.get(id=product_id)
                quantity = item['quantity']
                price = Decimal(item['price'])
                subtotal = price * quantity

                # Validate sufficient stock
                if product.stock < quantity:
                    messages.error(
                        request,
                        f"Not enough stock for {product.name}. "
                        f"Available: {product.stock}, "
                        f"Requested: {quantity}"
                    )
                    sale.delete()
                    return redirect('billing')

                # Create sale item record
                SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    quantity=quantity,
                    price=price
                )

                # Reduce product stock
                product.stock -= quantity
                product.save()

                total += subtotal

            except Product.DoesNotExist:
                messages.error(PRODUCT_NOT_FOUND_MSG)
                sale.delete()
                return redirect('billing')

        # Update sale with final total
        sale.total_amount = total
        sale.save()

        # Clear cart session
        request.session['cart'] = {}

        # Success message
        messages.success(
            request,
            CHECKOUT_SUCCESS_MSG.format(sale.id, total)
        )

    except Exception as e:
        messages.error(request, f"Error during checkout: {str(e)}")
        return redirect('billing')

    return redirect('billing')


# --- Alert Management ---

@login_required
def alert_list(request):
    """
    Display all theft alerts with filtering and statistics.

    Shows:
    - All alerts ordered by newest first
    - Resolution status (pending/resolved)
    - Summary counts

    Context:
        - alerts: All theft alerts
        - resolved_count: Number of resolved alerts
        - pending_count: Number of pending alerts

    Returns:
        HttpResponse: Rendered alert list template
    """
    alerts = TheftAlert.objects.all().order_by('-created_at')
    resolved_count = alerts.filter(is_resolved=True).count()
    pending_count = alerts.filter(is_resolved=False).count()

    context = {
        'alerts': alerts,
        'resolved_count': resolved_count,
        'pending_count': pending_count,
    }
    return render(request, 'store/alert_list.html', context)


@login_required
def resolve_alert(request, alert_id):
    """
    Mark theft alert as resolved/investigated.

    Args:
        alert_id: ID of alert to resolve

    Returns:
        HttpResponseRedirect: Redirect to alert list
    """
    try:
        alert = TheftAlert.objects.get(id=alert_id)
        alert.is_resolved = True
        alert.save()
        messages.success(request, f"✓ Alert #{alert_id} marked as resolved.")
    except TheftAlert.DoesNotExist:
        messages.error(request, "Alert not found.")
    except Exception as e:
        messages.error(request, f"Error: {str(e)}")

    return redirect('alert_list')
