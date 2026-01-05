
from django.urls import path,include


from . import views


urlpatterns = [
    
    path('',views.farmer_dashboard,name='farmer_dashboard_page'),
 
    path('products/', views.farmer_products_all, name='farmer_products_all'),
	path('products/<int:product_id/', views.farmer_product_detail, name='farmer_product_detail'),
    path('product/add',views.farmer_add_product,name="farmer_product_add"),
    path('product/edit/<int:product_id>/',views.farmer_edit_product,name='farmer_product_edit'),
    path('product/delete/<int:product_id>/',views.farmer_product_delete,name='farmer_product_delete'),
    path('products/pending/', views.farmer_pending_products, name='farmer_pending_products'),
    path('products/selected/', views.farmer_selected_products, name='farmer_selected_products'),
    path('products/<int:product_id>/vendor-selections/', views.farmer_selected_products_detail,name='farmer_vendor_selections_detail'),
    path('product/delivered/',views.farmer_delivered_products,name='farmer_deliverd_products'),
    
    
    # farmer  Vendor  Selections
    path('vendor-selections',views.farmer_vendor_selections_list,name='farmer_vendor_selection_list'),
    path('vendor-selections/<int:vendor_id>/',views.farmer_vendor_selection_details,name='farmer_vednor_selection_details'),
    
    # Finance
    path('wallet/',views.farmer_wallet,name='farmer_wallet'),
    path('cancel-payout/<int:request_id>/',views.farmer_cancel_payout_request,name='farmer_cancel_payout_request'),
    path('request-payout/',views.farmer_request_payout,name='farmer_request_payout'),
    path('transaction-history/',views.farmer_transaction_history,name='farmer_transaction_history'),
    
    # Sales analysis
    path('sales-analysis/',views.farmer_sales_analysis,name='farmer_sales_analaysis'),
    
    # Notifications
    path('notifications/', views.farmer_notifications, name='farmer_notifications'),
    path('notifications/read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    
    # Farmer Settings
    path('farmer-settings/',views.farmer_settings,name='farmer_settings'),
    
    # Change Password
    path('farmer-change-password/', views.farmer_change_password, name='farmer_change_password'),

]
 
    


