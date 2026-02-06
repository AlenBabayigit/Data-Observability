import great_expectations as ge
from great_expectations.exceptions import DataContextError
import pandas as pd
from datetime import datetime, timedelta
import os
import numpy as np
import json


class DataObservabilityMonitor:
    def __init__(self, data_path):
        self.data_path = data_path
        # Read SSN as string and Salary as float, replace NaN with None
        self.df = pd.read_csv(data_path, dtype={
            'SSN': str,
            'Salary': float
        }).replace({np.nan: None})
        
        # Get the directory of the current data file
        data_dir = os.path.dirname(data_path)
        original_data_path = os.path.join(data_dir, "employee.csv")
        
        # Only read original dataset if it exists and is different from current dataset
        if os.path.exists(original_data_path) and original_data_path != data_path:
            self.original_df = pd.read_csv(original_data_path, dtype={
                'SSN': str,
                'Salary': float
            }).replace({np.nan: None})
        else:
            self.original_df = self.df.copy()
            
        try:
            self.context = ge.get_context()
            
            # Create expectation suite if it doesn't exist
            try:
                self.context.get_expectation_suite("employee_suite")
            except DataContextError:
                self.context.create_expectation_suite("employee_suite")

            # Add pandas datasource if it doesn't exist
            try:
                self.context.get_datasource("pandas")
            except (KeyError, ValueError):
                self.context.add_datasource(
                    name="pandas",
                    module_name="great_expectations.datasource",
                    class_name="PandasDatasource",
                    batch_kwargs_generators={
                        "default": {
                            "class_name": "RuntimeBatchKwargsGenerator",
                            "module_name":
                                "great_expectations.datasource.batch_kwargs_generator.runtime_batch_kwargs_generator",
                        }
                    }
                )
        except Exception as e:
            raise Exception(f"Failed to initialize Great Expectations context: {str(e)}")

    def _convert_to_python_types(self, obj):
        """Convert NumPy and Pandas types to Python native types"""
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            if pd.isna(obj) or np.isinf(obj):
                return None
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return [self._convert_to_python_types(item) for item in obj.tolist()]
        elif isinstance(obj, pd.Series):
            return {k: self._convert_to_python_types(v) for k, v in obj.to_dict().items()}
        elif isinstance(obj, pd.DataFrame):
            return [self._convert_to_python_types(record) for record in obj.to_dict('records')]
        elif isinstance(obj, dict):
            return {key: self._convert_to_python_types(value) for key, value in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._convert_to_python_types(item) for item in obj]
        elif hasattr(obj, '__dict__'):
            return self._convert_to_python_types(obj.__dict__)
        return obj

    @staticmethod
    def _safe_json_serialize(obj_):
        """Safely serialize an object to JSON"""
        def default_handler(obj_):
            if isinstance(obj_, (np.integer, np.int64)):
                return int(obj_)
            elif isinstance(obj_, (np.floating, np.float64)):
                if pd.isna(obj_) or np.isinf(obj_):
                    return None
                return float(obj_)
            elif isinstance(obj_, np.ndarray):
                return obj_.tolist()
            elif isinstance(obj_, pd.Series):
                return obj_.to_dict()
            elif isinstance(obj_, pd.DataFrame):
                return obj_.to_dict('records')
            elif isinstance(obj_, pd.Timestamp):
                return obj_.isoformat()
            elif isinstance(obj_, datetime):
                return obj_.isoformat()
            raise TypeError(f"Object of type {type(obj_)} is not JSON serializable")

        return json.loads(json.dumps(obj_, default=default_handler))

    def check_schema(self):
        """Check data schema and types"""
        expectations = {
            "SSN": {
                "type": "object",
                "length": 11,
                "pattern": r"^\d{11}$"
            },
            "Name": {
                "type": "object",
                "not_null": True
            },
            "Surname": {
                "type": "object",
                "not_null": True
            },
            "Email": {
                "type": "object",
                "pattern": r"^[a-zA-Z0-9._%+\u0131\u0130\u0069\u0307-]+@company\.com$"
            },
            "Salary": {
                "type": "float",
                "min": 15000,
                "max": 50000
            }
        }
        
        results = {}
        invalid_records = []
        
        # Create a new validator for each check
        for column, rules in expectations.items():
            batch_kwargs = {
                "datasource": "pandas",
                "dataset": self.df,
                "data_connector": "default",
                "data_asset_name": "employee_data"
            }
            
            # Create a new batch for each check
            batch = self.context.get_batch(
                batch_kwargs=batch_kwargs,
                expectation_suite_name="employee_suite"
            )
            
            if rules.get("type"):
                try:
                    results[f"{column}_type"] = batch.expect_column_values_to_be_of_type(
                        column, rules["type"]
                    ).to_json_dict()
                except Exception as e:
                    results[f"{column}_type"] = {"success": False, "error": str(e)}
                    
            if rules.get("not_null"):
                try:
                    results[f"{column}_not_null"] = batch.expect_column_values_to_not_be_null(
                        column
                    ).to_json_dict()
                except Exception as e:
                    results[f"{column}_not_null"] = {"success": False, "error": str(e)}
                    
            if rules.get("pattern"):
                try:
                    results[f"{column}_pattern"] = batch.expect_column_values_to_match_regex(
                        column, rules["pattern"]
                    ).to_json_dict()
                except Exception as e:
                    results[f"{column}_pattern"] = {"success": False, "error": str(e)}
                    
            if rules.get("min") is not None:
                try:
                    results[f"{column}_min"] = batch.expect_column_values_to_be_between(
                        column, min_value=rules["min"]
                    ).to_json_dict()
                except Exception as e:
                    results[f"{column}_min"] = {"success": False, "error": str(e)}
                    
            if rules.get("max") is not None:
                try:
                    results[f"{column}_max"] = batch.expect_column_values_to_be_between(
                        column, max_value=rules["max"]
                    ).to_json_dict()
                except Exception as e:
                    results[f"{column}_max"] = {"success": False, "error": str(e)}
        
        # Find records with nan or invalid_ssn
        for _, record in self.df.iterrows():
            if (pd.isna(record['Name']) or pd.isna(record['Surname'])
                    or pd.isna(record['Email']) or pd.isna(record['Salary'])
                    or record['SSN'] == 'invalid_ssn'):
                invalid_records.append(record.to_dict())
        
        results["invalid_records"] = invalid_records
        return results

    def check_freshness(self):
        """Check data freshness based on last_updated column"""
        if 'last_updated' not in self.df.columns:
            return {"error": "last_updated column not found"}

        current_time = datetime.now()
        max_allowed_age = timedelta(days=1)

        # Convert last_updated to datetime if it's not already
        self.df['last_updated'] = pd.to_datetime(self.df['last_updated'])

        # Calculate age of each record
        record_age = current_time - self.df['last_updated']

        # Count fresh records (less than max_allowed_age old)
        fresh_records = (record_age <= max_allowed_age).sum()
        total_records = len(self.df)

        # Calculate freshness percentage
        freshness_percentage = (fresh_records / total_records) * 100 if total_records > 0 else 0

        # Get stale records for reporting
        stale_records = self.df[record_age > max_allowed_age].copy()
        
        # Format the last_updated field in stale records
        stale_records['last_updated'] = stale_records['last_updated'].dt.strftime('%Y-%m-%d %H:%M:%S')

        result = {
            "total_records": total_records,
            "fresh_records": fresh_records,
            "stale_records": len(stale_records),
            "freshness_percentage": freshness_percentage,
            "stale_record_details": stale_records.to_dict('records') if not stale_records.empty else []
        }
        return self._convert_to_python_types(result)

    def check_volume(self):
        """Check data volume and completeness"""
        try:
            
            # Find dropped records (no match in any key identifier)
            dropped_records = []
            
            # First, get the indices of records that were dropped in generate_corrupt_data.py
            original_indices = set(range(len(self.original_df)))
            current_indices = set(range(len(self.df)))
            dropped_indices = original_indices - current_indices
            
            # Now check each record in the original dataset
            for idx, orig_record in self.original_df.iterrows():
                # Convert record to dict and handle numpy/pandas types
                orig_record_dict = self._convert_to_python_types(orig_record.to_dict())
                
                # Check for matches in SSN, Name+Surname, or Email
                ssn_match = self.df['SSN'] == orig_record['SSN']
                name_surname_match = (self.df['Name'] == orig_record['Name']
                                      ) & (self.df['Surname'] == orig_record['Surname'])
                email_match = self.df['Email'] == orig_record['Email']
                
                # If no match in any identifier, consider it dropped
                if not (ssn_match.any() or name_surname_match.any() or email_match.any()):
                    dropped_records.append({
                        'record': orig_record_dict,
                        'was_dropped_by_index': idx in dropped_indices
                    })
            
            # Check for duplicates
            df_for_duplicates = self.df.fillna('NULL_VALUE')
            key_columns = ['SSN', 'Name', 'Surname', 'Email']
            duplicates = df_for_duplicates[df_for_duplicates.duplicated(subset=key_columns, keep=False)]
            
            # Group the duplicates
            duplicate_groups = []
            if not duplicates.empty:
                duplicates = duplicates.sort_values(key_columns)
                for _, group in duplicates.groupby(key_columns):
                    if len(group) > 1:
                        # Convert group records to dict and handle numpy/pandas types
                        group_records = []
                        for _, record in group.iterrows():
                            record_dict = self._convert_to_python_types(record.to_dict())
                            group_records.append(record_dict)
                        duplicate_groups.append(group_records)
            
            result = {
                "dropped_records": len(dropped_records),
                "dropped_record_details": dropped_records,
                "duplicate_records": sum(len(group) for group in duplicate_groups),
                "duplicate_groups": duplicate_groups
            }
            return self._safe_json_serialize(result)
        except Exception as e:
            return {
                "error": f"Failed to analyze volume: {str(e)}",
                "dropped_records": 0,
                "dropped_record_details": [],
                "duplicate_records": 0,
                "duplicate_groups": []
            }

    def check_distribution(self):
        """Check data distribution and outliers"""
        try:
            # Handle missing values in Salary column
            valid_salaries = self.df['Salary'].dropna()
            if len(valid_salaries) == 0:
                return {
                    "error": "No valid salary values found",
                    "salary_statistics": {},
                    "outliers_count": 0,
                    "outlier_percentage": 0,
                    "outliers": [],
                    "missing_values": int(self.df['Salary'].isna().sum())
                }

            # Calculate basic statistics manually to ensure we have all values
            stats_dict = {
                "count": len(valid_salaries),
                "mean": float(valid_salaries.mean()),
                "std": float(valid_salaries.std()),
                "min": float(valid_salaries.min()),
                "max": float(valid_salaries.max())
            }
            
            # Calculate percentiles manually
            try:
                stats_dict["25%"] = float(valid_salaries.quantile(0.25))
                stats_dict["50%"] = float(valid_salaries.quantile(0.50))
                stats_dict["75%"] = float(valid_salaries.quantile(0.75))
            except Exception as e:
                return {
                    "error": f"Failed to calculate percentiles: {str(e)}",
                    "salary_statistics": stats_dict,
                    "outliers_count": 0,
                    "outlier_percentage": 0,
                    "outliers": [],
                    "missing_values": int(self.df['Salary'].isna().sum())
                }
            
            # Calculate outliers using iqr method
            q1 = stats_dict["25%"]
            q3 = stats_dict["75%"]
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            # Find statistical outliers
            statistical_outliers = self.df[
                (self.df['Salary'].notna()) & 
                ((self.df['Salary'] < lower_bound) | (self.df['Salary'] > upper_bound))
            ]
            
            # Find business rule outliers (salary < 15000)
            business_outliers = self.df[
                (self.df['Salary'].notna()) & 
                (self.df['Salary'] < 15000)
            ]
            
            # Combine both types of outliers
            all_outliers = pd.concat([statistical_outliers, business_outliers]).drop_duplicates()
            
            result = {
                "salary_statistics": stats_dict,
                "outliers_count": len(all_outliers),
                "outlier_percentage": float(len(all_outliers) / len(valid_salaries) * 100),
                "outliers": all_outliers.to_dict('records'),
                "missing_values": int(self.df['Salary'].isna().sum())
            }
            return self._safe_json_serialize(result)
        except Exception as e:
            return {
                "error": f"Failed to analyze distribution: {str(e)}",
                "salary_statistics": {},
                "outliers_count": 0,
                "outlier_percentage": 0,
                "outliers": [],
                "missing_values": int(self.df['Salary'].isna().sum())
            }

    def check_lineage(self):
        """Check data lineage and versioning"""
        if 'data_source' not in self.df.columns or 'version' not in self.df.columns:
            return {"error": "Lineage columns not found"}

        source_distribution = self.df['data_source'].value_counts().to_dict()
        version_distribution = self.df['version'].value_counts().to_dict()

        return {
            "source_distribution": source_distribution,
            "version_distribution": version_distribution
        }

    def run_all_checks(self):
        """Run all data observability checks"""
        result = {
            "schema": self.check_schema(),
            "freshness": self.check_freshness(),
            "volume": self.check_volume(),
            "distribution": self.check_distribution(),
            "lineage": self.check_lineage()
        }
        return self._safe_json_serialize(result)

    def format_result(self, result):
        """Format a single result for better readability"""
        if isinstance(result, dict):
            if "success" in result:
                status = "PASS" if result["success"] else "FAIL"
                if "result" in result and "unexpected_count" in result["result"]:
                    return f"{status} (Unexpected: {result['result']['unexpected_count']})"
                return f"{status} {result.get('result', {}).get('observed_value', 'N/A')}"
            return {k: self.format_result(v) for k, v in result.items()}
        return result

    def get_corrupted_records(self, results):
        """Get records that failed any checks"""
        corrupted_records = []

        # Check schema violations
        for column, checks in results["schema"].items():
            for check_name, result in checks.items():
                # Handle both dictionary and boolean results
                is_success = result.get("success", True) if isinstance(result, dict) else result
                if not is_success:
                    if isinstance(result, dict) and "result" in result \
                            and "partial_unexpected_list" in result["result"]:
                        unexpected_values = result["result"]["partial_unexpected_list"]
                        if unexpected_values:
                            # Get the rows with these values
                            mask = self.df[column].isin(unexpected_values)
                            corrupted_rows = self.df[mask]
                            if not corrupted_rows.empty:
                                corrupted_records.append({
                                    "column": column,
                                    "check": check_name,
                                    "records": corrupted_rows.to_dict('records')
                                })

        # Check volume issues
        volume = results["volume"]
        if volume["dropped_records"] > 0:
            # Get rows with any missing values
            missing_rows = self.df[self.df.isnull().any(axis=1)]
            if not missing_rows.empty:
                corrupted_records.append({
                    "type": "dropped_records",
                    "records": missing_rows.to_dict('records')
                })

        if volume["duplicate_groups"]:
            # Add all duplicate groups
            for group in volume["duplicate_groups"]:
                # Remove the row_hash from the records before displaying
                clean_group = []
                for record in group:
                    clean_record = {k: v for k, v in record.items() if k != 'row_hash'}
                    clean_group.append(clean_record)
                corrupted_records.append({
                    "type": "duplicate_records",
                    "records": clean_group
                })

        # Check distribution issues
        distribution = results["distribution"]
        if distribution["outliers_count"] > 0:
            # Calculate outliers using IQR method
            salary_stats = self.df['Salary'].describe()
            q1 = salary_stats['25%']
            q3 = salary_stats['75%']
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr

            outliers = self.df[(self.df['Salary'] < lower_bound) | (self.df['Salary'] > upper_bound)]
            if not outliers.empty:
                corrupted_records.append({
                    "type": "outliers",
                    "records": outliers.to_dict('records')
                })

        return corrupted_records

    def print_checks(self, results):
        """Print only the check results in a formatted way"""
        print(r"//////////////////////////////////// DATA OBSERVABILITY CHECKS \\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\ ")
        print("=" * 100)

        # Schema Checks
        print("\n****************************************** "
              "Schema Checks *******************************************\n")
        for column, checks in results["schema"].items():
            if column != "invalid_records":
                print(f"{column}:")
                for check_name, result in checks.items():
                    print(f"  {check_name}: {self.format_result(result)}")
        
        # Print records with nan or invalid_ssn
        if "invalid_records" in results["schema"] and results["schema"]["invalid_records"]:
            print("\nRecords with Missing or Invalid Values:")
            print("=" * 50)
            for record in results["schema"]["invalid_records"]:
                print(f"{{{record['SSN']}, {record['Name']}, "
                      f"{record['Surname']}, {record['Email']}, {record['Salary']}}}")

        # Freshness Check
        print("\n***************************************** "
              "Freshness Check ******************************************\n")
        freshness = results["freshness"]
        if "error" in freshness:
            print(f"Error: {freshness['error']}")
        else:
            print(f"Fresh Records: {freshness['fresh_records']} / {freshness['total_records']}")
            print(f"Freshness: {freshness['freshness_percentage']:.2f}%")
            if freshness['stale_records'] > 0:
                print("\nStale Records:")
                print("-" * 50)
                for record in freshness['stale_record_details']:
                    last_updated = record.get('last_updated')
                    if isinstance(last_updated, pd.Timestamp):
                        last_updated = last_updated.strftime('%Y-%m-%d %H:%M:%S')
                    print(f"{{{record.get('SSN', 'N/A')}, {record.get('Name', 'N/A')}, {record.get('Surname', 'N/A')}, "
                          f"{record.get('Email', 'N/A')}, {record.get('Salary', 'N/A')}, {last_updated}}}")

        # Volume Check
        print("\n******************************************* "
              "Volume Check *******************************************\n")
        volume = results["volume"]
        
        # Print dropped records
        if volume['dropped_records'] > 0:
            print(f"Dropped Records ({volume['dropped_records']}):")
            print("=" * 50)
            for record_info in volume['dropped_record_details']:
                record = record_info['record']
                status = "Dropped by index" if record_info['was_dropped_by_index'] else "Dropped by corruption"
                print(f"[{status}] {{{record.get('SSN', 'N/A')}, {record.get('Name', 'N/A')}, "
                      f"{record.get('Surname', 'N/A')}, "
                      f"{record.get('Email', 'N/A')}, {record.get('Salary', 'N/A')}}}")
        else:
            print("No dropped records found.")
        
        # Print duplicate records
        if volume['duplicate_records'] > 0:
            print(f"\nDuplicate Records ({volume['duplicate_records']}):")
            print("=" * 50)
            for i, group in enumerate(volume['duplicate_groups'], 1):
                print(f"\nGroup {i}:")
                print("-" * 30)
                for record in group:
                    print(f"{{{record.get('SSN', 'N/A')}, {record.get('Name', 'N/A')}, {record.get('Surname', 'N/A')}, "
                          f"{record.get('Email', 'N/A')}, {record.get('Salary', 'N/A')}}}")
        else:
            print("\nNo duplicate records found.")

        # Distribution Check
        print("\n**************************************** "
              "Distribution Check ****************************************\n")
        distribution = results["distribution"]
        print(f"Outliers: {distribution['outliers_count']} ({distribution['outlier_percentage']:.2f}%)")
        
        if distribution['outliers']:
            print("\nOutlier Records:")
            print("=" * 50)
            for record in distribution['outliers']:
                print(f"{{{record['SSN']}, {record['Name']}, {record['Surname']}, {record['Email']}, "
                      f"{record['Salary']}}}")

        # Lineage Check
        print("\n****************************************** "
              "Lineage Check *******************************************\n")
        lineage = results["lineage"]
        if "error" in lineage:
            print(f"Error: {lineage['error']}")
        else:
            print("Data Source Distribution:")
            print("-" * 50)
            for source, count in lineage['source_distribution'].items():
                print(f"{source}: {count} records")
            
            print("\nVersion Distribution:")
            print("-" * 50)
            for version, count in lineage['version_distribution'].items():
                print(f"Version {version}: {count} records")


if __name__ == "__main__":
    # Check normal data
    print("\n" + r"/////////////////////////////////////// "
                 r"NORMAL EMPLOYEE DATA \\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\ ")
    normal_monitor = DataObservabilityMonitor("../data/employee.csv")
    normal_results = normal_monitor.run_all_checks()
    normal_monitor.print_checks(normal_results)

    # Check corrupted data
    print("\n" + ("=" * 100) + "\n")
    print(r"////////////////////////////////////// CORRUPTED EMPLOYEE DATA \\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\ ")
    corrupt_monitor = DataObservabilityMonitor("../data/corrupt_employee.csv")
    corrupt_results = corrupt_monitor.run_all_checks()
    corrupt_monitor.print_checks(corrupt_results)
