from .constants import LOCATIONS, PROJECT_TYPES


def site_data(request):
    return {
        "project_types": PROJECT_TYPES,
        "locations": LOCATIONS,
        "company": {
            "name": "BluePeak Infra & Constructions",
            "address": "123 Construction Ave, Building District, City 12345",
            "phone": "+91-1234567890",
            "email": "info@supportconstruction.com",
        },
    }
