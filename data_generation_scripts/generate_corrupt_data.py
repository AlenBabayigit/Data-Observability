import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

# Read the original employee data
df = pd.read_csv('../data/employee.csv')

# Create a copy for corruption
corrupt_df = df.copy()

# Convert SSN to string type to allow for invalid values
corrupt_df['SSN'] = corrupt_df['SSN'].astype(str)

# 1. Freshness Issues
# Add a timestamp column and make some records old
corrupt_df['last_updated'] = datetime.now()
old_date = datetime.now() - timedelta(days=30)
corrupt_df.loc[random.sample(range(len(corrupt_df)), 20), 'last_updated'] = old_date

# 2. Volume Issues
# First remove some records
indices_to_drop = random.sample(range(len(corrupt_df)), 10)
corrupt_df = corrupt_df.drop(indices_to_drop)

# Reset index after dropping rows
corrupt_df = corrupt_df.reset_index(drop=True)

# Then add duplicate records
# We'll create 5 pairs of duplicates (10 records total in duplicate pairs)
duplicate_indices = random.sample(range(len(corrupt_df)), 5)
duplicates = corrupt_df.iloc[duplicate_indices].copy()
# Add a flag to identify these as duplicates
duplicates['is_duplicate'] = True
corrupt_df['is_duplicate'] = False
corrupt_df = pd.concat([corrupt_df, duplicates])

# Reset index after adding duplicates
corrupt_df = corrupt_df.reset_index(drop=True)

# Remove the flag column before saving
corrupt_df = corrupt_df.drop('is_duplicate', axis=1)

# 3. Schema Issues
# Add invalid SSNs
indices_for_invalid_ssn = random.sample(range(len(corrupt_df)), 15)
corrupt_df.loc[indices_for_invalid_ssn, 'SSN'] = 'invalid_ssn'

# Add missing values
columns_to_nullify = ['Name', 'Surname', 'Email', 'Salary']
for col in columns_to_nullify:
    indices_for_null = random.sample(range(len(corrupt_df)), 8)
    corrupt_df.loc[indices_for_null, col] = np.nan

# Add invalid email formats
indices_for_invalid_email = random.sample(range(len(corrupt_df)), 10)
corrupt_df.loc[indices_for_invalid_email, 'Email'] = 'invalid_email'

# 4. Distribution Issues
# Add salary outliers
indices_for_high_salary = random.sample(range(len(corrupt_df)), 5)
indices_for_low_salary = random.sample(range(len(corrupt_df)), 5)
corrupt_df.loc[indices_for_high_salary, 'Salary'] = [random.randint(1000000, 5000000) for _ in range(5)]
corrupt_df.loc[indices_for_low_salary, 'Salary'] = [random.randint(1000, 5000) for _ in range(5)]

# Add inconsistent name formats
indices_for_upper_name = random.sample(range(len(corrupt_df)), 8)
indices_for_lower_surname = random.sample(range(len(corrupt_df)), 8)
corrupt_df.loc[indices_for_upper_name, 'Name'] = corrupt_df.loc[indices_for_upper_name, 'Name'].str.upper()
corrupt_df.loc[indices_for_lower_surname, 'Surname'] = corrupt_df.loc[indices_for_lower_surname, 'Surname'].str.lower()

# 5. Lineage Issues
# Add a source column to track data lineage
corrupt_df['data_source'] = 'original'
indices_for_manual = random.sample(range(len(corrupt_df)), 20)
indices_for_system = random.sample(range(len(corrupt_df)), 15)
corrupt_df.loc[indices_for_manual, 'data_source'] = 'manual_entry'
corrupt_df.loc[indices_for_system, 'data_source'] = 'system_import'

# Add a version column
corrupt_df['version'] = 1
indices_for_version2 = random.sample(range(len(corrupt_df)), 25)
corrupt_df.loc[indices_for_version2, 'version'] = 2

# Save the corrupted dataset
corrupt_df.to_csv('../data/corrupt_employee.csv', index=False)
print("\nGenerated corrupt_employee.csv with various data quality issues")

# Print summary of issues
print("\nSummary of introduced data quality issues:")
print(f"1. Freshness: {len(corrupt_df[corrupt_df['last_updated'] == old_date])} old records")
print(f"2. Volume: Randomly duplicate records and dropped records")
print(f"3. Schema: {len(corrupt_df[corrupt_df['SSN'] == 'invalid_ssn'])} invalid SSNs")
print(f"4. Distribution: {len(corrupt_df[corrupt_df['Salary'] > 1000000])} salary outliers")
print(f"5. Lineage: {len(corrupt_df[corrupt_df['data_source'] != 'original'])} modified records "
      f"(manual entry or system_import)")
