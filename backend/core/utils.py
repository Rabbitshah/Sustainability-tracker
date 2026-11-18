import calendar
from datetime import date, timedelta
from django.db.models import Sum
from .models import EmissionRecord
from django.http import FileResponse

NO_DATA_MESSAGE = "Log some activity to see insights."
NO_HISTORY_MESSAGE = "There are no entries from last month yet, so there is nothing to compare. Keep logging."


def generate_emission_insight(company=None):
    today = date.today()

    base_queryset = EmissionRecord.objects.filter(company=company)
    
    # 1. Current Month Data
    this_month_qs = base_queryset.filter(
        date__year=today.year, 
        date__month=today.month
    )
    this_month_total = this_month_qs.aggregate(Sum('co2e_impact'))['co2e_impact__sum'] or 0
    days_passed_this_month = today.day
    avg_daily_this_month = this_month_total / days_passed_this_month

    # 2. Last Month Data
    last_month_end = today.replace(day=1) - timedelta(days=1)
    last_month_qs = base_queryset.filter(
        date__year=last_month_end.year, 
        date__month=last_month_end.month
    )
    last_month_total = last_month_qs.aggregate(Sum('co2e_impact'))['co2e_impact__sum'] or 0
    
    avg_daily_last_month = last_month_total / calendar.monthrange(last_month_end.year, last_month_end.month)[1]

    # Every number below comes from the user's own records.
    if not base_queryset.exists():
        return {"status": "info", "message": NO_DATA_MESSAGE}
    if last_month_total == 0:
        return {"status": "info", "message": NO_HISTORY_MESSAGE}

    # Compare daily averages so a partly finished month is not unfair.
    figures = f"({avg_daily_this_month:.2f} vs {avg_daily_last_month:.2f} kg CO2e per day)"
    if avg_daily_this_month == avg_daily_last_month:
        return {
            "status": "info",
            "message": f"Your average daily emissions so far this month are the same as last month {figures}.",
        }
    diff = abs(avg_daily_this_month - avg_daily_last_month) / avg_daily_last_month * 100
    if avg_daily_this_month > avg_daily_last_month:
        return {
            "status": "warning",
            "message": f"Your average daily emissions so far this month are {diff:.1f}% higher than last month {figures}.",
        }
    return {
        "status": "success",
        "message": f"Your average daily emissions so far this month are {diff:.1f}% lower than last month {figures}.",
    }
