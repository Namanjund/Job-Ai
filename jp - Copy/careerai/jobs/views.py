from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .recommendation import recommend_jobs
from django.contrib.auth.decorators import login_required
from .models import SavedJob
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from .models import AppliedJob
from .models import Post
from .models import Like
from .models import Comment
from .models import AppliedJob, Profile


# ---------------- HOME ----------------
def home(request):
    print("🔥 HOME VIEW HIT")   # 👈 ADD THIS

    jobs = []

    if request.method == "POST":
        print("🔥 POST REQUEST RECEIVED")   # 👈 ADD THIS

        skills = request.POST.get("skills", "")
        location = request.POST.get("location", "")

        print("SKILLS:", skills)   # 👈 ADD THIS

        jobs = recommend_jobs(skills, location)

    return render(request, "home.html", {"jobs": jobs})


# ---------------- LOGIN ----------------
from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.contrib.auth.models import User

def login_view(request):
    error = None

    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        user = None

        # 🔍 Get user by email
        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(
                request,
                username=user_obj.username,
                password=password
            )
        except User.DoesNotExist:
            user = None

        if user is not None:
            login(request, user)

            # 🔥 Redirect logic
            if hasattr(user, "profile") and user.profile.is_company:
                return redirect('recruiter_dashboard')  # 🧑‍💼 recruiter
            else:
                return redirect('dashboard')  # 👤 normal user ✅ FIXED

        else:
            error = "Invalid email or password"

    return render(request, "login.html", {"error": error})

# ---------------- REGISTER ----------------
def register_view(request):
    error = None

    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")   # ✅ ADD
        password = request.POST.get("password")

        if User.objects.filter(username=username).exists():
            error = "User already exists"
        else:
            User.objects.create_user(
                username=username,
                email=email,   # ✅ SAVE EMAIL
                password=password
            )
            return redirect('login')

    return render(request, "register.html", {"error": error})


# ---------------- LOGOUT ----------------
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def profile_view(request):
    user = request.user

    return render(request, "profile.html", {
        "user": user
    })

@login_required
def saved_jobs(request):
    jobs = SavedJob.objects.filter(user=request.user)

    return render(request, "saved_jobs.html", {
        "jobs": jobs
    })

def save_job(request):
    if request.method == "POST":
        SavedJob.objects.create(
            user=request.user,
            job_title=request.POST.get("job_title"),
            company=request.POST.get("company"),
            location=request.POST.get("location"),
            score=request.POST.get("score"),
        )
    return redirect('home')

def delete_saved_job(request, job_id):
    job = get_object_or_404(SavedJob, id=job_id, user=request.user)
    job.delete()
    return redirect('saved_jobs')

@login_required
def apply_job(request):
    if request.method == "POST":
        AppliedJob.objects.create(
            user=request.user,
            job_title=request.POST.get("job_title"),
            company=request.POST.get("company"),
            location=request.POST.get("location"),
        )
    return redirect("home")

@login_required
def my_applications(request):
    apps = AppliedJob.objects.filter(user=request.user)
    return render(request, "applications.html", {"apps": apps})

@login_required
def applied_jobs(request):
    jobs = AppliedJob.objects.filter(user=request.user).order_by('-applied_at')
    return render(request, "applied_jobs.html", {"jobs": jobs})


@login_required
def dashboard(request):
    return render(request, "dashboard.html")


@login_required
def posts(request):
    if request.method == "POST":
        Post.objects.create(
            user=request.user,
            content=request.POST.get("content")
        )
        return redirect('posts')

    all_posts = Post.objects.all().order_by('-created_at')
    return render(request, "posts.html", {"posts": all_posts})

@login_required
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    like, created = Like.objects.get_or_create(user=request.user, post=post)

    if not created:
        like.delete()  # unlike if already liked

    return redirect('posts')

from .models import Comment

@login_required
def add_comment(request, post_id):
    if request.method == "POST":
        post = Post.objects.get(id=post_id)
        content = request.POST.get("content")

        if content:
            Comment.objects.create(
                user=request.user,
                post=post,
                content=content
            )

    return redirect('posts')

# ✅ DELETE POST
@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    post.delete()
    return redirect('posts')


# ✅ EDIT POST
@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)

    if request.method == "POST":
        content = request.POST.get("content")
        if content:
            post.content = content
            post.save()
            return redirect('posts')

    return render(request, "edit_post.html", {"post": post})


@login_required
def edit_profile(request):
    profile = request.user.profile

    if request.method == "POST":
        profile.bio = request.POST.get("bio")
        profile.skills = request.POST.get("skills")

        if request.FILES.get("resume"):
            profile.resume = request.FILES.get("resume")

        profile.save()
        return redirect('profile')

    return render(request, "edit_profile.html", {"profile": profile})


@login_required
def delete_applied_job(request, job_id):
    job = get_object_or_404(AppliedJob, id=job_id, user=request.user)

    if request.method == "POST":
        job.delete()

    return redirect('applied_jobs')


@login_required
def delete_saved_job(request, job_id):
    job = get_object_or_404(SavedJob, id=job_id, user=request.user)

    if request.method == "POST":
        job.delete()

    return redirect('saved_jobs')


@login_required
def apply_job(request):
    if request.method == "POST":
        job_title = request.POST.get("job_title")
        company = request.POST.get("company")
        location = request.POST.get("location")

        profile = Profile.objects.get(user=request.user)

        AppliedJob.objects.create(
            user=request.user,
            job_title=job_title,
            company=company,
            location=location,
            resume=profile.resume   # auto attach resume
        )

    return redirect('applied_jobs')


from .models import AppliedJob

def apply_job(request):
    if request.method == "POST":
        AppliedJob.objects.create(
            user=request.user,
            job_title=request.POST.get("job_title"),
            company=request.POST.get("company"),
            location=request.POST.get("location"),
            resume=request.user.profile.resume  # auto attach resume
        )
    return redirect('home')


from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def recruiter_dashboard(request):
    return render(request, "recruiter.html")

@login_required
def update_application_status(request, app_id):
    app = AppliedJob.objects.get(id=app_id)

    if request.method == "POST":
        status = request.POST.get("status")
        app.status = status
        app.save()

    return redirect('recruiter_dashboard')

@login_required
def recruiter_dashboard(request):
    profile = request.user.profile

    # 🚫 block normal users
    if not profile.is_company:
        return redirect('home')

    # ✅ get all applications
    applications = AppliedJob.objects.all().order_by('-applied_at')

    return render(request, "recruiter.html", {
        "applications": applications
    })


# aceept, reject, pending status update view
@login_required
def update_application_status(request, app_id):
    if not request.user.profile.is_company:
        return redirect('home')

    app = AppliedJob.objects.get(id=app_id)

    if request.method == "POST":
        status = request.POST.get("status")
        app.status = status
        app.save()

    return redirect('recruiter_dashboard')

from django.shortcuts import get_object_or_404, redirect
from .models import AppliedJob

def accept_job(request, job_id):
    job = get_object_or_404(AppliedJob, id=job_id)
    job.status = 'accepted'
    job.save()
    return redirect('recruiter_dashboard')

def reject_job(request, job_id):
    job = get_object_or_404(AppliedJob, id=job_id)
    job.status = 'rejected'
    job.save()
    return redirect('recruiter_dashboard')

def update_status(request, app_id):
    if request.method == "POST":
        app = get_object_or_404(AppliedJob, id=app_id)

        status = request.POST.get("status")

        if status in ["accepted", "rejected"]:
            app.status = status
            app.save()

    return redirect("recruiter_dashboard")


@login_required
def recruiter_dashboard(request):
    profile = request.user.profile

    if not profile.is_company:
        return redirect('home')

    applications = AppliedJob.objects.all()

    return render(request, "recruiter.html", {
        "applications": applications
    })