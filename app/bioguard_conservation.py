CONSERVATION_DATA = {
    'tiger': {
        'status': 'Endangered (EN)',
        'alert_required': True,
        'description': 'Endangered. Populations are declining due to poaching and habitat loss.'
    },
    'elephant': {
        'status': 'Endangered / Critically Endangered',
        'alert_required': True,
        'description': 'All extant species (Asian, African Savanna, African Forest) are listed as Endangered or Critically Endangered.'
    },
    'leopard': {
        'status': 'Vulnerable (VU)',
        'alert_required': True,
        'description': 'Vulnerable. Populations are decreasing globally.'
    },
    'lion': {
        'status': 'Vulnerable (VU)',
        'alert_required': True,
        'description': 'Vulnerable. Certain regional subpopulations are Critically Endangered.'
    },
    'giraffe': {
        'status': 'Vulnerable (VU)',
        'alert_required': True,
        'description': 'Vulnerable. Certain subspecies (e.g. Reticulated) are Endangered.'
    },
    'wild_boar': {
        'status': 'Least Concern (LC)',
        'alert_required': False,
        'description': 'Least Concern. Broadly distributed and highly adaptable.'
    },
    'rhinoceros': {
        'status': 'Ambiguous (Requires Specific Identification)',
        'alert_required': False,
        'description': 'Status varies by species from Near Threatened (White Rhino) to Critically Endangered (Black, Javan, Sumatran).'
    },
    'zebra': {
        'status': 'Ambiguous (Requires Specific Identification)',
        'alert_required': False,
        'description': 'Status varies by species from Near Threatened (Plains) to Endangered (Grévy\'s).'
    },
    'bear': {
        'status': 'Ambiguous (Requires Specific Identification)',
        'alert_required': False,
        'description': 'Status varies by species from Least Concern (American Black, Brown) to Vulnerable (Polar, Panda, Sun, Sloth, Asiatic Black, Spectacled).'
    },
    'deer': {
        'status': 'Ambiguous (Requires Specific Identification)',
        'alert_required': False,
        'description': 'Status varies widely by specific species.'
    }
}

def get_conservation_info(species_name):
    """
    Returns the conservation metadata for a given species name.
    Expects the string to match YOLO classes (case-insensitive).
    """
    normalized_name = species_name.lower().replace(' ', '_')
    return CONSERVATION_DATA.get(normalized_name, {
        'status': 'Unknown',
        'alert_required': False,
        'description': 'Conservation status not mapped.'
    })
