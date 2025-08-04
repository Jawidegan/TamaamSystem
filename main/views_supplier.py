from django.shortcuts import render, get_object_or_404, redirect
from .models import Supplier
from .forms_supplier import SupplierUpdateForm
from django.contrib import messages


def supplier_update(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierUpdateForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier updated successfully!')
            return redirect('supplier_list')
    else:
        form = SupplierUpdateForm(instance=supplier)
    return render(request, 'main/supplier_update.html', {'form': form, 'supplier': supplier})
