import json
import pytest
import csv
import pandas as pd
 
 
 
@pytest.fixture
def mapping_json():
    with open("mapping.json") as f:
        return json.load(f)
   
   
@pytest.fixture
def source_data():
        return pd.read_csv("actual.csv")
   
   
@pytest.fixture
def target_data():
        return pd.read_csv("actual.csv")
   
   
def test_direct_mapping_source_target_exists(
    mapping_json,
    source_columns,
    target_columns):
   
    failures  = []
   
    for mapping in mapping_json["direct_mapping"]:
       
        source_columns =  mapping["source_field"]
        target_columns =  mapping["target_field"]
       
        assert source_columns in source_data.columns, (
            f"Missing source column : {source_columns}"
        )
       
        assert target_columns in target_data.columns, (
             f"Missing target column : {target_columns}"
        )
   
    source_values = (
        source_data[source_columns]
        .fillna("")
        .astype(str)
        .tolist()
    )
   
    target_values = (
        source_data[target_columns]
        .fillna("")
        .astype(str)
        .tolist()
    )
       
    if source_values != target_values:
        failures.append(
            f"{source_columns} -> {target_columns}"
        )
       
    assert not failures, "\n".join(failures)
   
   
       
 
 


