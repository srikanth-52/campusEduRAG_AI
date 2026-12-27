from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Max
from django.db.models.functions import Coalesce
from django.utils import timezone
from accounts.models import User
from .models import Message
from .forms import ComposeMessageForm, QuickReplyForm

@login_required
def inbox_view(request):
    """Inbox listing all conversation threads received by or active for the user."""
    user = request.user
    
    # 1. Base criteria for root messages or replied threads:
    # A thread belongs in user's inbox if:
    # - User was the direct recipient of root message
    # - OR root message is addressed to 'ADMIN' and user is admin
    # - OR user received any replies in the thread
    if user.is_admin_role or user.is_superuser:
        received_root_q = Q(recipient=user) | Q(recipient_role='ADMIN')
        replied_to_user_thread_ids = Message.objects.filter(
            Q(recipient=user) | Q(recipient_role='ADMIN'),
            parent_message__isnull=False
        ).values_list('parent_message_id', flat=True)
    else:
        received_root_q = Q(recipient=user)
        replied_to_user_thread_ids = Message.objects.filter(
            recipient=user,
            parent_message__isnull=False
        ).values_list('parent_message_id', flat=True)

    threads = Message.objects.filter(
        (received_root_q & Q(parent_message__isnull=True)) |
        Q(id__in=replied_to_user_thread_ids)
    ).distinct()

    # Annotate with latest activity time (latest reply or root created_at)
    threads = threads.annotate(
        latest_activity=Coalesce(Max('replies__created_at'), 'created_at')
    ).order_by('-latest_activity')

    # Filters
    category_filter = request.GET.get('category')
    status_filter = request.GET.get('status')
    query = request.GET.get('q')

    if category_filter:
        threads = threads.filter(category=category_filter)
    if query:
        threads = threads.filter(
            Q(subject__icontains=query) |
            Q(body__icontains=query) |
            Q(sender__first_name__icontains=query) |
            Q(sender__last_name__icontains=query) |
            Q(sender__username__icontains=query) |
            Q(replies__body__icontains=query)
        ).distinct()

    # Enrich thread items with latest reply, other party, unread status
    enriched_threads = []
    total_unread_count = 0

    for t in threads:
        all_replies = list(t.replies.select_related('sender', 'recipient').order_by('created_at'))
        latest_msg = all_replies[-1] if all_replies else t
        
        # Determine other party
        if t.sender == user:
            other_party = t.recipient
        else:
            other_party = t.sender

        # Check if there are unread messages for this user in this thread
        if user.is_admin_role or user.is_superuser:
            unread_in_thread = (not t.is_read and (t.recipient == user or t.recipient_role == 'ADMIN')) or any(
                not r.is_read and (r.recipient == user or r.recipient_role == 'ADMIN') for r in all_replies
            )
        else:
            unread_in_thread = (not t.is_read and t.recipient == user) or any(
                not r.is_read and r.recipient == user for r in all_replies
            )

        if unread_in_thread:
            total_unread_count += 1

        if status_filter == 'unread' and not unread_in_thread:
            continue

        enriched_threads.append({
            'thread': t,
            'latest_msg': latest_msg,
            'replies_count': len(all_replies),
            'other_party': other_party,
            'has_unread': unread_in_thread,
            'is_latest_from_me': (latest_msg.sender == user),
        })

    context = {
        'enriched_threads': enriched_threads,
        'unread_count': total_unread_count,
        'selected_category': category_filter,
        'selected_status': status_filter,
        'query': query,
        'category_choices': Message.CATEGORY_CHOICES,
        'active_tab': 'inbox',
    }
    return render(request, 'communication/inbox.html', context)

@login_required
def sent_view(request):
    """Outbox listing all conversation threads initiated or replied to by the user."""
    user = request.user
    
    # Threads where user sent root message OR sent any replies
    user_sent_reply_thread_ids = Message.objects.filter(
        sender=user, parent_message__isnull=False
    ).values_list('parent_message_id', flat=True)

    threads = Message.objects.filter(
        Q(sender=user, parent_message__isnull=True) |
        Q(id__in=user_sent_reply_thread_ids)
    ).distinct()

    threads = threads.annotate(
        latest_activity=Coalesce(Max('replies__created_at'), 'created_at')
    ).order_by('-latest_activity')

    category_filter = request.GET.get('category')
    query = request.GET.get('q')

    if category_filter:
        threads = threads.filter(category=category_filter)
    if query:
        threads = threads.filter(
            Q(subject__icontains=query) |
            Q(body__icontains=query) |
            Q(recipient__first_name__icontains=query) |
            Q(recipient__last_name__icontains=query) |
            Q(recipient__username__icontains=query)
        ).distinct()

    enriched_sent = []
    for t in threads:
        all_replies = list(t.replies.select_related('sender', 'recipient').order_by('created_at'))
        latest_msg = all_replies[-1] if all_replies else t
        other_party = t.recipient if t.sender == user else t.sender

        enriched_sent.append({
            'thread': t,
            'latest_msg': latest_msg,
            'replies_count': len(all_replies),
            'other_party': other_party,
            'is_latest_from_me': (latest_msg.sender == user),
        })

    context = {
        'enriched_sent': enriched_sent,
        'selected_category': category_filter,
        'query': query,
        'category_choices': Message.CATEGORY_CHOICES,
        'active_tab': 'sent',
    }
    return render(request, 'communication/sent.html', context)

@login_required
def compose_view(request):
    """Compose new message with role-based routing."""
    user = request.user
    recipient_id = request.GET.get('to')
    initial_category = request.GET.get('cat', 'GENERAL')

    if request.method == 'POST':
        form = ComposeMessageForm(request.POST, request.FILES, sender=user)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = user
            target_user_id = form.cleaned_data['recipient_user']
            
            target_user = get_object_or_404(User, id=target_user_id)
            msg.recipient = target_user
            msg.recipient_role = target_user.role
            
            # Link department if applicable
            if hasattr(target_user, 'student_profile'):
                msg.department = target_user.student_profile.department
            elif hasattr(target_user, 'faculty_profile'):
                msg.department = target_user.faculty_profile.department

            msg.save()
            messages.success(request, f"Message '{msg.subject}' sent successfully to {target_user.display_name} ({target_user.get_role_display()}).")
            return redirect('communication:sent')
        else:
            messages.error(request, "Please correct the errors in your message form.")
    else:
        initial_data = {'category': initial_category}
        if recipient_id:
            initial_data['recipient_user'] = str(recipient_id)
        form = ComposeMessageForm(sender=user, initial=initial_data)

    context = {
        'form': form,
        'active_tab': 'compose',
    }
    return render(request, 'communication/compose.html', context)

@login_required
def message_detail_view(request, message_id):
    """View full threaded conversation and handle reply / reply-backs."""
    user = request.user
    msg = get_object_or_404(
        Message.objects.select_related('sender', 'recipient', 'department'),
        id=message_id
    )

    # Root message in thread
    root_msg = msg.parent_message or msg

    # Permission check: must be sender, recipient, reply participant, or admin
    is_sender = (root_msg.sender == user)
    is_recipient = (root_msg.recipient == user or (user.is_admin_role and root_msg.recipient_role == 'ADMIN'))
    is_reply_participant = root_msg.replies.filter(Q(sender=user) | Q(recipient=user)).exists()
    
    if not (is_sender or is_recipient or is_reply_participant or user.is_admin_role or user.is_superuser):
        messages.error(request, "You do not have permission to view this message.")
        return redirect('communication:inbox')

    # Mark root message as read if current user is recipient/admin
    if (root_msg.recipient == user or (user.is_admin_role and root_msg.recipient_role == 'ADMIN')) and not root_msg.is_read:
        root_msg.mark_as_read()

    # Mark all unread incoming replies for this user as read
    if user.is_admin_role or user.is_superuser:
        root_msg.replies.filter(
            Q(recipient=user) | Q(recipient_role='ADMIN')
        ).filter(is_read=False).update(is_read=True)
    else:
        root_msg.replies.filter(recipient=user, is_read=False).update(is_read=True)

    # Determine target recipient for reply / reply back
    if root_msg.sender != user:
        target_recipient = root_msg.sender
    else:
        # If user is the original sender: target is root recipient or sender of last incoming reply
        target_recipient = root_msg.recipient
        if not target_recipient:
            last_other_reply = root_msg.replies.exclude(sender=user).order_by('-created_at').first()
            if last_other_reply:
                target_recipient = last_other_reply.sender
            else:
                target_recipient = User.objects.filter(role='ADMIN').first() or User.objects.filter(is_superuser=True).first()

    # Handle reply / reply-back submission
    if request.method == 'POST':
        reply_form = QuickReplyForm(request.POST, request.FILES)
        if reply_form.is_valid():
            reply = Message.objects.create(
                sender=user,
                recipient=target_recipient,
                recipient_role=target_recipient.role if target_recipient else 'ADMIN',
                category=root_msg.category,
                subject=f"Re: {root_msg.subject}",
                body=reply_form.cleaned_data['body'],
                attachment=reply_form.cleaned_data.get('attachment'),
                parent_message=root_msg,
                department=root_msg.department
            )
            messages.success(request, f"Reply sent to {target_recipient.display_name if target_recipient else 'Admin'}.")
            return redirect('communication:detail', message_id=root_msg.id)
    else:
        reply_form = QuickReplyForm()

    replies = root_msg.replies.select_related('sender', 'recipient').order_by('created_at')

    # Determine other party display for banner
    if root_msg.sender == user:
        other_party = target_recipient or root_msg.recipient
    else:
        other_party = root_msg.sender

    context = {
        'root_message': root_msg,
        'replies': replies,
        'reply_form': reply_form,
        'target_recipient': target_recipient,
        'other_party': other_party,
        'total_count': 1 + replies.count(),
        'active_tab': 'inbox',
    }
    return render(request, 'communication/detail.html', context)

@login_required
def delete_message_view(request, message_id):
    """Delete message or entire thread."""
    user = request.user
    msg = get_object_or_404(Message, id=message_id)

    if msg.sender == user or msg.recipient == user or user.is_admin_role or user.is_superuser:
        subject = msg.subject
        msg.delete()
        messages.success(request, f"Message thread '{subject}' deleted.")
    else:
        messages.error(request, "You do not have permission to delete this message.")

    return redirect('communication:inbox')

