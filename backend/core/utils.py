import calendar
from datetime import date, timedelta
from django.db.models import Sum
from .models import EmissionRecord
from django.http import FileResponse

NO_DATA_MESSAGE = "Log some activity to see insights."
# A month-over-month percentage on a handful of logged days is noise, so require this many distinct days.
MIN_DAYS_FOR_COMPARISON = 7


def month_comparison(company):
    """This month so far vs last month, as daily averages. The server alone decides if it is fair to compare."""
    today = date.today()
    records = EmissionRecord.objects.filter(company=company)

    this_month = records.filter(date__year=today.year, date__month=today.month)
    this_total = this_month.aggregate(Sum('co2e_impact'))['co2e_impact__sum'] or 0
    avg_this = this_total / today.day

    last_end = today.replace(day=1) - timedelta(days=1)
    last_month = records.filter(date__year=last_end.year, date__month=last_end.month)
    last_total = last_month.aggregate(Sum('co2e_impact'))['co2e_impact__sum'] or 0
    # Divide by the real length of that month (28-31), not 30 (bug C5).
    avg_last = last_total / calendar.monthrange(last_end.year, last_end.month)[1]
    days_logged = last_month.values('date').distinct().count()

    comparable = days_logged >= MIN_DAYS_FOR_COMPARISON and avg_last > 0
    return {
        "has_records": records.exists(),
        "this_month_total": float(this_total),
        "last_month_total": float(last_total),
        "avg_daily_this_month": avg_this,
        "avg_daily_last_month": avg_last,
        "last_month_days_logged": days_logged,
        "min_days_required": MIN_DAYS_FOR_COMPARISON,
        "comparable": comparable,
        "change_pct": float((avg_this - avg_last) / avg_last * 100) if comparable else None,
    }


def generate_emission_insight(company=None):
    c = month_comparison(company)
    extra = {
        "last_month_days_logged": c["last_month_days_logged"],
        "comparable": c["comparable"],
    }

    # Every number below comes from the user's own records.
    if not c["has_records"]:
        return {"status": "info", "message": NO_DATA_MESSAGE, **extra}
    if not c["comparable"]:
        return {
            "status": "info",
            "message": f"Last month has too few logged days ({c['last_month_days_logged']}) to compare fairly. Keep logging.",
            **extra,
        }

    avg_this, avg_last = c["avg_daily_this_month"], c["avg_daily_last_month"]
    figures = f"({avg_this:.2f} vs {avg_last:.2f} kg CO2e per day)"
    diff = abs(avg_this - avg_last) / avg_last * 100
    if avg_this == avg_last:
        status, text = "info", f"the same as last month {figures}"
    elif avg_this > avg_last:
        status, text = "warning", f"{diff:.1f}% higher than last month {figures}"
    else:
        status, text = "success", f"{diff:.1f}% lower than last month {figures}"
    return {
        "status": status,
        "message": f"Your average daily emissions so far this month are {text}.",
        **extra,
    }
