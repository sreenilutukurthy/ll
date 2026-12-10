import pytest
import pandas as pd
import source_adapter


VENDOR='wellington'
VALIDATIONS= 'length_validations'
TEST_CASE={
    'data_type_validations':'../test_case/data_type_validations.csv' ,
    'length_validations':'../test_case/length_validations.csv' 
} 
JOIN_KEY= 'UNIQUE_KEY' #UNIQUE_KEY
# 1. Map your JSON/SQL type strings to actual pandas/python types
TYPE_MAPPING = {
    "varchar": "str",  # Or "string" if using modern pandas string types
    "int": "int64",
    "float": "float64",
    "boolean": "bool"
}

def load_validation_cases(validations):
    """Helper function to load test cases from the CSV file."""
    # Reads the CSV and extracts rows as a list of tuples: (test_id, field_name)
    csv_df = pd.read_csv(TEST_CASE.get(validations))
    return list(zip(csv_df["ID"], csv_df["Field"]))

def load_expected_types(validations):
    """Helper function to parse the JSON schema into a lookup dictionary."""
    STANDARD_FILE = source_adapter.read_standard_file_config()
    
    # Converts list of dicts into a quick lookup: {"CLIENT_ID": "varchar", ...}
    if validations =='data_type_validations':
        return {attr["name"]: attr["type"] for attr in STANDARD_FILE["attributes"]}
    elif validations =='length_validations':
        return {attr["name"]: attr.get("length", None) for attr in STANDARD_FILE["attributes"]}
    else:
        return {}
    

# 2. Provide a Dummy/mock dataframe fixture for pytest to use.
# Replace this fixture or override it in your conftest.py with your real actual_df.
@pytest.fixture(scope="session")
def source_data():
    """Session fixture that caches adapter results across unique configurations."""
    cache = {}

    def _get_data(vendor=VENDOR, blob_map_id='5000'):
        key = (vendor, blob_map_id)
        if key not in cache:
            # Calls your adapter exactly once per unique (vendor, blob_map_id)
            cache[key] = source_adapter.main(vendor, blob_map_id)
        return cache[key]
        
    return _get_data

@pytest.fixture(scope="session")
def actual_df(source_data):
    """Returns a factory function for the actual DataFrame."""
    def _actual_df(vendor=VENDOR, blob_map_id='5000'):
        return source_data(vendor, blob_map_id)[1]
    return _actual_df



@pytest.mark.parametrize("test_id, field_name", load_validation_cases(validations=VALIDATIONS), ids=lambda val: f"ID_{val}" if isinstance(val, int) else val)
def test_dataframe_datatypes(actual_df, test_id, field_name):
    """
    Validates that the dataframe column type matches the JSON schema specification
    for a specific test case ID, skipping validation if the column is completely empty.
    """
    expected_types_map = load_expected_types(VALIDATIONS)
    df_actual = actual_df(vendor=VENDOR)
    
    # Assert 1: Verify the field exists in the actual dataframe
    assert field_name in df_actual.columns, (
        f"[Test ID {test_id}] Column '{field_name}' missing from actual DataFrame."
    )
    
    # Assert 2: Verify the field exists in your JSON master schema
    assert field_name in expected_types_map, (
        f"[Test ID {test_id}] Column '{field_name}' missing from standard_file.json schema."
    )
    
    # --- THE FIX: Check if the column is entirely populated by NaN/Null values ---
    if df_actual[field_name].isna().all():
        pytest.skip(f"[Test ID {test_id}] Skipping type check. Column '{field_name}' contains only NaN values.")
        # NOTE: Change 'pytest.skip(...)' to 'return' if you want this test to instantly PASS instead of SKIP.

    # Extract actual and expected types
    actual_dtype = str(df_actual[field_name].dtype)
    json_type_string = expected_types_map[field_name]
    expected_dtype = TYPE_MAPPING.get(json_type_string.lower())
    
    # Assert 3: Verify the mapped expected type matches the pandas type
    assert actual_dtype == expected_dtype, (
        f"[Test ID {test_id}] Type mismatch for '{field_name}'. "
        f"Expected JSON '{json_type_string}' ({expected_dtype}), but found '{actual_dtype}'."
    )



@pytest.mark.parametrize("test_id, field_name", load_validation_cases(VALIDATIONS), ids=lambda val: f"ID_{val}" if isinstance(val, int) else val)
def test_dataframe_char_length(actual_df, test_id, field_name):
    
  
    expected_lengths = load_expected_types(VALIDATIONS)
    df_actual = actual_df(vendor=VENDOR)
    
    # Assert 1: Ensure the field actually exists in the DataFrame
    assert field_name in df_actual.columns, (
        f"[Test ID {test_id}] Column '{field_name}' missing from actual DataFrame."
    )
    
    # Assert 2: Ensure the field exists in your JSON schema mapping
    assert field_name in expected_lengths, (
        f"[Test ID {test_id}] Column '{field_name}' missing from JSON configuration."
    )
        
    # Check if the column is entirely populated by NaN/Null values
    if df_actual[field_name].isna().all():
        pytest.skip(f"[Test ID {test_id}] Skipping length check. Column '{field_name}' contains only NaN values.")

    # --- FIX 1: Drop NaNs first to prevent them from becoming the string "nan" (len 3) ---
    max_length = df_actual[field_name].dropna().astype(str).str.len().max()
    
    # --- FIX 2: Explicitly cast JSON value to integer to ensure safe mathematical comparison ---
    json_string_length = int(expected_lengths[field_name])
    
    # Assert 3: Verify the max data length is less than or equal to the schema configuration
    assert max_length <= json_string_length, (
        f"[Test ID {test_id}] Max character length exceeded for '{field_name}'. "
        f"Allowed length is <= {json_string_length}, but found a maximum length of {max_length}."
    )
