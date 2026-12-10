import pytest
import pandas as pd
import source_adapter


VENDOR='msamlin'
TEST_CASE=f'../test_case/{VENDOR}_test_case.csv' 
JOIN_KEY= 'UNIQUE_KEY' #UNIQUE_KEY
BLOB_MAP_ID= 5477
ENV='sys' #'dev'


def _get_all_test_case_ids(test_type):
    """Helper function to feed filtered IDs to specific test methods based on Test_Type column."""
    try:
        df = pd.read_csv(TEST_CASE)
        print(f'READ THIS CSV {TEST_CASE}')
        # Strip trailing/leading spaces from columns to avoid matching issues
        df['Test_Type'] = df['Test_Type'].astype(str).str.strip()
        
        # Filter for rows matching the specific test type
        filtered_df = df[df['Test_Type'] == test_type]
        return filtered_df['ID'].dropna().tolist()
    except Exception as e:
        print(f"Error during test discovery collection for {test_type}: {e}")
        return []


@pytest.fixture(scope="session")
def test_case_dict():
    """Loads the CSV into a dictionary keyed by ID once per session."""
    try:
        _test_case_df = pd.read_csv(TEST_CASE)
        return _test_case_df.set_index('ID').to_dict(orient='index')
    except Exception as e:
        pytest.fail(f"Failed to load test case CSV setup: {e}")


@pytest.fixture(scope="session")
def source_data():
    """Session fixture that caches adapter results across unique configurations."""
    cache = {}

    def _get_data(vendor=VENDOR, blob_map_id=BLOB_MAP_ID):
        key = (vendor, blob_map_id)
        if key not in cache:
            # Calls your adapter exactly once per unique (vendor, blob_map_id)
            cache[key] = source_adapter.main(vendor, blob_map_id,env=ENV)
        return cache[key]
        
    return _get_data

@pytest.fixture(scope="session")
def expected_df(source_data):
    """Returns a factory function for the expected DataFrame."""
    def _expected_df(vendor=VENDOR, blob_map_id=BLOB_MAP_ID, ):
        return source_data(vendor, blob_map_id)[0]
    return _expected_df


@pytest.fixture(scope="session")
def actual_df(source_data):
    """Returns a factory function for the actual DataFrame."""
    def _actual_df(vendor=VENDOR, blob_map_id=BLOB_MAP_ID):
        return source_data(vendor, blob_map_id)[1]
    return _actual_df

# =====================================================================
# 3. TEST FUNCTION
# =====================================================================
# FIX 1: We use the helper function iterable here instead of the fixture reference

@pytest.mark.parametrize("test_case_id", _get_all_test_case_ids("verify_test_mapping"))
def test_mapping(test_case_id, test_case_dict, expected_df, actual_df):
    """Tests if a specific field matches between expected and target dataframes by matching on DUMMY_TEST_ID."""
    
    metadata = test_case_dict.get(test_case_id)
    print(metadata)
    assert metadata is not None, f"Test Case ID {test_case_id} not found in mapping dictionary."
    
    vendor = str(metadata["Vendor"]).lower()
    field = metadata["Field"]
    join_key = JOIN_KEY  # Define your join key

    df_expected = expected_df(vendor=vendor)
    df_actual = actual_df(vendor=vendor)

    # Safeguard: remove any accidental duplicate column headers in raw DataFrames
    df_expected = df_expected.loc[:, ~df_expected.columns.duplicated()]
    df_actual = df_actual.loc[:, ~df_actual.columns.duplicated()]
    
    # Ensure critical fields exist in both datasets before proceeding
    for df, name in [(df_expected, "expected"), (df_actual, "target")]:
        assert join_key in df.columns, f"Join key '{join_key}' missing from {name} DF for {vendor}"
        assert field in df.columns, f"Field '{field}' missing from {name} DF for {vendor}"

    # Deduplicate column list in case field == join_key
    expected_cols = list({join_key, field})
    actual_cols = list({join_key, field})

    # Merge expected and actual dataframes on the join key
    merged_df = pd.merge(
        df_expected[expected_cols], 
        df_actual[actual_cols], 
        on=join_key, 
        how="inner",  # Use 'outer' if you also want to test for missing IDs completely
        suffixes=("_expected", "_actual")
    )
    
    # 1. Extract and apply cleaning logic to standardise types
    if field == join_key:
        expected_series = merged_df[field].apply(clean_mixed_value)
        target_series   = merged_df[field].apply(clean_mixed_value)
    else:
        expected_series = merged_df[f"{field}_expected"].apply(clean_mixed_value)
        target_series   = merged_df[f"{field}_actual"].apply(clean_mixed_value)

    # Helper to strip out decimal discrepancies and whitespace
    def normalise_numeric_string(val):
        if pd.isna(val):
            return val
        try:
            # If it can be converted to a float, drop trailing zeros/decimals safely
            num = float(str(val).strip())
            # Convert to integer string if it's a whole number (e.g., 500000.00 -> "500000")
            if num.is_integer():
                return str(int(num))
            return str(num)
        except (ValueError, TypeError):
            # If it's a genuine word/text string, clean spaces and leave it alone
            return str(val).strip()

    # Apply the normalisation
    expected_series = expected_series.apply(normalise_numeric_string)
    target_series   = target_series.apply(normalise_numeric_string)

    # 2. Fill missing elements with a unique text token
    expected_series = expected_series.fillna("EMPTY_CELL").astype(str)
    target_series   = target_series.fillna("EMPTY_CELL").astype(str)

    # Assert series equality based on aligned records
    try:
        pd.testing.assert_series_equal(
            expected_series, 
            target_series, 
            check_names=False,
            obj=f"Failure in {test_case_id} ({vendor} - {field})"
        )

    except AssertionError as e:
        print(f"Test failed: direct mapping {field}")
        
        # Isolate rows where the values do not match
        mismatch_mask = expected_series != target_series
        
        # Extract a summary including the join_key so you know EXACTLY which record broke
        diff_df = pd.DataFrame({
            join_key: merged_df[join_key][mismatch_mask],
            "Expected Value": expected_series[mismatch_mask],
            "Actual Target Value": target_series[mismatch_mask]
        })
        
        print(f"\n\n[DIAGNOSTIC] Mismatched data rows found for Test Case {test_case_id}:")
        print(diff_df.head(10).to_string(index=False)) 
        
        raise AssertionError(f"Failure in {test_case_id} ({vendor} - {field})") from e


def clean_mixed_value(val):
    if pd.isna(val) or val is None:
        return None  
     
    val_str = str(val).strip()
    if val_str == "" or val_str.upper() in ["MISSING_VALUE", "NA", "NAN", "NULL"]:
        return None  
        
    return val



    
def test_dataframe_length(expected_df, actual_df):
    """Tests if the length of two dataframes match."""
    global VENDOR
    df_expected = expected_df(vendor=VENDOR)
    df_actual = actual_df(vendor=VENDOR)
    assert len(df_expected) == len(df_actual), f"Dataframe lengths differ: {len(df_expected)} vs {len(df_actual)}"
    

def test_data_types(expected_df, actual_df):
    """Tests if the data types match"""

def test_schema_drift(expected_df, actual_df):
    """Tests if the schema has drifted"""

@pytest.mark.parametrize("test_case_id", _get_all_test_case_ids("verify_unique_key"))
def test_unique_key_scenarios(test_case_id, test_case_dict, expected_df, actual_df):
    """Validates that unique keys match between expected and actual DataFrames regardless of row order."""
    metadata = test_case_dict.get(test_case_id)
    print(f"\nhere is the metadata: {metadata}")
    assert metadata is not None, f"Test Case ID {test_case_id} not found in mapping dictionary."
    
    vendor = str(metadata["Vendor"]).lower()
    field = metadata["Field"]

    # Evaluate both fixture functions to get the DataFrames
    df_expected = expected_df(vendor=vendor)
    df_actual = actual_df(vendor=vendor)

    # Safeguard: ensure key column exists in both DataFrames
    assert field in df_expected.columns, f"Key field '{field}' missing from expected DF for {vendor}"
    assert field in df_actual.columns, f"Key field '{field}' missing from actual DF for {vendor}"

    print(f"--- Checking KEY MATCHING between Expected and Actual for '{field}' ---")

    # Helper to normalize numeric/string keys consistently (e.g., 12345.0 -> "12345")
    def normalise_key(val):
        if pd.isna(val):
            return None
        # Strip leading/trailing spaces on the whole key AND around '_' delimiters
        val_str = "_".join(part.strip() for part in str(val).split("_"))
        try:
            num = float(val_str)
            if num.is_integer():
                return str(int(num))
            return str(num)
        except (ValueError, TypeError):
            return val_str

    # 1. Clean, sort, and reset index so row order differences don't cause false failures
    expected_keys = (
        df_expected[field]
        .apply(normalise_key)
        .dropna()
        .sort_values()
        .reset_index(drop=True)
    )
    
    actual_keys = (
        df_actual[field]
        .apply(normalise_key)
        .dropna()
        .sort_values()
        .reset_index(drop=True)
    )

    # 2. Verify no null keys exist
    assert df_expected[field].isna().sum() == 0, f"Null values found in expected '{field}'"
    assert df_actual[field].isna().sum() == 0, f"Null values found in actual '{field}'"

    # 3. Verify uniqueness within each dataset
    dup_expected = expected_keys[expected_keys.duplicated()].tolist()
    dup_actual = actual_keys[actual_keys.duplicated()].tolist()
    assert not dup_expected, f"Duplicate keys in expected DF for '{field}': {dup_expected[:10]}"
    assert not dup_actual, f"Duplicate keys in actual DF for '{field}': {dup_actual[:10]}"

    # 4. Verify exact set match with clear diagnostics before asserting full series equality
    missing_in_actual = sorted(list(set(expected_keys) - set(actual_keys)))
    extra_in_actual = sorted(list(set(actual_keys) - set(expected_keys)))

    if missing_in_actual or extra_in_actual:
        print(f"\n[DIAGNOSTIC] Key mismatch for Test Case {test_case_id} ({vendor} - {field}):")
        print(f"Expected count: {len(expected_keys)} | Actual count: {len(actual_keys)}")
        if missing_in_actual:
            print(f"Missing in Actual (first 10): {missing_in_actual[:10]}")
        if extra_in_actual:
            print(f"Extra in Actual (first 10): {extra_in_actual[:10]}")

    pd.testing.assert_series_equal(
        expected_keys,
        actual_keys,
        check_names=False,
        obj=f"Unique key mismatch in {test_case_id} ({vendor} - {field})"
    )



# Reconciliation check length of file
# Unique value test
# Data Type Validations
# Schema Drift check
# 

# python -m pytest -v test_source_adapter.py -k "310452 or 310451"
# python -m pytest -v test_source_adapter.py -k 310452
# python -m pytest -v test_source_adapter.py
# python -m pytest -v --tb=no test_source_adapter.py
