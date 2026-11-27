# Customize Admin Panel

A Django-based Employee & Project Management Admin Panel with role-based access control and secure password recovery.

## Features
- **Role-Based Sidebar Access**: Superadmins manage Employees, Departments, Attendance, and Subusers; regular users access Tasks and Projects.
- **Authentication & Password Recovery**: Secure forgot and reset password flow using tokenized email links.
- **Environment Configuration**: Sensitive keys and SMTP credentials managed via `.env`.

## Setup Instructions
1. Clone the repository:
   ```bash
   git clone https://github.com
   cd customize-admin-panel
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the root directory and add:
   ```env
   SECRET_KEY=django-insecure-m3zddi8#i!e_h&56#^z)g^h#h1ddnq_uhdy!40kh)&d6$5j*@(
    DEBUG=True
    EMAIL_HOST_USER=mansinadiyapara1306@gmail.com
    EMAIL_HOST_PASSWORD=qbsa yjla qjib siga
   ```
4. Run migrations and start the server:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
