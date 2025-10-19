from django.shortcuts import render
from django.views import View
from .models import * 
from django.contrib import messages
from django.db import transaction
from .utils import pagination,get_invoice

from django.utils.translation import gettext_lazy as _

import datetime

import pdfkit

from django.contrib.auth.decorators import login_required

from django.template.loader import get_template

from django.contrib.auth.mixins import LoginRequiredMixin

from django.http import HttpResponse

from .docarators import *

from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from .forms import AdminCreationForm

from django.db.models import Count, Sum, Avg
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Invoice, Customer
from django.utils import timezone
from datetime import timedelta


# Create your views here.

class HomeView( loginRequiredSuperuserMixim,View):
    """ Main view """

    templates_name = 'index.html'

    invoices = Invoice.objects.select_related('customer', 'save_by').all().order_by('-invoice_date_time')

    context = {
        'invoices': invoices
    }

    def get(self, request, *args, **kwags):

        items = pagination(request, self.invoices)

        self.context['invoices'] = items

        return render(request, self.templates_name, self.context)


    def post(self, request, *args, **kwagrs):

        # modify an invoice

        if request.POST.get('id_modified'):

            paid = request.POST.get('modified')

            try: 

                obj = Invoice.objects.get(id=request.POST.get('id_modified'))

                if paid == 'True':

                    obj.paid = True

                else:

                    obj.paid = False 

                obj.save() 

                messages.success(request,  _("Change made successfully.")) 

            except Exception as e:   

                messages.error(request, f"Sorry, the following error has occured {e}.")      

        # deleting an invoice    

        if request.POST.get('id_supprimer'):

            try:

                obj = Invoice.objects.get(pk=request.POST.get('id_supprimer'))

                obj.delete()

                messages.success(request, _("The deletion was successful."))   

            except Exception as e:

                messages.error(request, f"Sorry, the following error has occured {e}.")      

        items = pagination(request, self.invoices)

        self.context['invoices'] = items

        return render(request, self.templates_name, self.context)    


class AddCustomerView(loginRequiredSuperuserMixim,View):
    """add new customer """

    template_name = 'add_customer.html'

    def get(self, request, *args, **kwargs):
        
        return render(request,self.template_name)
    
    def post(self, request, *args, **kwargs):

        data = {
            'name': request.POST.get('name'),
            'email': request.POST.get('email'),
            'phone': request.POST.get('phone'),
            'address': request.POST.get('address'),
            'sex': request.POST.get('sex'),
            'age': request.POST.get('age'),
            'city': request.POST.get('city'),
            'zip_code': request.POST.get('zip'),
            'save_by': request.user
        }
        try:
            created = Customer.objects.create(**data)
            if created:
                messages.success(request, "Customer register successfully")
            else:

             messages.error(request, "sorry, please try again the sent data is corrupt.")

        except Exception as e:

            messages.error(request,f"sorry our system is detecting the following issues{e}")

        return render(request,self.template_name)
    

class AddInvoiceView(loginRequiredSuperuserMixim,View):
    """ add a new invoice view """

    template_name = 'add_invoice.html'

    customers = Customer.objects.select_related('save_by').all()

    context = {
        'customers': customers
    }

    def get(self, request, *args, **kwagrs):
        return render(request, self.template_name, self.context)
    

    @transaction.atomic()
    def post(self, request, *args, **kwagrs):

        items = []

        try:

            customer = request.POST.get('customer')

            type = request.POST.get('invoice_type')

            articles = request.POST.getlist('article')

            qties = request.POST.getlist('qty')

            units = request.POST.getlist('unit')

            total_a = request.POST.getlist('total-a')

            total = request.POST.get('total')

            comment = request.POST.get('comments')

            invoice_object = {

                'customer_id':customer,
                'save_by': request.user,
                'total':total,
                'invoice_type':type,
                'comments': comment,
            }

            invoice = Invoice.objects.create(**invoice_object)

            for index, article in enumerate(articles):

                data = Article(
                    invoice_id = invoice.id,
                    name = article,
                    quantity = qties[index],
                    unit_price = units[index],
                    total = total_a[index]
                )
                
                items.append(data)

            created = Article.objects.bulk_create(items)
            if created:
                messages.success(request,"data saved successfully")
            else:
                messages.error(request,"sorry, please try again  the sent data corrupt")


        except Exception as e:
            messages.error(request, f"sorry the following error has occured {e}.")

        return render(request, self.template_name, self.context)

    

class InvoiceVisualizationView(loginRequiredSuperuserMixim,View):
    """ this view helps to visualize the invoice """

    template_name = 'invoice.html'

    def get(self, request, *args, **kwargs):

        pk = kwargs.get('pk')
        
        context = get_invoice(pk)

      
        return render(request, self.template_name, context)
    
@superuser_required
def get_invoice_pdf(request, *args, **Kwargs):

    """ generate pdf file from html file """

    pk = Kwargs.get('pk')

    context = get_invoice(pk)

    context['date'] = datetime.datetime.today()

    template = get_template('invoice-pdf.html')

    html = template.render(context)

    #options

    options = {
        'page-size': 'letter',
        'encoding':'UTF-8',
        'enable-local-file-access': '',
        'margin-top': '0mm',
        'margin-right': '0mm',
        'margin-bottom': '0mm',
        'margin-left': '0mm',


    }

    #pdf

    pdf = pdfkit.from_string(html, False, options)

    response = HttpResponse(pdf, content_type= 'application/pdf')

    response['Content-Disposition'] = "attachement"

    return response

def add_admin(request):
    if request.method == 'POST':
        form = AdminCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.is_staff = True
            user.is_superuser = True
            user.save()
            messages.success(request, "Admin user created successfully.")
            return redirect('home')
    else:
        form = AdminCreationForm()

    return render(request, 'add_admin.html', {'form': form})

# Optionnel : restreindre l’accès selon rôle
@login_required
@user_passes_test(lambda u: u.is_staff)  # par exemple
def statistics_view(request):
    # Récupérer filtres depuis GET
    date_from = request.GET.get('from')  # ex: "2025-01-01"
    date_to = request.GET.get('to')      # ex: "2025-12-31"
    invoice_type = request.GET.get('invoice_type')  # ex: "I", "P", etc.

    invoices = Invoice.objects.all()

    if date_from:
        invoices = invoices.filter(invoice_date_time__date__gte=date_from)
    if date_to:
        invoices = invoices.filter(invoice_date_time__date__lte=date_to)
    if invoice_type:
        invoices = invoices.filter(invoice_type=invoice_type)

    # KPIs
    total_customers = Customer.objects.count()
    total_invoices = invoices.count()
    paid_invoices = invoices.filter(paid=True).count()
    unpaid_invoices = invoices.filter(paid=False).count()
    total_amount = invoices.aggregate(total=Sum('total'))['total'] or 0
    average_amount = invoices.aggregate(avg=Avg('total'))['avg'] or 0

    # Répartition par type
    by_type = invoices.values('invoice_type').annotate(count=Count('id'))

    # Évolution mois par mois pour montant facturé
    # On suppose qu’on veut les 12 derniers mois, ou ceux de la période
    # Exemple : grouper par mois
    from django.db.models.functions import TruncMonth
    monthly = invoices.annotate(month=TruncMonth('invoice_date_time')).values('month').annotate(
        monthly_sum=Sum('total'),
        monthly_count=Count('id')
    ).order_by('month')

    context = {
        'total_customers': total_customers,
        'total_invoices': total_invoices,
        'paid_invoices': paid_invoices,
        'unpaid_invoices': unpaid_invoices,
        'total_amount': total_amount,
        'average_amount': average_amount,
        'by_type': by_type,
        'monthly': monthly,
        # pour garder les filtres dans le template
        'date_from': date_from,
        'date_to': date_to,
        'invoice_type': invoice_type,
    }

    return render(request, 'statistics.html', context)