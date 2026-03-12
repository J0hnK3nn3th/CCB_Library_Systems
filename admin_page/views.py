from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from .models import Member
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
import io
import pandas as pd
from datetime import datetime
import json

def is_admin_user(user):
    return user.is_superuser or user.is_staff

# Create your views here.
@login_required
@user_passes_test(is_admin_user)
def admin_dashboard(request):
    # Calculate statistics for dashboard cards
    total_members = Member.objects.count()
    gentlemen_count = Member.objects.filter(gender='M').count()
    ladies_count = Member.objects.filter(gender='F').count()
    
    # For active students, we'll count members who have been active recently
    # You can modify this logic based on your business requirements
    # For now, counting all members as potential students
    active_students = Member.objects.filter(created_at__isnull=False).count()
    
    context = {
        'gentlemen_count': gentlemen_count,
        'ladies_count': ladies_count,
        'total_members': total_members,
        'active_students': active_students,
    }
    return render(request, 'admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin_user)
def members(request):
    members = Member.objects.all().order_by('id_number')
    context = {
        'members': members,
        'total_members': members.count(),
        'active_members': members.count(),  # Assuming all are active for now
        'new_members_this_month': members.filter(created_at__month=datetime.now().month).count(),
    }
    return render(request, 'members.html', context)

@login_required
@user_passes_test(is_admin_user)
@require_http_methods(["GET"])
def export_members(request):
    """Export members to Excel file"""
    try:
        # Create a new workbook and worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Members"
        
        # Define headers
        headers = [
            'ID Number',
            'First Name',
            'Last Name', 
            'Middle Initial',
            'Gender',
            'Program',
            'Section'
        ]
        
        # Add headers to the worksheet
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Get all members from database
        members = Member.objects.all().order_by('id_number')
        
        # Add member data to worksheet
        for row_num, member in enumerate(members, 2):
            member_data = [
                member.id_number,
                member.first_name,
                member.last_name,
                member.middle_initial,
                member.gender,
                member.program,
                member.section
            ]
            
            for col_num, value in enumerate(member_data, 1):
                ws.cell(row=row_num, column=col_num, value=value)
        
        # Auto-adjust column widths
        for col_num in range(1, len(headers) + 1):
            column_letter = get_column_letter(col_num)
            max_length = 0
            for row in ws[column_letter]:
                try:
                    if len(str(row.value)) > max_length:
                        max_length = len(str(row.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Create response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
        filename = f'members_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        # Save workbook to response
        wb.save(response)
        return response
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Export failed: {str(e)}'})

@login_required
@user_passes_test(is_admin_user)
@require_http_methods(["GET"])
def download_template(request):
    """Download Excel template for member import"""
    try:
        # Create a new workbook and worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Members Template"
        
        # Define headers
        headers = [
            'ID Number',
            'First Name',
            'Last Name',
            'Middle Initial',
            'Gender',
            'Program',
            'Section'
        ]
        
        # Add headers to the worksheet
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Add sample data rows - show required and optional examples
        sample_data = [
            ['LIB001', 'John', 'Doe', 'M', 'M', 'Computer Science', 'CS-4A'],
            ['LIB002', 'Jane', 'Smith', '', '', 'Information Technology', '']
        ]
        
        for row_num, row_data in enumerate(sample_data, 2):
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=value)
                cell.fill = PatternFill(start_color="E8F4FD", end_color="E8F4FD", fill_type="solid")
        
        # Add instructions in a separate sheet
        instructions_ws = wb.create_sheet("Instructions")
        instructions = [
            "MEMBER IMPORT TEMPLATE INSTRUCTIONS",
            "",
            "Required Columns:",
            "• ID Number: Unique identifier for each member (REQUIRED)",
            "• First Name: Member's first name (REQUIRED)",
            "• Last Name: Member's last name (REQUIRED)", 
            "• Program: Academic program or course (REQUIRED)",
            "",
            "Optional Columns:",
            "• Middle Initial: Single letter middle initial",
            "• Gender: Must be 'M', 'F', or empty",
            "• Section: Class section",
            "",
            "Important Notes:",
            "• Do not modify the header row",
            "• ID Number must be unique",
            "• Gender field is case-sensitive",
            "• Empty rows will be skipped",
            "• Duplicate ID Numbers will be automatically skipped",
            "• All valid new records will be imported",
            "• Maximum 1000 records per import",
            "",
            "Save this file and upload it through the Import function."
        ]
        
        for row_num, instruction in enumerate(instructions, 1):
            cell = instructions_ws.cell(row=row_num, column=1, value=instruction)
            if row_num == 1:
                cell.font = Font(bold=True, size=14)
            elif instruction.startswith("•"):
                cell.font = Font(italic=True)
        
        # Auto-adjust column widths
        for col_num in range(1, len(headers) + 1):
            column_letter = get_column_letter(col_num)
            ws.column_dimensions[column_letter].width = 15
        
        instructions_ws.column_dimensions['A'].width = 60
        
        # Create response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="members_template.xlsx"'
        
        # Save workbook to response
        wb.save(response)
        return response
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Template download failed: {str(e)}'})

@login_required
@user_passes_test(is_admin_user)
@require_http_methods(["POST"])
def import_members(request):
    """Import members from Excel file"""
    try:
        if 'import_file' not in request.FILES:
            return JsonResponse({'success': False, 'message': 'No file uploaded'})
        
        file = request.FILES['import_file']
        # Always skip duplicates by default, don't update existing
        skip_duplicates = True
        update_existing = False
        
        # Validate file type
        if not file.name.endswith(('.xlsx', '.xls')):
            return JsonResponse({'success': False, 'message': 'Invalid file type. Please upload an Excel file.'})
        
        # Read the Excel file
        try:
            # Read Excel file and convert ID Number to string to preserve leading zeros
            df = pd.read_excel(file, dtype={'ID Number': str})
            # Remove any completely empty rows
            df = df.dropna(how='all')
            # Reset index after dropping rows
            df = df.reset_index(drop=True)
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error reading Excel file: {str(e)}'})
        
        # Check if file has any data
        if df.empty:
            return JsonResponse({'success': False, 'message': 'Excel file is empty or has no data rows'})
        
        # Validate required columns
        required_columns = ['ID Number', 'First Name', 'Last Name', 'Middle Initial', 'Gender', 'Program', 'Section']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            return JsonResponse({
                'success': False, 
                'message': f'Missing required columns: {", ".join(missing_columns)}. Found columns: {", ".join(df.columns)}'
            })
        
        # Process the data
        total_processed = 0
        imported = 0
        skipped = 0
        errors = 0
        error_details = []
        
        # Get existing ID numbers from database
        existing_ids = set(Member.objects.values_list('id_number', flat=True))
        processed_ids_in_import = set()  # Track IDs processed in this import
        duplicate_count = {}  # Track duplicate counts for debugging
        
        # Remove the transaction.atomic() to avoid rollback issues
        for index, row in df.iterrows():
            total_processed += 1
            
            try:
                # Skip completely empty rows
                if pd.isna(row['ID Number']) and pd.isna(row['First Name']) and pd.isna(row['Last Name']) and pd.isna(row['Program']):
                    continue
                
                # Validate required fields (only ID Number, First Name, Last Name, Program are required)
                if pd.isna(row['ID Number']) or pd.isna(row['First Name']) or pd.isna(row['Last Name']) or pd.isna(row['Program']):
                    missing_fields = []
                    if pd.isna(row['ID Number']):
                        missing_fields.append('ID Number')
                    if pd.isna(row['First Name']):
                        missing_fields.append('First Name')
                    if pd.isna(row['Last Name']):
                        missing_fields.append('Last Name')
                    if pd.isna(row['Program']):
                        missing_fields.append('Program')
                    
                    errors += 1
                    error_details.append(f'Row {index + 2}: Missing required fields: {", ".join(missing_fields)} (Data: ID={row.get("ID Number", "N/A")}, Name={row.get("First Name", "N/A")} {row.get("Last Name", "N/A")})')
                    continue
                
                # Clean and validate data - handle NaN values properly
                id_number = str(row['ID Number']).strip() if not pd.isna(row['ID Number']) else ''
                first_name = str(row['First Name']).strip() if not pd.isna(row['First Name']) else ''
                last_name = str(row['Last Name']).strip() if not pd.isna(row['Last Name']) else ''
                middle_initial = str(row['Middle Initial']).strip() if not pd.isna(row['Middle Initial']) else ''
                gender = str(row['Gender']).strip().upper() if not pd.isna(row['Gender']) else ''
                program = str(row['Program']).strip() if not pd.isna(row['Program']) else ''
                section = str(row['Section']).strip() if not pd.isna(row['Section']) else ''
                
                # Handle numeric ID numbers (convert to string and remove .0 if present)
                if id_number.endswith('.0'):
                    id_number = id_number[:-2]
                
                # Handle 'nan' string values
                if id_number.lower() == 'nan':
                    id_number = ''
                if first_name.lower() == 'nan':
                    first_name = ''
                if last_name.lower() == 'nan':
                    last_name = ''
                if middle_initial.lower() == 'nan':
                    middle_initial = ''
                if gender.lower() == 'nan':
                    gender = ''
                if program.lower() == 'nan':
                    program = ''
                if section.lower() == 'nan':
                    section = ''
                
                # Handle common gender variations (gender is optional)
                if gender:  # Only validate if gender is provided
                    if gender in ['MALE', 'M']:
                        gender = 'M'
                    elif gender in ['FEMALE', 'F']:
                        gender = 'F'
                    else:
                        errors += 1
                        error_details.append(f'Row {index + 2}: Invalid gender value "{gender}". Must be "M", "F", "Male", "Female", or empty')
                        continue
                
                # Validate ID number
                if not id_number or len(id_number.strip()) == 0:
                    errors += 1
                    error_details.append(f'Row {index + 2}: ID Number cannot be empty')
                    continue
                    
                if len(id_number) > 20:
                    errors += 1
                    error_details.append(f'Row {index + 2}: ID Number too long (max 20 characters)')
                    continue
                
                # Validate required fields (names and program)
                if not first_name or len(first_name.strip()) == 0:
                    errors += 1
                    error_details.append(f'Row {index + 2}: First Name cannot be empty')
                    continue
                    
                if not last_name or len(last_name.strip()) == 0:
                    errors += 1
                    error_details.append(f'Row {index + 2}: Last Name cannot be empty')
                    continue
                
                if not program or len(program.strip()) == 0:
                    errors += 1
                    error_details.append(f'Row {index + 2}: Program cannot be empty')
                    continue
                
                # Check for duplicates - skip if ID already exists in database
                if id_number in existing_ids:
                    skipped += 1
                    continue
                
                # Track duplicate counts for debugging
                if id_number in duplicate_count:
                    duplicate_count[id_number] += 1
                else:
                    duplicate_count[id_number] = 1
                
                # Handle duplicates within the same import file by generating unique IDs
                original_id = id_number
                counter = 1
                while id_number in processed_ids_in_import or id_number in existing_ids:
                    # Generate a unique ID by appending a counter
                    id_number = f"{original_id}-{counter}"
                    counter += 1
                    
                    # Safety check to prevent infinite loop
                    if counter > 1000:
                        errors += 1
                        error_details.append(f'Row {index + 2}: Too many duplicates for ID "{original_id}", skipping')
                        break
                
                # If we hit the safety limit, skip this record
                if counter > 1000:
                    continue
                
                # Log if we had to modify the ID
                if original_id != id_number:
                    error_details.append(f'Row {index + 2}: Changed duplicate ID "{original_id}" to "{id_number}" (Name: {first_name} {last_name})')
                
                # Create new member
                try:
                    member = Member.objects.create(
                        id_number=id_number,
                        first_name=first_name,
                        last_name=last_name,
                        middle_initial=middle_initial,
                        gender=gender,
                        program=program,
                        section=section
                    )
                    existing_ids.add(id_number)  # Add to existing IDs to prevent duplicates in same import
                    processed_ids_in_import.add(id_number)  # Track in current import
                    imported += 1
                    
                except Exception as db_error:
                    errors += 1
                    error_details.append(f'Row {index + 2}: Database error - {str(db_error)}')
                
            except Exception as e:
                errors += 1
                error_details.append(f'Row {index + 2}: Processing error - {str(e)}')
        
        # Prepare response
        response_data = {
            'success': True,
            'total_processed': total_processed,
            'imported': imported,
            'skipped': skipped,
            'errors': errors,
            'debug_info': f'DataFrame shape: {df.shape}, Columns: {list(df.columns)}, Most common ID duplicates: {sorted([(k, v) for k, v in duplicate_count.items() if v > 1], key=lambda x: x[1], reverse=True)[:5]}'
        }
        
        if error_details:
            response_data['error_details'] = '<br>'.join(error_details[:10])  # Limit to first 10 errors
            if len(error_details) > 10:
                response_data['error_details'] += f'<br>... and {len(error_details) - 10} more errors'
        
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Import failed: {str(e)}'})

@login_required
@user_passes_test(is_admin_user)
@require_http_methods(["POST"])
def add_member(request):
    """Add a new member"""
    try:
        # Get form data
        id_number = request.POST.get('id_number', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        middle_initial = request.POST.get('middle_initial', '').strip()
        gender = request.POST.get('gender', '').strip()
        program = request.POST.get('program', '').strip()
        section = request.POST.get('section', '').strip()
        
        # Validate required fields (only ID Number, First Name, Last Name, Program are required)
        if not all([id_number, first_name, last_name, program]):
            missing_fields = []
            if not id_number:
                missing_fields.append('ID Number')
            if not first_name:
                missing_fields.append('First Name')
            if not last_name:
                missing_fields.append('Last Name')
            if not program:
                missing_fields.append('Program')
            
            return JsonResponse({
                'success': False, 
                'message': f'Required fields missing: {", ".join(missing_fields)}'
            })
        
        # Validate gender (only if provided)
        if gender and gender not in ['M', 'F']:
            return JsonResponse({
                'success': False, 
                'message': 'Gender must be M, F, or empty'
            })
        
        # Check if ID number already exists
        if Member.objects.filter(id_number=id_number).exists():
            return JsonResponse({
                'success': False, 
                'message': f'Member with ID Number {id_number} already exists'
            })
        
        # Create new member
        member = Member.objects.create(
            id_number=id_number,
            first_name=first_name,
            last_name=last_name,
            middle_initial=middle_initial,
            gender=gender,
            program=program,
            section=section
        )
        
        return JsonResponse({
            'success': True, 
            'message': f'Member {member.full_name} added successfully',
            'member_id': member.id
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error adding member: {str(e)}'})

@login_required
@user_passes_test(is_admin_user)
@require_http_methods(["POST"])
def delete_member(request, member_id):
    """Delete a member"""
    try:
        member = Member.objects.get(id=member_id)
        member_name = member.full_name
        member.delete()
        
        return JsonResponse({
            'success': True, 
            'message': f'Member {member_name} deleted successfully'
        })
        
    except Member.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Member not found'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error deleting member: {str(e)}'})

@login_required
@user_passes_test(is_admin_user)
@require_http_methods(["POST"])
def update_member(request, member_id):
    """Update an existing member"""
    try:
        # Get the member to update
        member = Member.objects.get(id=member_id)
        
        # Get form data
        id_number = request.POST.get('id_number', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        middle_initial = request.POST.get('middle_initial', '').strip()
        gender = request.POST.get('gender', '').strip()
        program = request.POST.get('program', '').strip()
        section = request.POST.get('section', '').strip()
        
        # Validate required fields (only ID Number, First Name, Last Name, Program are required)
        if not all([id_number, first_name, last_name, program]):
            missing_fields = []
            if not id_number:
                missing_fields.append('ID Number')
            if not first_name:
                missing_fields.append('First Name')
            if not last_name:
                missing_fields.append('Last Name')
            if not program:
                missing_fields.append('Program')
            
            return JsonResponse({
                'success': False, 
                'message': f'Required fields missing: {", ".join(missing_fields)}'
            })
        
        # Validate gender (only if provided)
        if gender and gender not in ['M', 'F']:
            return JsonResponse({
                'success': False, 
                'message': 'Gender must be M, F, or empty'
            })
        
        # Check if ID number already exists for a different member
        existing_member = Member.objects.filter(id_number=id_number).exclude(id=member_id).first()
        if existing_member:
            return JsonResponse({
                'success': False, 
                'message': f'Member with ID Number {id_number} already exists'
            })
        
        # Update member fields
        member.id_number = id_number
        member.first_name = first_name
        member.last_name = last_name
        member.middle_initial = middle_initial
        member.gender = gender
        member.program = program
        member.section = section
        member.save()
        
        return JsonResponse({
            'success': True, 
            'message': f'Member {member.full_name} updated successfully',
            'member_id': member.id
        })
        
    except Member.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Member not found'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error updating member: {str(e)}'})   