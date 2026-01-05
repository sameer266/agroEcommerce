from django.shortcuts import render,redirect
from django.contrib.auth import authenticate,login
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import logout


from .models import UserProfile,UserRole,Vendor,Farmer



def home_page(request):
    return render(request,'website/pages/home.html')


def login_page(request):
    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, 'Invalid email or password')
            return redirect('login_page')

        # Check password
        if not user.check_password(password):
            messages.error(request, 'Invalid email or password')
            return redirect('login_page')

        # Login user
        login(request, user)
        messages.success(request, 'Logged in successfully!')

        # Redirect based on role
        role_name = getattr(user.role, 'role', None)
        if role_name == 'admin':
            return redirect('admin_dashboard_page')

        elif role_name == 'vendor':
            if getattr(user, 'vendor', None) and user.vendor.verification_status != 'verified':
                return render(request, 'pages/kyc.html')
            return redirect('vendor_dashboard_page')

        elif role_name == 'farmer':
            if getattr(user, 'farmer', None) and user.farmer.verification_status != 'verified':
                return render(request, 'pages/kyc.html')
            return redirect('farmer_dashboard_page')

        else:
            messages.error(request, "Invalid role assigned")
            return redirect('login_page')
    return render(request, 'pages/login.html')






def logout_page(request):
    logout(request)
    messages.success(request,'Logged out successfully!')
    return redirect('login_page')



def kyc_reapply_page(request):
    """Display KYC reapply form for rejected farmers/vendors"""
    
    # Check user role
    try:
        user_role = request.user.role
    except UserRole.DoesNotExist:
        messages.error(request, "No role assigned to your account.")
        return redirect('home')
    
    # Get existing KYC data based on role
    context = {'user_role': user_role}
    
    if user_role.is_farmer():
        try:
            farmer = request.user.farmer
            if farmer.verification_status != 'rejected':
                messages.info(request, "Your KYC is not rejected.")
                return redirect('kyc_status')
            context['kyc'] = farmer
            context['role_type'] = 'farmer'
        except Farmer.DoesNotExist:
            messages.error(request, "Farmer profile not found.")
            return redirect('home')
    
    elif user_role.is_vendor():
        try:
            vendor = request.user.vendor
            if vendor.verification_status != 'rejected':
                messages.info(request, "Your KYC is not rejected.")
                return redirect('kyc_status')
            context['kyc'] = vendor
            context['role_type'] = 'vendor'
        except Vendor.DoesNotExist:
            messages.error(request, "Vendor profile not found.")
            return redirect('home')
    
    else:
        messages.error(request, "Invalid role for KYC reapplication.")
        return redirect('home')
    
    return render(request, 'pages/reapply_kyc.html', context)



def kyc_reapply_submit(request):
    """Handle KYC reapplication submission"""
    
    if request.method != 'POST':
        return redirect('kyc_reapply_page')
    
    try:
        user_role = request.user.role
    except UserRole.DoesNotExist:
        messages.error(request, "No role assigned to your account.")
        return redirect('home_page')
    
    # Handle Farmer Reapplication
    if user_role.is_farmer():
        try:
            farmer = request.user.farmer
            
            # Validate required fields
            required_fields = ['farm_name', 'phone', 'address', 'city', 'province', 'pan_number']
            for field in required_fields:
                if not request.POST.get(field):
                    messages.error(request, f"{field.replace('_', ' ').title()} is required.")
                    return redirect('kyc_reapply_page')
            
            # Update basic information
            farmer.farm_name = request.POST.get('farm_name')
            farmer.description = request.POST.get('description', '')
            farmer.phone = request.POST.get('phone')
            farmer.address = request.POST.get('address')
            farmer.city = request.POST.get('city')
            farmer.province = request.POST.get('province')
            farmer.pan_number = request.POST.get('pan_number')
            farmer.citizenship_number = request.POST.get('citizenship_number', '')
            
            # Handle file uploads
            if 'pan_document' in request.FILES:
                # Delete old file if exists
                
                farmer.pan_document = request.FILES['pan_document']
            
            if 'citizenship_front' in request.FILES:
                
                farmer.citizenship_front = request.FILES['citizenship_front']
            
            if 'citizenship_back' in request.FILES:

                farmer.citizenship_back = request.FILES['citizenship_back']
            
            if 'qr_image' in request.FILES:
                farmer.qr_image = request.FILES['qr_image']
            
            # Reset verification status
            farmer.verification_status = 'pending'
            farmer.rejection_reason = ''
            farmer.verified_at = None
            farmer.save()
            
     
            messages.success(request, "Your KYC reapplication has been submitted successfully!")
            return redirect('kyc_status')
            
        except Farmer.DoesNotExist:
            messages.error(request, "Farmer profile not found.")
            return redirect('home')
        except Exception as e:
            messages.error(request, f"Error submitting reapplication: {str(e)}")
            return redirect('kyc_reapply_page')
    
    # Handle Vendor Reapplication
    elif user_role.is_vendor():
        try:
            vendor = request.user.vendor
            
            # Validate required fields
            required_fields = ['shop_name', 'phone', 'address', 'city', 'province', 'pan_number']
            for field in required_fields:
                if not request.POST.get(field):
                    messages.error(request, f"{field.replace('_', ' ').title()} is required.")
                    return redirect('kyc_reapply_page')
            
            # Update basic information
            vendor.shop_name = request.POST.get('shop_name')
            vendor.description = request.POST.get('description', '')
            vendor.phone = request.POST.get('phone')
            vendor.address = request.POST.get('address')
            vendor.city = request.POST.get('city')
            vendor.province = request.POST.get('province')
            vendor.pan_number = request.POST.get('pan_number')
            
            # Handle file uploads
            if 'shop_logo' in request.FILES:
             
                vendor.shop_logo = request.FILES['shop_logo']
            
            if 'pan_document' in request.FILES:
         
                vendor.pan_document = request.FILES['pan_document']
            
            if 'qr_image' in request.FILES:

                vendor.qr_image = request.FILES['qr_image']
            
            # Reset verification status
            vendor.verification_status = 'pending'
            vendor.rejection_reason = ''
            vendor.verified_at = None
            vendor.save()
            
  
            
            messages.success(request, "Your KYC reapplication has been submitted successfully!")
            return redirect('kyc_status')
            
        except Vendor.DoesNotExist:
            messages.error(request, "Vendor profile not found.")
            return redirect('home')
        except Exception as e:
            messages.error(request, f"Error submitting reapplication: {str(e)}")
            return redirect('kyc_reapply_page')
    
    else:
        messages.error(request, "Invalid role for KYC reapplication.")
        return redirect('home')