from django.shortcuts import render,redirect
from employee.models import *
from django.contrib import messages
from accounts.models import Account
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login, logout
from django.views.decorators.http import require_POST
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.urls import reverse
from django.conf import settings

User = get_user_model()

def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")
        user = User.objects.filter(email=email).first()

        if user:
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))

            reset_link = request.build_absolute_uri(
                reverse('reset_password', kwargs={'uidb64': uid, 'token': token})
            )

            send_mail(
                subject="Password Reset Request",
                message=f"Click the link below to reset your password:\n\n{reset_link}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
            messages.success(request, "Password reset link has been sent to your email.")
            return redirect('forgot_password')
        else:
            messages.error(request, "No account found with this email address.")

    return render(request, "Authentication/forgot_password.html")


def reset_password(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == "POST":
            new_password = request.POST.get("new_password")
            confirm_password = request.POST.get("confirm_password")

            if new_password != confirm_password:
                messages.error(request, "Passwords do not match.")
                return render(request, "Authentication/reset_password.html", {'uidb64': uidb64, 'token': token})

            user.set_password(new_password)
            user.save()

            messages.success(request, "Your password has been reset successfully. Please log in.")
            return redirect('custom_login')  

        return render(request, "Authentication/reset_password.html", {'uidb64': uidb64, 'token': token})
    else:
        messages.error(request, "The reset link is invalid or has expired.")
        return redirect('forgot_password')


def custom_login(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, "Please enter email and password.")
            return render(request, "Authentication/login.html")

        user = authenticate(
            request,
            email=email,
            password=password
        )

        if user is not None:

            if user.is_active:

                auth_login(request, user)

                if not request.POST.get('remember'):
                    request.session.set_expiry(0)

                return redirect('dashboard')

        messages.error(request, "Invalid email or password.")

    return render(request, "Authentication/login.html")

@login_required(login_url='custom_login')
def dashboard(request):

    user = request.user

    if user.is_superadmin:
        employees = Employee.objects.all()
        departments = Department.objects.all()
        attendance = Attendance.objects.all()
        tasks = Task.objects.all()
        projects = Project.objects.all()

    else:

        employees = Employee.objects.none()
        departments = Department.objects.none()
        attendance = Attendance.objects.none()
        tasks = Task.objects.none()
        projects = Project.objects.none()

        if user.has_perm('your_app.view_employee'):
            employees = Employee.objects.filter(created_by=user)

        if user.has_perm('your_app.view_department'):
            departments = Department.objects.filter(created_by=user)

        if user.has_perm('your_app.view_attendance'):
            attendance = Attendance.objects.filter(created_by=user)

        if user.has_perm('your_app.view_task'):
            tasks = Task.objects.filter(created_by=user)

        if user.has_perm('your_app.view_project'):
            projects = Project.objects.filter(created_by=user)

    context = {
        'departments': departments,
        'employees': employees,
        'attendance': attendance,
        'tasks': tasks,
        'projects': projects,
    }

    return render(request, "dashboard.html", context)

@login_required(login_url='custom_login')
@require_POST
def custom_logout(request):

    logout(request)

    messages.success(request, "You have logged out successfully.")

    return redirect('custom_login')


@login_required(login_url='custom_login')
def add_subuser(request):

    # Check permission
    if not request.user.is_superadmin and not request.user.has_perm(
        'accounts.can_create_subusers'
    ):
        messages.error(request, "You are not authorized.")
        return redirect('dashboard')

    # Get permissions available to the parent
    if request.user.is_superadmin:
        available_permissions = Permission.objects.select_related(
            'content_type'
        ).all()
    else:
        allowed_permissions = request.user.get_all_permissions()

        available_permissions = Permission.objects.select_related(
            'content_type'
        ).filter(
            content_type__app_label__in=[
                p.split('.', 1)[0] for p in allowed_permissions
            ]
        )

        available_permissions = [
            p for p in available_permissions
            if f"{p.content_type.app_label}.{p.codename}"
            in allowed_permissions
        ]

    if request.method == 'POST':

        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        password = request.POST.get('password', '')

        selected_ids = request.POST.getlist('permissions')

        if not all([first_name, last_name, username, email, password]):
            messages.error(request, "Please fill all required fields.")
            return redirect('add_subuser')

        if Account.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return redirect('add_subuser')

        if Account.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect('add_subuser')

        # Validate selected permissions against available permissions
        available_ids = {
            str(permission.id)
            for permission in available_permissions
        }

        if not set(selected_ids).issubset(available_ids):
            messages.error(
                request,
                "You cannot assign permissions you do not possess."
            )
            return redirect('add_subuser')

        selected_permissions = Permission.objects.filter(
            id__in=selected_ids
        )

        with transaction.atomic():

            user = Account.objects.create_user(
                first_name=first_name,
                last_name=last_name,
                username=username,
                email=email,
                password=password
            )

            user.parent = request.user
            user.phone_number = phone_number
            user.is_admin = False
            user.is_staff = False
            user.is_superadmin = False
            user.is_superuser = False
            user.save()

            # Assign selected permissions only
            user.user_permissions.set(selected_permissions)

        messages.success(
            request,
            "Subuser created with selected permissions!"
        )

        return redirect('subuser_list')

    return render(
        request,
        'Authentication/add_subuser.html',
        {
            'permissions': available_permissions
        }
    )



@login_required(login_url='custom_login')
def subuser_list(request):
    if request.user.is_superadmin:
        subusers = Account.objects.filter(
            is_superadmin=False,
            is_superuser=False
        ).select_related('parent').order_by('-date_joined')
    else:
        subusers = Account.objects.filter(
            parent=request.user
        ).select_related('parent').order_by('-date_joined')

    return render(
        request,
        'Authentication/subuser_list.html',
        {'subusers': subusers}
    )

@login_required(login_url='custom_login')
def add_employee(request):
    departments = Department.objects.all()
    context = {
        'departments': departments,
    }
    if request.method == "POST":
        employee_id = request.POST.get('employee_id')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        date_of_birth = request.POST.get('date_of_birth')
        joining_date = request.POST.get('joining_date')
        department_id = request.POST.get('department')
        designation = request.POST.get('designation')
        salary = request.POST.get('salary')
        status = request.POST.get('status')
        department = Department.objects.get(department_id=department_id)
        emp = Employee(employee_id=employee_id,first_name=first_name,last_name=last_name,email=email,phone=phone,
                       date_of_birth=date_of_birth,joining_date=joining_date,department=department,designation=designation,
                       salary=salary,status=status)
        emp.save()
        messages.success(request, "Employee added successfully!")

        return redirect('display_employee')
    return render(request,"employee/add_employee.html",context)

@login_required(login_url='custom_login')
def update_employee(request):
    departments = Department.objects.all()
    context = {
        'departments': departments,
    }
    if request.method == "POST":
        employee_id = request.POST.get('employee_id')
        try:
            emp = Employee.objects.get(employee_id=employee_id)

            emp.first_name = request.POST.get('first_name')
            emp.last_name = request.POST.get('last_name')
            emp.email = request.POST.get('email')
            emp.phone = request.POST.get('phone')
            emp.date_of_birth = request.POST.get('date_of_birth')
            emp.joining_date = request.POST.get('joining_date')

            department_id = request.POST.get('department')
            emp.department = Department.objects.get(
                department_id=department_id
            )

            emp.designation = request.POST.get('designation')
            emp.salary = request.POST.get('salary')
            emp.status = request.POST.get('status')

            emp.save()

            messages.success(request, "Employee updated successfully!")

        except Employee.DoesNotExist:
            messages.error(request, "Employee not found!")

        except Department.DoesNotExist:
            messages.error(request, "Department not found!")

        return redirect('display_employee')

    return render(request,"employee/update_employee.html",context)

@login_required(login_url='custom_login')
def delete_employee(request):
    if request.method == "POST":
        employee_id = request.POST.get('employee_id')
        try:
            emp = Employee.objects.get(employee_id=employee_id)
            emp.delete()
            messages.success(request, "Employee deleted successfully!")
        except Employee.DoesNotExist:
            messages.error(request, "Employee not found!")
        return redirect('display_employee')
        
    return render(request,"employee/delete_employee.html")

@login_required(login_url='custom_login')
def display_employee(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    return render(request,"employee/display_employee.html",context)

@login_required(login_url='custom_login')
def add_department(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    if request.method == "POST":
        department_id = request.POST.get('department_id')
        department_name = request.POST.get('department_name')
        description = request.POST.get('description')
        manager_id = request.POST.get('manager')
        manager = None

        if manager_id:
            manager = Employee.objects.get(employee_id=manager_id)

        department = Department(department_id=department_id,department_name=department_name,description=description,manager=manager)
        department.save()
        messages.success(request, "Department added successfully!")
        
        return redirect('display_department')

    return render(request,"department/add_department.html",context)

@login_required(login_url='custom_login')
def update_department(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    if request.method == "POST":
        department_id = request.POST.get('department_id')
        try:
            department = Department.objects.get(department_id=department_id)

            department.department_name = request.POST.get('department_name')
            department.description = request.POST.get('description')

            manager_id = request.POST.get('manager')

            # Update manager
            if manager_id:
                department.manager = Employee.objects.get(employee_id=manager_id)
            else:
                department.manager = None

            department.save()

            messages.success(request, "Department updated successfully!")

        except Department.DoesNotExist:
            messages.error(request, "Department not found!")

        except Employee.DoesNotExist:
            messages.error(request, "Selected manager not found!")

        return redirect('display_department')

    return render(request,"department/update_department.html",context)

@login_required(login_url='custom_login')
def delete_department(request):
    if request.method == "POST":
        department_id = request.POST.get('department_id')
        try:
            department = Department.objects.get(department_id=department_id)
            department.delete()
            messages.success(request, "Employee deleted successfully!")
        except Department.DoesNotExist:
            messages.error(request, "Department not found!")
        return redirect('display_department')
    
    return render(request,"department/delete_department.html")

@login_required(login_url='custom_login')
def display_department(request):
    departments = Department.objects.all()
    context = {
        'departments': departments,
    }
    return render(request,"department/display_department.html",context)

@login_required(login_url='custom_login')
def add_attendance(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    if request.method == "POST":
        attendance_id = request.POST.get('attendance_id')
        employee_id = request.POST.get('employee')
        date = request.POST.get('date')
        check_in = request.POST.get('check_in')
        check_out = request.POST.get('check_out')
        status = request.POST.get('status')
        employee = Employee.objects.get(employee_id=employee_id)
        attendance = Attendance(attendance_id=attendance_id,date=date,check_in=check_in,
                       check_out=check_out,status=status,employee=employee)
        attendance.save()
        messages.success(request, "Attendance added successfully!")

        return redirect('display_attendance')
    return render(request,"attendance/add_attendance.html",context)

@login_required(login_url='custom_login')
def update_attendance(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    if request.method == "POST":
        attendance_id = request.POST.get('attendance_id')
        try:
            attendance = Attendance.objects.get(attendance_id=attendance_id)
            attendance.date = request.POST.get('date')
            attendance.check_in = request.POST.get('check_in')
            attendance.check_out = request.POST.get('check_out')
            attendance.status = request.POST.get('status')

            employee_id = request.POST.get('employee')
            attendance.employee = Employee.objects.get(employee_id=employee_id)

            attendance.save()

            messages.success(request, "Attendance updated successfully!")

        except Attendance.DoesNotExist:
            messages.error(request, "Attendance not found!")
        
        except Employee.DoesNotExist:
            messages.error(request, "Selected employee not found!")
        
        return redirect('display_attendance')
    return render(request,"attendance/update_attendance.html",context)

@login_required(login_url='custom_login')
def delete_attendance(request):
    if request.method == "POST":
        attendance_id = request.POST.get('attendance_id')
        try:
            attendance = Attendance.objects.get(attendance_id=attendance_id)
            attendance.delete()
            messages.success(request,"Attendance deleted successfully!")
        except Attendance.DoesNotExist:
            messages.error(request,"Attendance not found!")
        return redirect('display_attendance')
    return render(request,"attendance/delete_attendance.html")

@login_required(login_url='custom_login')
def display_attendance(request):
    attendance = Attendance.objects.all()
    context = {
        'attendance': attendance
    }
    return render(request,"attendance/display_attendance.html",context)

@login_required(login_url='custom_login')
def add_task(request):
    employees = Employee.objects.all()
    projects = Project.objects.all()
    context = {
        'employees': employees,
        'projects': projects
    }
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        title = request.POST.get('title')
        description = request.POST.get('description')
        employee_id = request.POST.get('assigned_to')
        assigned_to = Employee.objects.get(employee_id=employee_id)
        project_id = request.POST.get('project')
        project = Project.objects.get(project_id=project_id)
        start_date = request.POST.get('start_date')
        due_date = request.POST.get('due_date')
        priority = request.POST.get('priority')
        status = request.POST.get('status')
        task = Task(task_id=task_id,title=title,description=description,assigned_to=assigned_to,
                    project=project,start_date=start_date,due_date=due_date,priority=priority,
                    status=status)
        task.save()
        messages.success(request, "Task added successfully! ")
        return redirect('display_task')

    return render(request,"task/add_task.html",context)

@login_required(login_url='custom_login')
def update_task(request):
    employees = Employee.objects.all()
    projects = Project.objects.all()
    context = {
        'employees': employees,
        'projects': projects
    }
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        try:
            task = Task.objects.get(task_id=task_id)
            task.title = request.POST.get('title')
            task.description = request.POST.get('description')
            employee_id = request.POST.get('assigned_to')
            task.assigned_to = Employee.objects.get(employee_id=employee_id)
            project_id = request.POST.get('project')
            task.project = Project.objects.get(project_id=project_id)
            task.start_date = request.POST.get('start_date')
            task.due_date = request.POST.get('due_date')
            task.priority = request.POST.get('priority')
            task.status = request.POST.get('status')
            task.save()

            messages.success(request, "Task updated successfully!")

        except Task.DoesNotExist:
            messages.error(request, "Task not found!")

        except Employee.DoesNotExist:
            messages.error(request, "Selected employee not found!")

        except Project.DoesNotExist:
            messages.error(request, "Selected project not found!")

        return redirect('display_task')   
       
    return render(request,"task/update_task.html",context)

@login_required(login_url='custom_login')
def delete_task(request):
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        try:
            task = Task.objects.get(task_id=task_id)
            task.delete()
            messages.success(request,"Task deleted successfully!")
        except Task.DoesNotExist:
            messages.error(request,"Task not found!")
        return redirect('display_task')

    return render(request,"task/delete_task.html")

@login_required(login_url='custom_login')
def display_task(request):
    tasks = Task.objects.all()
    context = {
        'tasks': tasks,
    }
    return render(request,"task/display_task.html",context)

@login_required(login_url='custom_login')
def add_project(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    if request.method == "POST":
        project_id = request.POST.get('project_id')
        project_name = request.POST.get('project_name')
        description = request.POST.get('description')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date') or None
        status = request.POST.get('status')

        # ForeignKey
        manager_id = request.POST.get('manager')
        manager = Employee.objects.filter(
            employee_id=manager_id
        ).first() if manager_id else None

        project = Project(
            project_id=project_id,
            project_name=project_name,
            description=description,
            start_date=start_date,
            end_date=end_date,
            status=status,
            manager=manager
        )
        project.save()

        # ManyToManyField
        employee_ids = request.POST.getlist('employees')
        selected_employees = Employee.objects.filter(
            employee_id__in=employee_ids
        )
        project.employees.set(selected_employees)

        messages.success(request, "Project added successfully!")
        return redirect('display_project')

    return render(request,"project/add_project.html",context)

@login_required(login_url='custom_login')
def update_project(request):
    employees = Employee.objects.all()
    context = {
        'employees': employees,
    }
    if request.method == "POST":
        project_id = request.POST.get('project_id')
        try:
            project = Project.objects.get(project_id=project_id)
            project.project_name = request.POST.get('project_name')
            project.description = request.POST.get('description')
            project.start_date = request.POST.get('start_date')
            project.end_date = request.POST.get('end_date') or None
            project.status = request.POST.get('status')

            # ForeignKey
            manager_id = request.POST.get('manager')
            project.manager = Employee.objects.filter(
                employee_id=manager_id
            ).first() if manager_id else None
            project.save()

            # ManyToManyField
            employee_ids = request.POST.getlist('employees')
            selected_employees = Employee.objects.filter(
                employee_id__in=employee_ids
            )
            project.employees.set(selected_employees)
            messages.success(request, "Project updated successfully!")

        except Project.DoesNotExist:
            messages.error(request, "Project not found!")

        return redirect('display_project')

    return render(request,"project/update_project.html",context)

@login_required(login_url='custom_login')
def delete_project(request):
    if request.method == "POST":
        project_id = request.POST.get('project_id')
        try:
            project = Project.objects.get(project_id=project_id)
            project.delete()
            messages.success(request,"Project deleted successfully!")
        except Project.DoesNotExist:
            messages.error(request,"Project not found!")
        return redirect('display_project')

    return render(request,"project/delete_project.html")

@login_required(login_url='custom_login')
def display_project(request):
    projects = Project.objects.all()
    context = {
        'projects': projects
    }
    return render(request,"project/display_project.html",context)