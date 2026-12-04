import json
import random
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Notification, Project, Profile, Message, UserSettings, Event



@login_required(login_url='login')
def home(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)
    projects = Project.objects.filter(user=request.user)
    messages_count = Message.objects.filter(recipient=request.user, is_read=False).count()
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    notifications = Notification.objects.filter(user=request.user)
    context = {
        'profile': profile,
        'user_settings': user_settings,
        'projects': projects,
        'projects_count': projects.count(),
        'messages_count': messages_count,
        'unread_count': notifications.filter(is_read=False).count(),
        'unread_count': unread_count,
        'notification' : notifications,
    }
    return render(request, 'home.html', context)


def signup_view(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        middle_name = request.POST.get('middle_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if User.objects.filter(email=email).exists():
            messages.error(request, "An account with this email already exists.")
            return redirect('signup')

        # Create inactive user until email is verified
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_active=False
        )

        # Save optional middle name on Profile
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.middle_name = middle_name
        profile.save()

        
                # Generate a 6-digit verification code and store in session
        code = str(random.randint(100000, 999999))
        print(f"\n=== VERIFICATION CODE FOR {email}: {code} ===\n")
        request.session['verification_code'] = code
        request.session['verifying_user_id'] = user.id


        # Send the email (prints in VS Code terminal during development)
        try:
            send_mail(
                subject='Your EnterpriseJM Verification Code',
                message=f'Hi {first_name or email},\n\nYour 6-digit verification code is: {code}',
                from_email=None,  # Uses DEFAULT_FROM_EMAIL from settings.py
                recipient_list=[user.email],
                fail_silently=False,
            )
            return redirect('verify_email')
        except Exception as e:
            user.delete()  # Remove unverified user so they can try again cleanly
            messages.error(request, f"Could not send verification email: {e}")
            return redirect('signup')

 


def verify_email_view(request):
    user_id = request.session.get('verifying_user_id')
    if not user_id:
        return redirect('signup')

    if request.method == 'POST':
        entered_code = request.POST.get('code', '').strip()
        saved_code = request.session.get('verification_code')

        if entered_code == saved_code:
            user = User.objects.get(id=user_id)
            user.is_active = True
            user.save()

            del request.session['verification_code']
            del request.session['verifying_user_id']
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Invalid verification code. Please try again.')

    return render(request, 'verify_email.html')


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# ==========================================
# NOTIFICATIONS API
# ==========================================

@login_required
def get_notifications(request):
    notifs = Notification.objects.filter(user=request.user)
    data = [
        {
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'unread': not n.is_read,
            'time': n.created_at.strftime('%I:%M %p')
        }
        for n in notifs
    ]
    return JsonResponse({'notifications': data})


@login_required
@require_POST
def mark_notification_read(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, user=request.user)
    notif.is_read = True
    notif.save()

    # If this single notification came from a message, mark that message as read too
    if notif.title.startswith("New Message from"):
        msg = Message.objects.filter(
            recipient=request.user,
            subject=notif.message,
            is_read=False
        ).first()
        if msg:
            msg.is_read = True
            msg.save()

    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    Message.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def delete_notification(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, user=request.user)
    notif.delete()
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def create_notification(request):
    data = json.loads(request.body)
    notif = Notification.objects.create(
        user=request.user,
        title=data.get('title', 'New Alert'),
        message=data.get('message', '')
    )
    return JsonResponse({
        'id': notif.id,
        'title': notif.title,
        'message': notif.message,
        'unread': True,
        'time': notif.created_at.strftime('%I:%M %p')
    })


# ==========================================
# PROJECTS
# ==========================================

@login_required
@require_POST
def create_project(request):
    name = request.POST.get('name', '').strip()
    description = request.POST.get('description', '').strip()

    if name:
        Project.objects.create(
            user=request.user,
            name=name,
            description=description
        )
        Notification.objects.create(
            user=request.user,
            title="New Project Created",
            message=f'Your project "{name}" has been added to your dashboard.'
        )

    return redirect('home')


@login_required
@require_POST
def toggle_project_status(request, project_id):
    project = get_object_or_404(Project, id=project_id, user=request.user)
    project.status = 'Completed' if project.status == 'In Progress' else 'In Progress'
    project.save()

    Notification.objects.create(
        user=request.user,
        title="Project Status Updated",
        message=f'"{project.name}" is now marked as {project.status}.'
    )
    return redirect('home')


@login_required
@require_POST
def delete_project(request, project_id):
    project = get_object_or_404(Project, id=project_id, user=request.user)
    project_name = project.name
    project.delete()

    Notification.objects.create(
        user=request.user,
        title="Project Deleted",
        message=f'You deleted the project "{project_name}".'
    )
    return redirect('home')


# ==========================================
# PROFILE, MESSAGES & SETTINGS
# ==========================================

@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)
    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.email = request.POST.get('email', request.user.email).strip().lower()
            request.user.save()

            profile.middle_name = request.POST.get('middle_name', '').strip()
            profile.phone = request.POST.get('phone', '').strip()
            profile.bio = request.POST.get('bio', '').strip()

            if 'avatar' in request.FILES:
                profile.avatar = request.FILES['avatar']
            profile.save()

            Notification.objects.create(
                user=request.user,
                title="Profile Updated",
                message="Your name, email, and profile details were saved."
            )
            messages.success(request, "Profile updated successfully!")
            return redirect('profile')

        elif action == 'change_password':
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)

                Notification.objects.create(
                    user=request.user,
                    title="Security Alert",
                    message="Your account password was changed successfully."
                )
                messages.success(request, "Password changed successfully!")
                return redirect('profile')

    return render(request, 'profile.html', {
        'profile': profile,
        'user_settings': user_settings,
        'password_form': password_form,
    })


@login_required
def messages_view(request):
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        recipient_username = request.POST.get('recipient', '').strip()
        subject = request.POST.get('subject', '').strip()
        body = request.POST.get('body', '').strip()

        recipient = User.objects.filter(username=recipient_username).first()
        if recipient and subject and body:
            Message.objects.create(
                sender=request.user,
                               recipient=recipient,
                subject=subject,
                body=body
            )
            Notification.objects.create(
                user=recipient,
                title=f"New Message from {request.user.first_name or request.user.username}",
                message=subject
            )
            messages.success(request, f"Message sent to {recipient.username}!")
            return redirect('messages_page')
        else:
            messages.error(request, "User not found or fields were empty.")

    inbox = Message.objects.filter(recipient=request.user)
    inbox.filter(is_read=False).update(is_read=True)
    users = User.objects.exclude(id=request.user.id)

    return render(request, 'messages.html', {
        'inbox': inbox,
        'users': users,
        'user_settings': user_settings,
    })


@login_required
def settings_view(request):
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_settings.dark_mode = request.POST.get('dark_mode') == 'on'
        user_settings.email_notifications = request.POST.get('email_notifications') == 'on'
        user_settings.project_alerts = request.POST.get('project_alerts') == 'on'
        user_settings.save()

        Notification.objects.create(
            user=request.user,
            title="Settings Saved",
            message="Your EnterpriseJM workspace preferences were updated."
        )
        messages.success(request, "Settings saved successfully!")
        return redirect('settings_page')

    return render(request, 'settings.html', {'user_settings': user_settings})
@login_required
def analytics_view(request):
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)
    projects = Project.objects.filter(user=request.user)

    total_projects = projects.count()
    completed_projects = projects.filter(status='Completed').count()
    in_progress_projects = projects.filter(status='In Progress').count()

    # Calculate completion percentage safely
    completion_rate = round((completed_projects / total_projects) * 100) if total_projects > 0 else 0

    total_messages = Message.objects.filter(recipient=request.user).count()
    unread_messages = Message.objects.filter(recipient=request.user, is_read=False).count()
    upcoming_events = Event.objects.filter(user=request.user).count()

    return render(request, 'analytics.html', {
        'user_settings': user_settings,
        'total_projects': total_projects,
        'completed_projects': completed_projects,
        'in_progress_projects': in_progress_projects,
        'completion_rate': completion_rate,
        'total_messages': total_messages,
        'unread_messages': unread_messages,
        'upcoming_events': upcoming_events,
    })


@login_required
def calendar_view(request):
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_event':
            title = request.POST.get('title', '').strip()
            event_date = request.POST.get('event_date')
            event_time = request.POST.get('event_time') or None
            notes = request.POST.get('notes', '').strip()

            if title and event_date:
                Event.objects.create(
                    user=request.user,
                    title=title,
                    event_date=event_date,
                    event_time=event_time,
                    notes=notes
                )
                Notification.objects.create(
                    user=request.user,
                    title="Event Scheduled",
                    message=f'"{title}" added to your calendar for {event_date}.'
                )
                messages.success(request, "Event added to your schedule!")
            return redirect('calendar_page')

        elif action == 'delete_event':
            event_id = request.POST.get('event_id')
            event = get_object_or_404(Event, id=event_id, user=request.user)
            event.delete()
            messages.success(request, "Event removed.")
            return redirect('calendar_page')

    events = Event.objects.filter(user=request.user)
    return render(request, 'calendar.html', {
        'user_settings': user_settings,
        'events': events,
    })
@login_required
def projects_view(request):
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')

        # 1. Create a new project
        if action == 'create':
            name = request.POST.get('name', '').strip()
            description = request.POST.get('description', '').strip()
            if name:
                Project.objects.create(
                    user=request.user,
                    name=name,
                    description=description
                )
                Notification.objects.create(
                    user=request.user,
                    title="New Project Created",
                    message=f'Your project "{name}" has been added.'
                )
                messages.success(request, f'Project "{name}" created!')
            return redirect('projects_page')

        # 2. Toggle project status
        elif action == 'toggle':
            project_id = request.POST.get('project_id')
            project = get_object_or_404(Project, id=project_id, user=request.user)
            project.status = 'Completed' if project.status == 'In Progress' else 'In Progress'
            project.save()

            Notification.objects.create(
                user=request.user,
                title="Project Status Updated",
                message=f'"{project.name}" is now marked as {project.status}.'
            )
            return redirect('projects_page')

        # 3. Delete a project
        elif action == 'delete':
            project_id = request.POST.get('project_id')
            project = get_object_or_404(Project, id=project_id, user=request.user)
            project_name = project.name
            project.delete()

            Notification.objects.create(
                user=request.user,
                title="Project Deleted",
                message=f'You deleted the project "{project_name}".'
            )
            messages.success(request, f'Project "{project_name}" deleted.')
            return redirect('projects_page')

    projects = Project.objects.filter(user=request.user)
    return render(request, 'project.html', {
        'projects': projects,
        'projects_count': projects.count(),
        'user_settings': user_settings,
    })



