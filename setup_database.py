#!/usr/bin/env python
"""
Setup script to create database migrations and apply them.
Run this script after creating the Member model.
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')
    django.setup()
    
    print("Creating migrations for admin_page app...")
    execute_from_command_line(['manage.py', 'makemigrations', 'admin_page'])
    
    print("Applying migrations...")
    execute_from_command_line(['manage.py', 'migrate'])
    
    print("Database setup complete!")
    print("\nYou can now:")
    print("1. Run the server: python manage.py runserver")
    print("2. Access the members page at: http://localhost:8000/admin/members/")
    print("3. Import Excel files with member data")