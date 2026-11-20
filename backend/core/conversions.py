from decimal import Decimal, ROUND_HALF_UP

# Single source of truth for categories, labels, units and factors (kg CO2e per unit).
# Served to the frontend at GET /api/categories/ so the UI never keeps its own copy.
# Factors are sourced and verified (D20). `source` is shown in the UI; keep it short.
_UK = "UK DESNZ/DEFRA GHG conversion factors 2026"
_UK_URL = "https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting"

CATEGORIES = {
    'energy': {
        'label': 'Electricity (India grid)', 'unit': 'kWh', 'factor': Decimal('0.727'),
        'source': 'CEA India, CO2 Baseline Database, weighted average FY 2023-24',
        'source_url': 'https://cea.nic.in/cdm-co2-baseline-view?mappingId=234&lang=en',
    },
    'fuel': {
        'label': 'Petrol', 'unit': 'L', 'factor': Decimal('2.075'),
        'source': f'{_UK}, petrol (average biofuel blend)', 'source_url': _UK_URL,
    },
    'waste': {
        'label': 'Household waste (landfill)', 'unit': 'kg', 'factor': Decimal('0.49729'),
        'source': f'{_UK}, household residual waste to landfill', 'source_url': _UK_URL,
    },
    'transport': {
        'label': 'Car travel (average)', 'unit': 'km', 'factor': Decimal('0.16591'),
        'source': f'{_UK}, average car (unknown fuel)', 'source_url': _UK_URL,
    },
    'water': {
        'label': 'Mains water', 'unit': 'm3', 'factor': Decimal('0.19130'),
        'source': f'{_UK}, water supply', 'source_url': _UK_URL,
    },
}


def calculate_co2e(category, value):
    """kg CO2e for a category and raw value. Raises ValueError for an unknown category."""
    key = str(category).strip().lower()
    if key not in CATEGORIES:
        raise ValueError(f"Unknown category: {category!r}")
    quantity = Decimal(str(value))
    return (quantity * CATEGORIES[key]['factor']).quantize(Decimal('0.00001'), rounding=ROUND_HALF_UP)
