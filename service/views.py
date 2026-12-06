from django.contrib import messages
from django.shortcuts import render,redirect
from .forms import  LoginForm, RegistrationForm
from .models import User
from django.contrib.auth.hashers import make_password
from django.contrib.auth.hashers import check_password
from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.contrib.auth.hashers import make_password

# Create your views here.
def register(request):
    if  request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            User.objects.create(
                first_name = form.cleaned_data['first_name'],
                last_name = form.cleaned_data['last_name'],
                email =form.cleaned_data['email'],
                password = make_password(form.cleaned_data['password'])
            )
            messages.success(request,'Account created successfully!')
            return redirect('register')
    else:
            form = RegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})
def login(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
                email = form.cleaned_data['email']
                password = form.cleaned_data['password']
                try:
                 user = User.objects.get(email=email)
                 if check_password(password, user.password):
                      request.session['user_id'] = user.id
                      messages.success(request, 'Login successful!')
                      return redirect('home')
                 else:
                      messages.error(request, 'Invalid password.')
                except User.DoesNotExist:
                 messages.error(request, 'User with this email does not exist.')

    else:
            form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})
def home(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')
    return render(request, 'accounts/home.html', {'user': user})
def logout(request):
    if request.method == 'POST':
        request.session.flush()
        return redirect('login')
    return render(request, 'accounts/home.html')

def forgot_password(request):

    if request.method == "POST":

        email = request.POST.get("email")

        user = User.objects.filter(email=email).first()

        if user:

            # Create a secure token containing the user ID
            # and current password hash.
            token = signing.dumps(
                {
                    "user_id": user.id,
                    "password": user.password
                },
                salt="password-reset"
            )

            
            reset_path = reverse( "reset_password", kwargs={"token": token})

            reset_link = request.build_absolute_uri(reset_path)

            # Send reset email
            send_mail(
                subject="Password Reset Request",
                message=f"""
Hello {user.first_name},

You requested a password reset.

Click the link below to reset your password:

{reset_link}

This link expires in 15 minutes.

If you did not request this, ignore this email.
                """,
                from_email=None,
                recipient_list=[user.email],
                fail_silently=False
            )

        # Same message whether account exists or not
        return render(
            request,
            "accounts/forgot_password.html",
            {
                "success": "If an account exists with that email, a reset link has been sent."
            }
        )

    return render(request, "accounts/forgot_password.html")

def reset_password(request, token):

    try:
        # Decode the token to get user ID and password hash
        data = signing.loads(token, salt="password-reset", max_age=900)  
        

        user = User.objects.get(id=data["user_id"])

        # Check if the password hash matches
        if user.password !=data["password"]:
            raise ValueError("Invalid token")

    except (signing.BadSignature, signing.SignatureExpired, User.DoesNotExist, ValueError):
        return render(request, "accounts/reset_password.html", {"error": "Invalid or expired token."})

    if request.method == "POST":
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")

        if not new_password or len(new_password) < 8:
            return render(request, "accounts/reset_password.html", {"error": "Password must be at least 8 characters long."})
        if new_password != confirm_password:
            return render(request, "accounts/reset_password.html", {"error": "Passwords do not match."})
        user.password = make_password(new_password)
        user.save(update_fields=["password"])
        return render(request, "accounts/reset_password.html", {"success": "Password has been reset successfully."})
    return render(request, "accounts/reset_password.html")
