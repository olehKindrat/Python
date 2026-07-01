# Generate User Data for Testing

from faker import Faker

fake = Faker()

# Mapping of state abbreviations to full names
STATE_ABBREVIATION_TO_NAME = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas',
    'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware',
    'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho',
    'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas',
    'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi',
    'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada',
    'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
    'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma',
    'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina',
    'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
    'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia',
    'WI': 'Wisconsin', 'WY': 'Wyoming'
}


def generate_user(user_type="US"):
    if user_type.upper() == "US":
        # Only use 50 states, not territories
        state_abbr = fake.state_abbr(include_territories=False, include_freely_associated_states=False)
        return {
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.unique.email(),
            "password": "Asme2026!",
            "phone": fake.phone_number()[:15],  # Limit to 15 chars
            "address_line_1": fake.street_address(),
            "city": fake.city(),
            "country": "United States",
            "state": state_abbr,
            "state_name": STATE_ABBREVIATION_TO_NAME.get(state_abbr, state_abbr),
            "zip_code": fake.postcode(),
        }

    return {
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "email": fake.unique.email(),
        "password": "Asme2026!",
        "phone": fake.phone_number()[:15],
        "address_line_1": fake.street_address(),
        "city": fake.city(),
        "country": "Canada",
        "province": "Ontario",
        "postal_code": "M5V 3A8",
    }
