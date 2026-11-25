from io import BytesIO

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from employees.models import Employee


OFFBOARDING_REPORT_RECIPIENTS = [
    "tz-it@sunking.com",
    "brenda.nkya@sunking.com",
]


def send_daily_employee_offboarding_report(*, report_date=None, recipients=None):
    """Email the offboarding list as an Excel workbook."""
    report_date = report_date or timezone.localdate()
    employees = list(
        Employee.objects.filter(last_working_date=report_date)
        .select_related("manager")
        .order_by("employee_id")
    )
    if not employees:
        return 0

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Employee Offboarding"
    headers = [
        "If required to block /suspend mention days/Month",
        "Employee/Intern E-mail ID deletion format (Version .01-2018)",
        "Employee ID Number",
        "Employee Full Name (First Name & Last Name)",
        "E-Mail ID",
        "Manager",
        "HR/Manager approval to delete",
        "Last working date (DD/MM/YYYY)",
    ]
    sheet.append(headers)
    for employee in employees:
        sheet.append([
            "NA",
            "Employee/Intern E-mail ID deletion format (Version .01-2018)",
            employee.employee_id,
            employee.full_name,
            employee.email or "Not provided",
            employee.manager.full_name if employee.manager else "Not provided",
            "Pending",
            employee.last_working_date.strftime("%d/%m/%Y"),
        ])

    sheet.freeze_panes = "A2"
    sheet.row_dimensions[1].height = 48
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17365D")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    widths = [
        30, 48, 20, 38, 32, 32, 30, 26,
    ]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    filename = f"employee_offboarding_{report_date:%Y%m%d}.xlsx"
    message = EmailMessage(
        subject=f"Employee Offboarding Report - {report_date:%d/%m/%Y}",
        body=(
            f"Attached is the employee offboarding list for "
            f"{report_date:%d/%m/%Y}. Missing manager or employee email "
            "details are marked as not provided; approval is marked pending."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipients if recipients is not None else OFFBOARDING_REPORT_RECIPIENTS,
    )
    message.attach(
        filename,
        output.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    message.send(fail_silently=False)
    return len(employees)
