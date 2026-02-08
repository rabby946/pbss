# routes/admin/class_management.py
from flask import render_template, request, redirect, url_for, flash
from . import admin_bp
from models import SchoolClass, Teacher, db, Student, Attendance, TeacherAttendance
from utils import admin_required
from datetime import datetime, date
from flask import send_file
from openpyxl import Workbook
from io import BytesIO
import calendar

@admin_bp.route('/attendance/<int:student_id>', methods=['GET'])
@admin_required
def attendance(student_id):
    date_str = request.args.get('date')
    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for('admin_bp.attendance', student_id=student_id))
    if selected_date > date.today():
        flash("You can't view attendance for future dates.", "warning")
        return redirect(url_for('admin_bp.attendance', student_id=student_id))
    student = Student.query.get_or_404(student_id)
    attendance_record = (Attendance.query.filter_by(student_id=student_id).filter(db.func.date(Attendance.created_at) == selected_date).first())
    attendance_dict = {student.id: attendance_record.status} if attendance_record else {}
    return render_template('admin/attendance.html',student=student,attendance_dict=attendance_dict,selected_date=selected_date,today=date.today(), 
        all_attendance_records=[{
        'date': a.created_at.strftime('%Y-%m-%d'),
        'status': a.status
        } for a in Attendance.query.filter_by(student_id=student.id).all()]
    )

@admin_bp.route('/attendance/mark/<int:student_id>', methods=['POST'])
@admin_required
def mark_attendance(student_id):
    student = Student.query.get_or_404(student_id)
    selected_date = date.today()
    status = request.form.get('status')
    if not status:
        flash("No attendance status provided.", "danger")
        return redirect(url_for('admin_bp.attendance', student_id=student_id))
    attendance = (Attendance.query.filter(Attendance.student_id == student_id).filter(db.func.date(Attendance.created_at) == selected_date).first())
    if attendance:
        attendance.status = status
        attendance.updated_at = datetime.now()
    else:
        attendance = Attendance(student_id=student_id,status=status,created_at=datetime.combine(selected_date, datetime.now().time()))
        db.session.add(attendance)
    db.session.commit()
    flash(f"Attendance for {student.name} on {selected_date.strftime('%d %b %Y')} marked as {status}.", "success")
    return redirect(url_for('admin_bp.attendance', student_id=student_id))

@admin_bp.route('/student-attendances', methods=['GET'])
@admin_required
def student_attendances():
    date_str = request.args.get('date')
    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for('admin_bp.student_attendances'))
    if selected_date > date.today():
        flash("You can't view attendance for future dates.", "warning")
        return redirect(url_for('admin_bp.student_attendances'))
    students = Student.query.order_by(Student.class_id.asc(), Student.name.asc()).all()
    attendances = Attendance.query.filter(db.func.date(Attendance.created_at) == selected_date).all()
    attendance_dict = {a.student_id: a for a in attendances}
    return render_template(
        "admin/studentAttendances.html",
        students=students,
        attendance_dict=attendance_dict,
        selected_date=selected_date,
        today=date.today()
    )


@admin_bp.route('/teacher-attendance/<int:teacher_id>', methods=['GET'])
@admin_required
def teacher_attendance(teacher_id):
    date_str = request.args.get('date')
    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for('admin_bp.teacher_attendance', teacher_id=teacher_id))
    if selected_date > date.today():
        flash("You can't view attendance for future dates.", "warning")
        return redirect(url_for('admin_bp.teacher_attendance', teacher_id=teacher_id))
    teacher = Teacher.query.get_or_404(teacher_id)
    attendance_record = (TeacherAttendance.query.filter_by(teacher_id=teacher_id).filter(db.func.date(TeacherAttendance.date) == selected_date).first())
    attendance_dict = {teacher.id: attendance_record.status} if attendance_record else {}
    all_records = TeacherAttendance.query.filter_by(teacher_id=teacher.id).order_by(TeacherAttendance.date.desc()).all()
    return render_template('admin/teacher_attendance.html',teacher=teacher,attendance_dict=attendance_dict,selected_date=selected_date,today=date.today(),
        all_attendance_records=[{
            'date': a.date.strftime('%Y-%m-%d'),
            'status': a.status,
            'remark': a.remark or ''
        } for a in all_records]
    )
    
@admin_bp.route('/teacher-attendances', methods=['GET'])
def teacher_attendances():
    date_str = request.args.get('date')

    # Parse the selected date safely
    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for('admin_bp.teacher_attendances'))

    # Prevent future date selection
    if selected_date > date.today():
        flash("You can't view attendance for future dates.", "warning")
        return redirect(url_for('admin_bp.teacher_attendances'))
    teachers = Teacher.query.order_by(Teacher.position.asc()).all()
    attendances = TeacherAttendance.query.filter_by(date=selected_date).all()
    attendance_dict = {a.teacher_id: a for a in attendances}
    return render_template(
        "admin/teacherAttendances.html",
        teachers=teachers,
        attendance_dict=attendance_dict,
        selected_date=selected_date,
        today=date.today()
    )

@admin_bp.route('/teacher/<int:teacher_id>/add-leave')
@admin_required
def add_leave(teacher_id):
    date_str = request.args.get('date')
    if date_str:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    else:
        selected_date = date.today()
    teacher = Teacher.query.get_or_404(teacher_id)
    attendance = TeacherAttendance.query.filter_by(teacher_id=teacher.id,date=selected_date).first()
    if attendance:
        attendance.status = "Leave"
        attendance.check_in_at = None
        attendance.check_out_at = None
    else:
        attendance = TeacherAttendance(teacher_id=teacher.id,date=selected_date,status="Leave")
        db.session.add(attendance)
    db.session.commit()
    flash(f"{teacher.name} marked as Leave on {selected_date.strftime('%d %b %Y')}", "success")
    return redirect(url_for('admin_bp.teacher_attendances', date=selected_date))

from flask import request, flash, redirect, url_for, send_file
from datetime import date
from io import BytesIO
import calendar
from openpyxl import Workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

@admin_bp.route('/teacher-attendance/export', methods=['GET'])
@admin_required
def export_teacher_attendance():
    # ----- Validate month/year -----
    try:
        month = int(request.args.get('month'))
        year = int(request.args.get('year'))
        if month < 1 or month > 12:
            raise ValueError
    except (TypeError, ValueError):
        flash("Invalid month or year", "danger")
        return redirect(url_for('admin_bp.teacher_attendances'))

    today = date.today()
    if year > today.year or (year == today.year and month > today.month):
        flash("You cannot export future attendance.", "warning")
        return redirect(url_for('admin_bp.teacher_attendances'))

    start_date = date(year, month, 1)
    end_date = date(year, month, calendar.monthrange(year, month)[1])

    # ----- Query attendance + teacher info -----
    attendances = (
        db.session.query(TeacherAttendance, Teacher)
        .join(Teacher, TeacherAttendance.teacher_id == Teacher.id)
        .filter(TeacherAttendance.date.between(start_date, end_date))
        .order_by(TeacherAttendance.date.asc(), Teacher.position.asc())
        .all()
    )

    # ----- Prepare month-wise mapping -----
    teacher_attendance_map = {}
    for attendance, teacher in attendances:
        if teacher.id not in teacher_attendance_map:
            teacher_attendance_map[teacher.id] = {"name": teacher.name, "status": {}}
        day = attendance.date.day
        teacher_attendance_map[teacher.id]["status"][day] = attendance.status

    # Fill NA for missing days
    days_in_month = calendar.monthrange(year, month)[1]
    for t in teacher_attendance_map.values():
        for d in range(1, days_in_month + 1):
            if d not in t["status"]:
                t["status"][d] = "NA"

    # ----- Create Excel workbook -----
    wb = Workbook()

    # --- Sheet 1: Detailed attendance ---
    ws1 = wb.active
    ws1.title = f"Attendance {calendar.month_name[month]} {year}"
    headers1 = ["Date", "Teacher ID", "Teacher Name", "Status", "Check In Time", "Check Out Time", "Remark"]
    ws1.append(headers1)
    for attendance, teacher in attendances:
        ws1.append([
            attendance.date.strftime("%Y-%m-%d"),
            teacher.id,
            teacher.name,
            attendance.status,
            attendance.check_in_at.strftime("%H:%M:%S") if attendance.check_in_at else "",
            attendance.check_out_at.strftime("%H:%M:%S") if attendance.check_out_at else "",
            attendance.remark or ""
        ])

    # --- Sheet 2: Month-wise matrix with colors ---
    ws2 = wb.create_sheet(title=f"Matrix {calendar.month_name[month]} {year}")
    matrix_headers = ["Teacher ID", "Teacher Name"] + [f"Day {d}" for d in range(1, days_in_month + 1)]
    ws2.append(matrix_headers)

    # --- Define fills with proper ARGB ---
    header_fill = PatternFill(start_color="FF87CEEB", end_color="FF87CEEB", fill_type="solid")  # Sky Blue
    odd_fill = PatternFill(start_color="FFFFFFFF", end_color="FFFFFFFF", fill_type="solid")    # White
    even_fill = PatternFill(start_color="FFD9D9D9", end_color="FFD9D9D9", fill_type="solid")   # Light Gray

    status_fills = {
        "Present": PatternFill(start_color="FFC6EFCE", end_color="FFC6EFCE", fill_type="solid"),  # Light Green
        "Absent": PatternFill(start_color="FFFFC7CE", end_color="FFFFC7CE", fill_type="solid"),   # Light Red
        "Late": PatternFill(start_color="FFFFEB9C", end_color="FFFFEB9C", fill_type="solid"),     # Light Yellow
        "Leave": PatternFill(start_color="FFADD8E6", end_color="FFADD8E6", fill_type="solid"),    # Light Blue
        "NA": PatternFill(start_color="FFFFFFFF", end_color="FFFFFFFF", fill_type="solid"),       # White
    }

    # Apply header fill
    for col in range(1, len(matrix_headers) + 1):
        ws2.cell(row=1, column=col).fill = header_fill

    # Fill teacher rows
    for idx, (teacher_id, info) in enumerate((teacher_attendance_map.items()), start=2):
        row_fill = odd_fill if idx % 2 else even_fill
        row_values = [teacher_id, info["name"]] + [info["status"][d] for d in range(1, days_in_month + 1)]
        for col_idx, value in enumerate(row_values, start=1):
            cell = ws2.cell(row=idx, column=col_idx, value=value)
            # ID/Name columns get row color
            if col_idx <= 2:
                cell.fill = row_fill
            else:
                # Status columns get status color; if status missing, fallback to NA
                cell.fill = status_fills.get(value, status_fills["NA"])

    # Auto-width for all columns
    for col in range(1, len(matrix_headers) + 1):
        ws2.column_dimensions[get_column_letter(col)].width = 15

    # ----- Save to memory and send -----
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    filename = f"{calendar.month_name[month]}-{year}_TeacherAttendances.xlsx"

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
