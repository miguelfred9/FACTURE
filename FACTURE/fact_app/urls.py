from django.urls import path
from . import views
from .views import statistics_view

urlpatterns  = [
    path('', views.HomeView.as_view(), name='home'),
    path('add-customer',views.AddCustomerView.as_view(), name='add-customer'),
    path('add-invoice', views.AddInvoiceView.as_view(), name='add-invoice'),

    path('view-invoice/<int:pk>', views.InvoiceVisualizationView.as_view(), name='view-invoice'),

    path('invoice-pdf/<int:pk>', views.get_invoice_pdf, name="invoice-pdf"),

    path('add-admin/', views.add_admin, name='add-admin'),

    path('statistics/', statistics_view, name='statistics'),
]
