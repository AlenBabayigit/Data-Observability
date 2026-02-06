import pandas as pd
import random
from datetime import datetime

# Turkish names and surnames
first_names = [
    "Ahmet", "Mehmet", "Ayşe", "Fatma", "Mustafa", "Ali", "Zeynep", "Emine",
    "Hüseyin", "İbrahim", "Hatice", "Elif", "Hasan", "İsmail", "Aysel", "Zehra",
    "Osman", "Hüseyin", "Meryem", "Sultan", "Ramazan", "Ömer", "Esra", "Seda",
    "Murat", "Kemal", "Deniz", "Cem", "Burak", "Can", "Ebru", "Selma"
]

last_names = [
    "Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Yıldız", "Özdemir", "Arslan",
    "Doğan", "Kılıç", "Aydın", "Öztürk", "Şen", "Erdoğan", "Aktaş", "Özkan",
    "Kurt", "Koç", "Aslan", "Çetin", "Güneş", "Yıldırım", "Polat", "Özcan",
    "Korkmaz", "Çakır", "Şeker", "Yalçın", "Güzel", "Kara", "Özer", "Güler"
]


def generate_ssn():
    # Generate a valid Turkish SSN (11 digits)
    while True:
        ssn = ''.join([str(random.randint(0, 9)) for _ in range(11)])
        if ssn[0] != '0':  # First digit cannot be 0
            return ssn


def generate_email(name_, surname_):
    # Generate email based on name and surname
    name_ = name_.lower().replace('ı', 'i').replace('ğ', 'g').replace('ü', 'u').replace('ş', 's')\
        .replace('ö', 'o').replace('ç', 'c')
    surname_ = surname_.lower().replace('ı', 'i').replace('ğ', 'g').replace('ü', 'u').replace('ş', 's')\
        .replace('ö', 'o').replace('ç', 'c')
    return f"{name_}.{surname_}@company.com"


def generate_salary():
    # Generate salary between 15000 and 50000 TL
    return random.randint(15000, 50000)


# Generate 150 employees
num_employees = 150
employees = []

for _ in range(num_employees):
    name = random.choice(first_names)
    surname = random.choice(last_names)
    employee = {
        'SSN': generate_ssn(),
        'Name': name,
        'Surname': surname,
        'Email': generate_email(name, surname),
        'Salary': generate_salary(),
        'last_updated': datetime.now(),
        'data_source': 'system_import',  # All original data comes from system import
        'version': 1  # All original data is version 1
    }
    employees.append(employee)

# Create DataFrame and save to CSV
df = pd.DataFrame(employees)
df.to_csv('../data/employee.csv', index=False)
print(f"Generated {num_employees} employee records in employee.csv")
