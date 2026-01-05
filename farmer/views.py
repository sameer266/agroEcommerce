from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from decimal import Decimal
from django.db import transaction
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from agroEcommerce.models import (
    Farmer, FarmerProduct, FarmerWallet, FarmerPayoutRequest,
    VendorProduct, Order, OrderItems, AuditLog,Category,Notification,Vendor,CommissionRate
)
from datetime import datetime
from django.utils import timezone
from datetime import timedelta
import json

# Create your views here.

def farmer_dashboard(request):
 
    try:
        farmer = request.user.farmer
    except Farmer.DoesNotExist:
        return redirect('home')  # Redirect if user is not a farmer
    
    # Get farmer's wallet
    farmer_wallet = FarmerWallet.objects.filter(farmer=farmer).first()
    wallet_balance = farmer_wallet.balance if farmer_wallet else Decimal('0.00')
    
    # Get all farmer's products
    farmer_products = FarmerProduct.objects.filter(farmer=farmer)
    total_products = farmer_products.count()
    
    # Get products by status
    pending_products = farmer_products.filter(delivery_status='pending').count()
    selected_products = farmer_products.filter(delivery_status='selected').count()
    in_transit_products = farmer_products.filter(delivery_status='in_transit').count()
    delivered_products = farmer_products.filter(delivery_status='delivered').count()
    
    # Calculate total quantity uploaded
    total_quantity_uploaded = farmer_products.aggregate(
        total=Sum('quantity')
    )['total'] or Decimal('0.00')
    
    # Calculate total available quantity
    total_available_quantity = farmer_products.aggregate(
        total=Sum('available_quantity')
    )['total'] or Decimal('0.00')
    
    # Get vendor selections of farmer's products
    vendor_selections = VendorProduct.objects.filter(
        farmer_product__farmer=farmer
    ).select_related('vendor', 'farmer_product')
    
    # Calculate total revenue from delivered products
    # Revenue = quantity sold * base price (before commission)
    delivered_items = OrderItems.objects.filter(
        vendor_product__farmer_product__farmer=farmer,
        order__status='delivered',
        order__payment_status='paid'
    ).select_related('order', 'vendor_product__farmer_product')
    
    total_revenue = Decimal('0.00')
    for item in delivered_items:
        farmer_product = item.vendor_product.farmer_product
        item_revenue = farmer_product.base_price * item.quantity
        total_revenue += item_revenue
    
    # Get total earnings (actual amount credited to wallet after commission)
    total_earnings = wallet_balance  # Current balance reflects total earnings
    
    # Count total orders containing farmer's products
    total_orders = Order.objects.filter(
        items__vendor_product__farmer_product__farmer=farmer,
        status='delivered'
    ).distinct().count()
    
    # Recent vendor selections (last 5)
    recent_selections = vendor_selections.order_by('-selected_at')[:5]
    
    # Recent products (last 5)
    recent_products = farmer_products.order_by('-created_at')[:5]
    
    # Pending payout requests
    pending_payouts = FarmerPayoutRequest.objects.filter(
        farmer=farmer,
        status='pending'
    ).count()
    
    # Recent payout requests (last 5)
    recent_payouts = FarmerPayoutRequest.objects.filter(
        farmer=farmer
    ).order_by('-created_at')[:5]
    
    # Products expiring soon (within 7 days)
    expiring_soon = farmer_products.filter(
        expiry_date__lte=timezone.now().date() + timezone.timedelta(days=7),
        expiry_date__gte=timezone.now().date(),
        delivery_status='pending'
    ).count()
    
    # Products expired
    expired_products = farmer_products.filter(
        expiry_date__lt=timezone.now().date()
    ).count()
    
    # Monthly statistics (current month)
    current_month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    monthly_products_added = farmer_products.filter(
        created_at__gte=current_month_start
    ).count()
    
    monthly_selections = vendor_selections.filter(
        selected_at__gte=current_month_start
    ).count()
    
    monthly_revenue = Decimal('0.00')
    monthly_items = delivered_items.filter(
        order__created_at__gte=current_month_start
    )
    for item in monthly_items:
        farmer_product = item.vendor_product.farmer_product
        item_revenue = farmer_product.base_price * item.quantity
        monthly_revenue += item_revenue
    
    # Recent audit logs for farmer
    recent_activities = AuditLog.objects.filter(
        Q(user=farmer.user) | 
        Q(description__icontains=farmer.farm_name)
    ).order_by('-created_at')[:10]
    
    context = {
        'farmer': farmer,
        'wallet_balance': wallet_balance,
        'total_products': total_products,
        'pending_products': pending_products,
        'selected_products': selected_products,
        'in_transit_products': in_transit_products,
        'delivered_products': delivered_products,
        'total_quantity_uploaded': total_quantity_uploaded,
        'total_available_quantity': total_available_quantity,
        'total_revenue': total_revenue,
        'total_earnings': total_earnings,
        'total_orders': total_orders,
        'recent_selections': recent_selections,
        'recent_products': recent_products,
        'pending_payouts': pending_payouts,
        'recent_payouts': recent_payouts,
        'expiring_soon': expiring_soon,
        'expired_products': expired_products,
        'monthly_products_added': monthly_products_added,
        'monthly_selections': monthly_selections,
        'monthly_revenue': monthly_revenue,
        'recent_activities': recent_activities,
    }
    
    return render(request, 'farmer_pages/farmer_dashboard.html', context)



# =====================
#   Farmer Products
# ===================

def farmer_products_all(request):
    farmer=request.user.farmer
    products=FarmerProduct.objects.filter(farmer=farmer).select_related('category').order_by('-created_at')
    
    # Calculate statistics
    total_products =products.count()
    pending_products=products.filter(delivery_status='pending').count()
    
    # Total quantity uploaded
    total_quantity= products.aggregate(
        total=Sum('quantity')
    )['total'] or Decimal('0.00')
    
    # Total available quantity
    total_available= products.aggregate(total=Sum('available_quantity'))['total'] or Decimal('0.00')
    
    # Get all Categories 
    categories= Category.objects.all().order_by('name')
    context = {
        'products': products,
        'total_products': total_products,
        'pending_products': pending_products,
        'total_quantity': total_quantity,
        'total_available': total_available,
        'categories': categories,
        'farmer': farmer,
    }
    
    return render(request, 'farmer_pages/products/all_products.html', context)



def farmer_product_detail(request, product_id):
 
    
    return render(request, 'farmer_pages/products/product_details.html')


def farmer_add_product(request):
    farmer=request.user.farmer
    
    if request.method == 'POST':
        try:
            name=request.POST.get('name')
            categoy_id=request.POST.get('category')
            quality=request.POST.get('quanlity')
            description=request.POST.get('description')
            quantity=request.POST.get('quantity')
            base_price=request.POST.get('base_price')
            harvest_date=request.POST.get('harvest_date')
            expiry_date=request.POST.get('expiry_date')
            image=request.FILES.get('image')
            
            category=Category.objects.get(id=categoy_id)
            
            expiry_date_obj=datetime.strptime(expiry_date, '%Y-%m-%d').date()
            if expiry_date_obj < timezone.now().date():
                messages.error(request,'Expiry date musb be in future')
                return redirect('farmer_product_add')
            harvest_date_obj=datetime.strptime(harvest_date,'%Y-%m-%d').date()
            if harvest_date_obj > timezone.now().date():
                messages.error(request,'Harvest date cannot  be in the future')
                return redirect('farmer_product_add')
            
            product=FarmerProduct.objects.create(
                farmer=farmer,
                category=category,
                name=name,
                description=description,
                image=image,
                quantity=quality,
                quality=quality,
                available_quantity=quantity,
                base_price=base_price,
                expiry_date=expiry_date_obj,
                harvest_date=harvest_date_obj,
                delivery_status='pending'
                
            )
            Notification.objects.create(
                user=request.user,
                notification_type='product',
                title='Product Added Successfully',
                message=f'Your Product {name} has been added'
                                
            )
            AuditLog.objects.create(
                user=request.user,
                action='product_added',
                description=f'Added product:{name} -  {quantity}kg as Rs.{base_price}/kg',
                ip_address=request.META.get('REMOTE_ADDR')
                
            )
            messages.success(request,f'Product {product.name} has been added successfully')
            return redirect('farmer_products_all')
            
        except Exception as e:
            messages.error(request,"Error in adding product")
            return redirect('farmer_product_add')
    return render(request,'farmer_pages/products/add_product.html')



#  Farmer edit product
def farmer_edit_product(request,product_id):
    farmer=request.user
    product=FarmerProduct.objects.get(farmer=farmer,id=product_id)
    if product.delivery_status != 'pending':
        messages.error(request,'You can  only edit products with pending status')
        return redirect('farmer_product_edit')
    
    if request.method == 'POST':
        try:
            name=request.POST.get('name')
            category_id=request.POST.get('category_id')
            quality= request.POST.get('quality')
            description=request.POST.get('description')
            quantity=request.POST.get('quantity')
            base_price=request.POST.get('base_price')
            harvest_date=request.POST.get('harvest_date')
            expiry_date=request.POST.get('expiry_date')
            image=request.FILES.get('image')
            
            expiry_date_obj=datetime.strptime(expiry_date, '%Y-%m-%d').date()
            if expiry_date_obj < timezone.now().date():
                messages.error(request,'Expiry date musb be in future')
                return redirect('farmer_product_edit')
            harvest_date_obj=datetime.strptime(harvest_date,'%Y-%m-%d').date()
            if harvest_date_obj > timezone.now().date():
                messages.error(request,'Harvest date cannot  be in the future')
                return redirect('farmer_product_edit')
            
            quantity_difference= quantity - product.quantity
            category=Category.objects.get(id=category_id)
            
            product.name=name
            product.category=category
            product.description=description
            product.quality=quality
            product.quantity=quantity
            product.available_quantity += quantity_difference
            product.base_price = base_price
            product.expiry_date = expiry_date_obj
            product.harvest_date = harvest_date_obj
            
            if image:
                product.image= image
            product.save()
            
            Notification.objects.create(
                user=request.user,
                notification_type='product',
                title='Product Updated Sucessfully',
                message= f'Your  product {name} has been updated'
            )
            
            AuditLog.objects.create(
                user=request.user,
                action='product_updated',
                description=f'Updated product {name} - {quantity}kg at Rs.{base_price}/kg',
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request,f'Product {name} has been updated successfully')
            return redirect('farmer_products_all')
    
        except Exception as e:
            messages.error(request,'Error in editing the product')
    return render(request,'farmer_pages/products/edit_product.html')




def  farmer_product_delete(request,product_id):
    farmer=request.user.farmer
    product=FarmerProduct.objects.get(farmer=farmer,id=product_id)
    
    can_delete=True
    vendor_selections=VendorProduct.objects.filter(farmer_product=product)
    if vendor_selections.exists():
        can_delete=False
    
    if product.delivery_status != 'pending':
        can_delete=False
    
    if not can_delete:
        messages.error(request,'Cannot delete this product. You can only delete products that are pending and has not selected by vendors')
        return redirect('farmer_products_all')
    try:
        if request.method == 'POST':
            product_name=product.name
            with transaction.atomic():
                AuditLog.objects.create(
                    user=request.user,
                    action='product_deleted',
                    description=f'Deleted product: {product_name}',
                    ip_address=request.META.get('REMOTE_ADDR')
                )
                product.delete()
                Notification.objects.create(
                    user=request.user,
                    notification_type='Product Deleted',
                    message=f'Product {product_name}  has been deleted successfully'
                )
                messages.success(request,f'Product {product_name} deleted successfully')
                return redirect('farmer_products_all')
    except Exception as e:
        messages.error(request,f"Error deleting product : {str(e)}")
        return redirect('farmer_products_all')
    
        
            
    
        

@login_required
def farmer_pending_products(request):
    """Display all pending products waiting for vendor selection"""
    
    # Check if user is a farmer
    try:
        farmer = request.user.farmer
    except Farmer.DoesNotExist:
        messages.error(request, "You must be a registered farmer to access this page.")
        return redirect('home')
    
    # Get all pending products for this farmer
    products = FarmerProduct.objects.filter(
        farmer=farmer,
        delivery_status='pending'
    ).select_related('category').order_by('-created_at')
    
    # Get all categories for filter
    categories = Category.objects.all()
    
    # Calculate statistics
    total_products = products.count()
    total_quantity = products.aggregate(Sum('quantity'))['quantity__sum'] or Decimal('0')
    total_available = products.aggregate(Sum('available_quantity'))['available_quantity__sum'] or Decimal('0')
    
    # Calculate total value
    total_value = sum([
        (product.base_price * product.quantity) 
        for product in products
    ])
    
    # Count expired products
    expired_count = products.filter(expiry_date__lt=timezone.now().date()).count()
    
    # Count products expiring soon (within 7 days)
    expiring_soon_count = products.filter(
        expiry_date__gte=timezone.now().date(),
        expiry_date__lte=timezone.now().date() + timezone.timedelta(days=7)
    ).count()
    
    context = {
        'products': products,
        'categories': categories,
        'total_products': total_products,
        'total_quantity': total_quantity,
        'total_available': total_available,
        'total_value': total_value,
        'expired_count': expired_count,
        'expiring_soon_count': expiring_soon_count,
        'page_title': 'Pending Products',
        'page_description': 'Products waiting for vendor selection',
    }
    
    return render(request, 'farmer_pages/products/pending_products.html', context)


@login_required
def farmer_selected_products(request):
    """Display all products that have been selected by vendors"""
    
    # Check if user is a farmer
    try:
        farmer = request.user.farmer
    except Farmer.DoesNotExist:
        messages.error(request, "You must be a registered farmer to access this page.")
        return redirect('home')
    
    # Get all non-pending products (selected, in_transit, delivered)
    products = FarmerProduct.objects.filter(
        farmer=farmer
    ).exclude(
        delivery_status='pending'
    ).exclude(
        delivery_status='cancelled'
    ).select_related('category').prefetch_related(
        'vendor_selections',
        'vendor_selections__vendor'
    ).order_by('-updated_at')
    
    # Get all categories for filter
    categories = Category.objects.all()
    
    # Calculate statistics
    total_products = products.count()
    
    # Get vendor selections for these products
    vendor_selections = VendorProduct.objects.filter(
        farmer_product__farmer=farmer
    ).exclude(
        farmer_product__delivery_status='pending'
    ).select_related('vendor', 'farmer_product')
    
    # Calculate selected quantities
    total_selected_quantity = vendor_selections.aggregate(
        Sum('selected_quantity')
    )['selected_quantity__sum'] or Decimal('0')
    
    # Calculate total value from selections
    total_value = sum([
        (selection.farmer_product.base_price * selection.selected_quantity)
        for selection in vendor_selections
    ])
    
    # Count unique vendors
    unique_vendors = vendor_selections.values('vendor').distinct().count()
    
    # Count by status
    selected_count = products.filter(delivery_status='selected').count()
    in_transit_count = products.filter(delivery_status='in_transit').count()
    delivered_count = products.filter(delivery_status='delivered').count()
    
    context = {
        'products': products,
        'categories': categories,
        'vendor_selections': vendor_selections,
        'total_products': total_products,
        'total_selected_quantity': total_selected_quantity,
        'total_value': total_value,
        'unique_vendors': unique_vendors,
        'selected_count': selected_count,
        'in_transit_count': in_transit_count,
        'delivered_count': delivered_count,
        'page_title': 'Selected Products',
        'page_description': 'Products selected by vendors',
    }
    
    return render(request, 'farmer_pages/products/selected_products.html', context)


@login_required
def farmer_selected_products_detail(request, product_id):
    """Display detailed vendor selections for a specific product"""
    
    # Check if user is a farmer
    try:
        farmer = request.user.farmer
    except Farmer.DoesNotExist:
        messages.error(request, "You must be a registered farmer to access this page.")
        return redirect('home')
    
    # Get the product
    try:
        product = FarmerProduct.objects.get(id=product_id, farmer=farmer)
    except FarmerProduct.DoesNotExist:
        messages.error(request, "Product not found.")
        return redirect('farmer_products_list')
    
    # Get all vendor selections for this product
    selections = VendorProduct.objects.filter(
        farmer_product=product
    ).select_related('vendor').order_by('-selected_at')
    
    # Calculate totals
    total_selected = selections.aggregate(
        Sum('selected_quantity')
    )['selected_quantity__sum'] or Decimal('0')
    
    total_revenue = sum([
        (product.base_price * selection.selected_quantity)
        for selection in selections
    ])
    
    context = {
        'product': product,
        'selections': selections,
        'total_selected': total_selected,
        'total_revenue': total_revenue,  
    }
    return render(request, 'farmer_pages/products/selected_products_detail.html', context)



@login_required
def farmer_delivered_products(request):
    """Display all delivered products with jQuery-based filtering"""
    
    # Check if user is a farmer
    try:
        farmer = request.user.farmer
    except Farmer.DoesNotExist:
        messages.error(request, "You must be a registered farmer to access this page.")
        return redirect('home')
    
    # Get all delivered products (no server-side filtering, jQuery will handle it)
    products = FarmerProduct.objects.filter(
        farmer=farmer,
        delivery_status='delivered'
    ).select_related('category').prefetch_related(
        'vendor_selections',
        'vendor_selections__vendor'
    ).order_by('-updated_at')
    
    # Get all categories for filter
    categories = Category.objects.all()
    
    # Calculate overall statistics (not filtered)
    total_products = products.count()
    
    # Total quantity delivered
    total_quantity = products.aggregate(
        total=Sum('quantity')
    )['total'] or Decimal('0')
    
    # Calculate quantity sold (total - available)
    total_sold = Decimal('0')
    total_revenue = Decimal('0')
    
    for product in products:
        sold_quantity = product.quantity - product.available_quantity
        total_sold += sold_quantity
        revenue = product.base_price * sold_quantity
        total_revenue += revenue
    
    # Get unique vendors
    all_vendors = set()
    for product in products:
        for selection in product.vendor_selections.filter(delivery_status='delivered'):
            all_vendors.add(selection.vendor.shop_name)
    
    unique_vendors = len(all_vendors)
    
    # Calculate total orders
    total_orders = Order.objects.filter(
        items__vendor_product__farmer_product__farmer=farmer,
        status='delivered'
    ).distinct().count()
    
    # Prepare products data with calculated fields for jQuery
    products_data = []
    for product in products:
        sold_qty = product.quantity - product.available_quantity
        revenue = product.base_price * sold_qty
        vendor_count = product.vendor_selections.filter(delivery_status='delivered').count()
        vendor_names = [sel.vendor.shop_name for sel in product.vendor_selections.filter(delivery_status='delivered')]
        
        products_data.append({
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'image_url': product.image.url if product.image else None,
            'category': product.category.name if product.category else '',
            'quality': product.quality,
            'quantity': float(product.quantity),
            'available_quantity': float(product.available_quantity),
            'sold_quantity': float(sold_qty),
            'base_price': float(product.base_price),
            'revenue': float(revenue),
            'vendor_count': vendor_count,
            'vendor_names': vendor_names,
            'delivered_date': product.updated_at.strftime('%Y-%m-%d'),
            'delivered_datetime': product.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
            'delivered_timestamp': int(product.updated_at.timestamp()),
        })
    
    # Top 5 products by revenue
    products_with_revenue = sorted(products_data, key=lambda x: x['revenue'], reverse=True)[:5]
    
    context = {
        'products_data': products_data,
        'top_products': products_with_revenue,
        'categories': categories,
        'all_vendors': sorted(all_vendors),
        'total_products': total_products,
        'total_quantity': total_quantity,
        'total_sold': total_sold,
        'total_revenue': total_revenue,
        'unique_vendors': unique_vendors,
        'total_orders': total_orders,
        'page_title': 'Delivered Products',
        'page_description': 'Products successfully delivered to vendors',
    }
    
    return render(request, 'farmer_pages/products/delivered_products.html', context)



# ===========================
#  Vendor Selections
# ===========================
@login_required
def farmer_vendor_selections_list(request):
    """Display list of all vendors with selection statistics"""
    
    farmer = request.user.farmer
    
    # Get all vendors who have selected this farmer's products
    vendors = Vendor.objects.filter(
        selected_products__farmer_product__farmer=farmer
    ).distinct()
    
    # Get all vendor products for this farmer with related data
    vendor_products = VendorProduct.objects.filter(
        farmer_product__farmer=farmer
    ).select_related(
        'vendor',
        'farmer_product',
        'farmer_product__category'
    ).order_by('-selected_at')
    
    # Build vendor list with statistics
    vendor_list = []
    total_selections = 0
    total_delivered = 0
    total_quantity = Decimal('0.00')
    
    for vendor in vendors:
        # Get vendor products
        vendor_prods = vendor_products.filter(vendor=vendor)
        
        # Calculate statistics
        total_selected = vendor_prods.count()
        delivered = vendor_prods.filter(delivery_status='delivered').count()
        total_qty = vendor_prods.aggregate(Sum('selected_quantity'))['selected_quantity__sum'] or Decimal('0.00')
        
        # Calculate products with orders
        products_with_orders = 0
        for vp in vendor_prods.filter(delivery_status='delivered'):
            if OrderItems.objects.filter(vendor_product=vp).exists():
                products_with_orders += 1
        
        # Add to vendor object
        vendor.total_products_selected = total_selected
        vendor.products_delivered = delivered
        vendor.total_quantity_selected = total_qty
        vendor.products_with_orders = products_with_orders
        
        # Add to totals
        total_selections += total_selected
        total_delivered += delivered
        total_quantity += total_qty
        
        vendor_list.append(vendor)
    
    # Count new selections (last 7 days)
    seven_days_ago = timezone.now() - timedelta(days=7)
    new_selections_count = vendor_products.filter(
        selected_at__gte=seven_days_ago
    ).count()
    
    # Get all vendor products with dates for jQuery filtering
    all_vendor_products = []
    for vp in vendor_products:
        all_vendor_products.append({
            'id': vp.id,
            'vendor_id': vp.vendor.id,
            'vendor_name': vp.vendor.shop_name,
            'product_name': vp.farmer_product.name,
            'selected_date': vp.selected_at.strftime('%Y-%m-%d'),
            'selected_quantity': float(vp.selected_quantity),
            'delivery_status': vp.delivery_status,
        })
    
    context = {
        'vendors': vendor_list,
        'total_vendors': len(vendor_list),
        'total_selections': total_selections,
        'total_delivered': total_delivered,
        'total_quantity': total_quantity,
        'new_selections_count': new_selections_count,
        'all_vendor_products': json.dumps(all_vendor_products),
        'today': timezone.now().date(),
    }
    
    return render(request, 'farmer_pages/vendor_selections/vendor_selections_list.html', context)



@login_required
def farmer_vendor_selection_details(request, vendor_id):

    # Only farmer can access
    if not hasattr(request.user, 'farmer'):
        return redirect('home')

    farmer = request.user.farmer
    vendor = Vendor.objects.get(id=vendor_id)

    vendor_products = VendorProduct.objects.filter(
        vendor=vendor,
        farmer_product__farmer=farmer
    ).select_related(
        'farmer_product',
        'farmer_product__category'
    ).order_by('-selected_at')

    delivered_products = vendor_products.filter(delivery_status='delivered')
    in_transit_products = vendor_products.filter(delivery_status='in_transit')
    selected_products = vendor_products.filter(delivery_status='selected')

    products_with_orders = []

    # Totals
    total_revenue = Decimal('0.00')
    total_orders_count = 0
    total_items_sold = Decimal('0.00')

    farmer_total_base = Decimal('0.00')
    farmer_total_commission = Decimal('0.00')
    farmer_total_earnings = Decimal('0.00')

    for vp in delivered_products:
        order_items = OrderItems.objects.filter(
            vendor_product=vp,
            order__status='delivered',
            order__payment_status='paid'
        ).select_related('order')

        if not order_items.exists():
            continue

        qty_sold = Decimal('0.00')
        revenue = Decimal('0.00')
        farmer_base_amount = Decimal('0.00')
        farmer_commission = Decimal('0.00')

        for item in order_items:
            qty_sold += item.quantity
            revenue += item.get_total()

            base_amount = vp.farmer_product.base_price * item.quantity
            farmer_base_amount += base_amount

            # ✅ USE STORED COMMISSION (NO RECALCULATION)
            farmer_commission += item.farmer_commission

        farmer_net_amount = farmer_base_amount - farmer_commission
        orders_count = order_items.values('order').distinct().count()

        # Attach computed values to object (for template)
        vp.total_quantity_sold = qty_sold
        vp.revenue_generated = revenue
        vp.orders_count = orders_count
        vp.farmer_base_amount = farmer_base_amount
        vp.farmer_commission = farmer_commission
        vp.farmer_net_amount = farmer_net_amount

        # Update totals
        total_revenue += revenue
        total_orders_count += orders_count
        total_items_sold += qty_sold
        farmer_total_base += farmer_base_amount
        farmer_total_commission += farmer_commission
        farmer_total_earnings += farmer_net_amount

        products_with_orders.append(vp)

    # Stats
    total_selected = vendor_products.count()
    total_delivered = delivered_products.count()
    total_in_transit = in_transit_products.count()

    total_quantity_selected = vendor_products.aggregate(
        Sum('selected_quantity')
    )['selected_quantity__sum'] or Decimal('0.00')

    vendor_total_profit = total_revenue - farmer_total_base

    # JSON data for frontend filtering
    all_products_data = []
    for vp in vendor_products:
        data = {
            'id': vp.id,
            'name': vp.farmer_product.name,
            'category': vp.farmer_product.category.name if vp.farmer_product.category else '',
            'quality': vp.farmer_product.quality,
            'base_price': float(vp.farmer_product.base_price),
            'selling_price': float(vp.selling_price),
            'selected_quantity': float(vp.selected_quantity),
            'available_quantity': float(vp.available_quantity),
            'delivery_status': vp.delivery_status,
            'selected_date': vp.selected_at.strftime('%Y-%m-%d'),
            'delivered_date': vp.delivered_at.strftime('%Y-%m-%d') if vp.delivered_at else '',
        }

        if vp in products_with_orders:
            data.update({
                'quantity_sold': float(vp.total_quantity_sold),
                'revenue': float(vp.revenue_generated),
                'farmer_net_amount': float(vp.farmer_net_amount),
                'has_orders': True
            })
        else:
            data.update({
                'quantity_sold': 0,
                'revenue': 0,
                'farmer_net_amount': 0,
                'has_orders': False
            })

        all_products_data.append(data)

    context = {
        'vendor': vendor,
        'delivered_products': delivered_products,
        'in_transit_products': in_transit_products,
        'selected_products': selected_products,
        'products_with_orders': products_with_orders,
        'total_selected': total_selected,
        'total_delivered': total_delivered,
        'total_in_transit': total_in_transit,
        'total_quantity_selected': total_quantity_selected,
        'total_revenue': total_revenue,
        'total_orders_count': total_orders_count,
        'total_items_sold': total_items_sold,
        'farmer_total_base': farmer_total_base,
        'farmer_total_commission': farmer_total_commission,
        'farmer_total_earnings': farmer_total_earnings,
        'vendor_total_profit': vendor_total_profit,
        'all_products_data': json.dumps(all_products_data),
        'today': timezone.now().date(),
    }

    return render(request, 'farmer_pages/vendor_selections/vendor_selection_details.html', context)



# ==========================
#  Finance
# ==========================

@login_required
def farmer_wallet(request):

    farmer = request.user.farmer

    wallet, _ = FarmerWallet.objects.get_or_create(farmer=farmer)

    payout_requests = FarmerPayoutRequest.objects.filter(
        farmer=farmer
    ).order_by('-created_at')

    pending_payout = payout_requests.filter(
        status='pending'
    ).aggregate(Sum('requested_amount'))['requested_amount__sum'] or Decimal('0.00')

    approved_payout = payout_requests.filter(
        status='approved'
    ).aggregate(Sum('requested_amount'))['requested_amount__sum'] or Decimal('0.00')

    total_paid = payout_requests.filter(
        status='paid'
    ).aggregate(Sum('requested_amount'))['requested_amount__sum'] or Decimal('0.00')

    base_logs = AuditLog.objects.filter(
        user=request.user,
        action='wallet_transaction'
    ).order_by('-created_at')
    transaction_logs = base_logs.order_by('-created_at')[:50]

    order_items = OrderItems.objects.filter(
        vendor_product__farmer_product__farmer=farmer,
        order__status='delivered',
        order__payment_status='paid'
    )

    total_earnings = Decimal('0.00')
    total_orders = order_items.values('order').distinct().count()

    for item in order_items:
        base_amount = item.vendor_product.farmer_product.base_price * item.quantity
        net_amount = base_amount - item.farmer_commission
        total_earnings += net_amount

    # Wallet-safe available balance
    available_balance = wallet.balance - pending_payout - approved_payout

    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    week_transactions = base_logs.filter(
        created_at__date__gte=week_ago
    ).count()

    month_transactions = base_logs.filter(
        created_at__date__gte=month_ago
    ).count()

    context = {
        'wallet': wallet,
        'payout_requests': payout_requests,
        'pending_payout': pending_payout,
        'approved_payout': approved_payout,
        'total_paid': total_paid,
        'available_balance': available_balance,
        'transaction_logs': transaction_logs,
        'total_earnings': total_earnings,
        'total_orders': total_orders,
        'week_transactions': week_transactions,
        'month_transactions': month_transactions,
    }

    return render(request, 'farmer_pages/wallet/farmer_wallet.html', context)




@login_required
def farmer_cancel_payout_request(request, request_id):
    farmer = request.user.farmer
    try:
        payout_request = FarmerPayoutRequest.objects.get(
            id=request_id,
            farmer=farmer,
            status='pending'
        )
        amount = payout_request.requested_amount
        payout_request.delete()
        AuditLog.objects.create(
            user=request.user,
            action='payout_requested',
            description=f'Cancelled payout request of Rs. {amount}'
        )
        
        messages.success(request, f'Payout request of Rs. {amount} cancelled successfully.')
        
    except FarmerPayoutRequest.DoesNotExist:
        messages.error(request, 'Payout request not found or cannot be cancelled.')
    except Exception as e:
        messages.error(request, f'Error cancelling payout request: {str(e)}')
    
    return redirect('farmer_wallet')


@login_required
def farmer_request_payout(request):
    farmer=request.user.farmer
    
    wallet,_=FarmerWallet.objects.get_or_create(farmer=farmer)
    payouts= FarmerPayoutRequest.objects.filter(farmer=farmer)
    
    pending_amount= payouts.filter(
        status__in=['pending','approved']
    ).aggregate(total=Sum('requested_amount'))['total'] or Decimal('0.00')
    available_balance = wallet.balance - pending_amount
    if request.method == 'POST':
        amount = request.POST.get('amount')
        try:
            amount= Decimal(amount)
        except:
            messages.error(request,'Invalid amount')
            return redirect('farmer_request_payout')
        
        if amount <=0:
            messages.error(request,'Amount must be greater than zero')
            return redirect('farmer_request_payout')
        
        if amount > available_balance:
            messages.error(request,'Insufficient available balance')
            return redirect('farmer_request_payout')
        
        FarmerPayoutRequest.objects.create(
            farmer=farmer,
            requested_amount=amount,
            status='pending',
            requested_at=timezone.now()
        )
        messages.success(request,"Payout request submitted successfully")
        return redirect('farmer_wallet')
    context={
        'wallet':wallet,
        'available_balance':available_balance,
        'pending_amount':pending_amount
    }
    return render(request,'farmer_pages/wallet/request_payout.html',context)
    
    

@login_required
def farmer_transaction_history(request):
  
    transactions= AuditLog.objects.filter(
        user=request.user,
        action='wallet_transaction'
    ).order_by('-created_at')
    transactions= transactions[:100]
    return render(request,'farmer_pages/wallet/transaction_history.html',{'transactions':transactions})
    
    
# ======================
#  Sales  Analysis 
# ======================

@login_required
def farmer_sales_analysis(request):

    farmer = request.user.farmer
    today = timezone.now().date()
    month_ago = today - timedelta(days=30)


    delivered_products = VendorProduct.objects.filter(
        farmer_product__farmer=farmer,
        delivery_status='delivered'
    )


    sales_data = (
        OrderItems.objects
        .filter(
            vendor_product__in=delivered_products,
            order__payment_status='paid',
            order__status='delivered',
            order__created_at__date__gte=month_ago
        )
        .values('order__created_at__date')
        .annotate(total_sales=Sum('price'))
        .order_by('order__created_at__date')
    )

    sales_dates = []
    sales_amounts = []

    for item in sales_data:
        sales_dates.append(item['order__created_at__date'].strftime("%Y-%m-%d"))
        sales_amounts.append(float(item['total_sales'] or 0))

    product_data = (
        OrderItems.objects
        .filter(
            vendor_product__in=delivered_products,
            order__payment_status='paid',
            order__status='delivered'
        )
        .values('vendor_product__farmer_product__name')
        .annotate(total_sales=Sum('price'))
        .order_by('-total_sales')
    )

    product_names = []
    product_sales = []

    for item in product_data:
        product_names.append(item['vendor_product__farmer_product__name'])
        product_sales.append(float(item['total_sales'] or 0))

    status_data = (
        OrderItems.objects
        .filter(vendor_product__in=delivered_products)
        .values('order__status')
        .annotate(count=Count('id'))
    )

    order_status_labels = []
    order_status_counts = []

    for item in status_data:
        order_status_labels.append(item['order__status'].capitalize())
        order_status_counts.append(item['count'])


    context = {
        'sales_dates': sales_dates,
        'sales_amounts': sales_amounts,
        'product_names': product_names,
        'product_sales': product_sales,
        'order_status_labels': order_status_labels,
        'order_status_counts': order_status_counts,
    }

  
    return render(request,'farmer_pages/sales_analysis/sales_analysis.html',context)
        


@login_required
def farmer_notifications(request):
    notifications=Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')
    
    unread_count=notifications.filter(is_read=False).count()
    
    context={
        'notifictions':notifications,
        'unread_count':unread_count
    }
    return render(request,'farmer_pages/notification/notifications.html',context)

@login_required
def mark_notification_read(request,notification_id):
    notification=Notification.objects.get(id=notification_id,user=request.user)
    notification.is_read=True
    notification.save(update_fields=['is_read'])
    return redirect('farmer_notifications')




# =======================
#  Farmer Settings
# =======================

@login_required
def farmer_settings(request):
   
    farmer = request.user.farmer

    if request.method == 'POST':
        farmer.farm_name = request.POST.get('farm_name')
        farmer.phone = request.POST.get('phone')
        farmer.address = request.POST.get('address')
        farmer.city = request.POST.get('city')
        farmer.province = request.POST.get('province')
        farmer.description = request.POST.get('description')

        if request.FILES.get('qr_image'):
            farmer.qr_image = request.FILES.get('qr_image')

        farmer.save()

        messages.success(request, "Farmer settings updated successfully")
        return redirect('farmer_settings')

    context = {
        'farmer': farmer,
        'province_choices': Farmer.PROVINCE_CHOICES,
    }
    return render(request, 'farmer_pages/settings/settings.html', context)

        

# ============================
#   Farmer Change Password
# ============================

from django.contrib.auth.hashers import check_password

@login_required
def farmer_change_password(request):
    farmer=request.user.farmer
    if request.method == 'POST':
        current_password=request.POST.get('current_password')
        new_password=request.POST.get('new_password')
        confirm_password=request.POST.get('confirm_password')
        
        if not check_password(current_password,request.user.password):
            messages.error(request,"Current password is incorrect")
        
        elif new_password != confirm_password:
            messages.error(request,"New password do not match")
        
        else:
            request.user.set_password(new_password)
            request.user.save()
            messages.success(request,'Password changed successfully')
            return redirect('farmer_change_password')
    return render(request,'farmer_pages/settings/changed_password.html')
        