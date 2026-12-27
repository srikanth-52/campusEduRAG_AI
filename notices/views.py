from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Notice

def notice_list_view(request):
    category = request.GET.get('cat')
    search = request.GET.get('q')

    notices = Notice.objects.filter(is_active=True)
    if category:
        notices = notices.filter(category=category)
    if search:
        notices = notices.filter(title__icontains=search)

    return render(request, 'notices/list.html', {
        'notices': notices,
        'categories': Notice.CATEGORY_CHOICES,
        'selected_cat': category,
        'search': search,
    })

def notice_detail_view(request, pk):
    notice = get_object_or_404(Notice, pk=pk, is_active=True)
    return render(request, 'notices/detail.html', {'notice': notice})
