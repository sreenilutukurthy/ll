from pathlib import Path
import sys , json, os
from datetime import datetime as dt
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))
from utilities import parse_camt053
from utilities.read_blob import read_blob_driver 
from utilities.azure_db_connection import AzureDatabaseConnection

from transform.standard_transform import *

from transform.standard_transform import *

from transform.custom_transform import custom_fx_currency_transform, custom_fx_pos_cur_par_and_pos_face, consolidate_fx_record_to_single_row, custom_conditional

# from validation import standard_validation
import pandas as pd, numpy as np

def read_automation_config(vendor):
    """Read in JSON Configuration per vendor, ensure your vendor has a json config file."""
    try:
        with open(os.path.join("source_adapter_config", f"{vendor}_config.json"), 'r', encoding='utf-8') as config:
            data = json.load(config)
            return data
        
    except FileNotFoundError as e:
        print(e)
    except json.JSONDecodeError as je:
        print(je)

def read_standard_file_config():
    """Read in Standard file JSON Configuration."""
    try:
        with open(os.path.join("source_adapter_config", f"standard_file.json"), 'r', encoding='utf-8') as config:
            data_attributes = json.load(config)
            return data_attributes
        
    except FileNotFoundError as e:
        print(e)
    except json.JSONDecodeError as je:
        print(je)        

def get_source_adapter_config(config_json, vendor):
    """Get the standard nested levels in the configuration to define teh rest of the Source Adapter Testing Framework"""
    try:
        direct_mapping= config_json.get('direct_mapping')
        transform_mapping= config_json.get('transform_mapping')
        validation_rules= config_json.get('validation_rules')
        unmapped= config_json.get('unmapped')
        format_fields= config_json.get('format_fields',None)
        return direct_mapping , transform_mapping, validation_rules, unmapped, format_fields
    except Exception as e:
        print(f'Errors reading source adapter config {vendor} - {e}')

def get_source_adapter_blob_map(source_adapter_blob_map,env):
    try:
        sys= AzureDatabaseConnection(env=env,config_section='database')
        sys_conn=sys.get_database_connection()
        cursor= sys_conn.cursor()
        sql= f"SELECT VENDOR_SOURCE_BLOB,STANDARD_FILE FROM TESTING.SOURCE_ADAPTER_BLOB_MAP WHERE SOURCE_ADAPTER_BLOB_MAP_ID=  {str(source_adapter_blob_map)}"
        # print(sql)
        cursor.execute(sql)
        result= cursor.fetchone()
        return str(result[0]), str(result[1])
    except Exception as e:
        print(e)


def format_data(source_data , format_fields, vendor):
    try:        
        for ff in format_fields:
            if ff.get('type')=='format_date':
                col_name = ff.get('name')
                # print(source_data[ff.get('name')].head())
                import re
                if re.search('bankofamerica',vendor):# Handles both bankofamerica arch and hcc
                    source_data[ff.get('name')]= pd.to_datetime(source_data[ff.get('name')]).dt.date

                if vendor in ['kyriba','map','beazley'] or (vendor =='brit' and col_name=='Maturity Date') :
                    possible_formats = ['%m/%d/%Y', '%d-%b-%Y']
                else :
                    possible_formats = ['%d/%m/%Y', '%d-%b-%Y', '%Y%m%d', '%d%m%Y', '%Y/%m/%d', '%m/%d/%Y']

                parsed_series = pd.to_datetime(source_data[col_name], errors='coerce', format=possible_formats[0])
                
                for fmt in possible_formats[1:]:
                    # Wherever parsing failed (is null), try the next format
                    failed_mask = parsed_series.isna() & source_data[col_name].notna()
                    if not failed_mask.any():
                        break
                    parsed_series[failed_mask] = pd.to_datetime(source_data[col_name][failed_mask], errors='coerce', format=fmt)

                # 3. Standardise the output format to YYYY-MM-DD
                source_data[col_name] = parsed_series.dt.strftime('%Y-%m-%d')
        

        return source_data
    except Exception as e:
        print(f'Error during data formatting: {e}')
        return source_data

def produce_direct_map(direct_mapping, source_data):
    
    source_data.columns = source_data.columns.str.upper()
    source_data = source_data.astype(str)
    
    for col in source_data.columns:
        if "AMOUNT" in col or "PRICE" in col or "TOTAL" in col or 'PAR QUANTITY' in col:
            source_data[col] = source_data[col].str.replace(",", "", regex=False)
            
    stage_1= source_data.copy()

    try:
        tgt_field= None
        for dm in direct_mapping:
            tgt_field=dm.get('target_field')
            stage_1[dm.get('target_field')]= source_data[str(dm.get('source_field')).upper()]
        return stage_1
    except Exception as e:
        print(f'Error producing Direct Mapping {e} {tgt_field}' )

def produce_transform_map(transform_mapping,vendor, file_path, stage_1):
    """Produce Tranformation Mapping"""
    stage_2= stage_1.copy()
    if vendor =='socgen':
        import re
        pattern = r"[EF]{2}.{2}"
        match= re.search(pattern,file_path)
        if match:
            fname_strip = match.group()
    try:
        for transform in transform_mapping:
            if transform.get('type')=='identifier_type_transform':
               stage_2= identifier_type_transform(transform.get('target_field',{}), transform.get('source'), transform.get('if_then',{}),transform.get('else_value',{}), stage_2)
            if transform.get('type')=='complex_conditional_transform':
               stage_2= complex_conditional_transform(transform.get('target_field',{}), transform.get('conditions',{}), transform.get('logical_gate',{}),transform.get('if_value_source',{}), transform.get('else_value_source',{}), stage_2)
            if transform.get('type')=='conditional_concat_transform':
               stage_2= conditional_concat_transform(transform.get('target_field',{}), transform.get('condition_field',{}), transform.get('operator',{}),transform.get('condition_value',{}), transform.get('if_columns_to_join',{}), transform.get('else_columns_to_join',{}), stage_2)
            if transform.get('type')=='evaluate_identifier_source':
               stage_2= evaluate_identifier_source(transform.get('target_field',{}), transform.get('sources',{}), transform.get('else_value',{}), stage_2)
            if transform.get('type')=='match_conditional':
               stage_2= match_conditional(transform.get('target_field',{}), transform.get('check_col',{}), transform.get('match_str',{}),transform.get('col_c',{}),transform.get('fallback_col_or_val',{}), stage_2)
            if transform.get('type')=='concat':
                _source = [n for n in transform.get('source')]
                stage_2= concat_transform(
                            transform.get('target_field', {}),  # Arg 1: target_field
                            _source,                            # Arg 2: columns_to_join
                            transform.get('sep'),               # Arg 3: sep
                            transform.get("transformed_sources"), # Arg 4: transformed_sources  <-- BEFORE stage_2!
                            stage_2                             # Arg 5: source_data (stage_2) <-- LAST!
                        )
            if transform.get('type')=='default':
                if vendor in ['socgen'] and transform.get('target_field',{})=='SOURCE':
                    # To accommodate the EF in the file name of SOCGEN
                    stage_2= default_transform(transform.get('target_field',{}), transform.get('value',{}) + fname_strip, stage_2)
                else:
                    stage_2= default_transform(transform.get('target_field',{}), transform.get('value',{}), stage_2)
            if transform.get('type')=='literal_conditional':
                _source = transform.get('source')
                stage_2= literal_conditional_transform(transform.get('target_field',{}),transform.get('if_then',{}),transform.get('else_value',{}),_source, stage_2)
            # if transform.get('type')=='custom':
            #     stage_2= resolve_security_id_type(transform.get('target_field',{}), transform.get('if_then',{}), transform.get('else_value',{}),transform.get('source').upper(), stage_2)
            if transform.get('type')=='conditional':
                stage_2= conditional_transform(transform.get('target_field',{}), transform.get('if_then',{}), transform.get('else_value',{}),transform.get('source').upper(), stage_2,transform.get('operator'),transform.get('fallback_value') )
            if transform.get('type')=='postfix':
                stage_2= postfix_transform(transform.get('target_field',{}), transform.get('source',{}).upper(), transform.get('value',{}), stage_2)
            if transform.get('type')=='prefix':
                stage_2= prefix_transform(transform.get('target_field',{}), transform.get('source',{}).upper(), transform.get('value',{}), stage_2)  
            if transform.get('type')=='prefix_and_postfix':
                value = [n.upper() for n in transform.get('value')]
                stage_2 = prefix_and_postfix_transform(transform.get('target_field',{}),transform.get('source',{}).upper(),value[0],value[1], stage_2)
            if transform.get('type')=='custom_concat':
                stage_2= custom_concat(transform.get('target_field',{}),transform.get('source',{}),stage_2)
            if transform.get('type')=='split_text_and_add_text':
                stage_2= split_text_and_add_text(transform.get('target_field',{}),transform.get('source',{}).upper(), transform.get('value',{}),stage_2)
            if transform.get('type')=='split_numeric':
                stage_2= split_numeric(transform.get('target_field',{}),transform.get('source',{}).upper(),stage_2)
            if transform.get('type')=='extract_left_of_currency':
                stage_2= extract_left_of_currency(transform.get('target_field',{}),transform.get('source',{}).upper(),stage_2)
            if transform.get('type')=='trunc':
                stage_2= field_value_trunc(transform.get('position',{}), transform.get('length',{}), transform.get('target_field',{}),transform.get('source',{}).upper(),stage_2)
            if transform.get('type')=='process_forward_currency_priority':
                stage_2= process_forward_currency_priority(transform.get('target_field'), transform.get('check_col'), transform.get('match_str'),transform.get('buy_col'), transform.get('sell_col'), transform.get('fallback_col'),stage_2)
            if transform.get('type') == 'process_pair_amount_sign':
                raw_ts = transform.get('transformed_sources') or []
                transformed_sources = [raw_ts] if isinstance(raw_ts, str) else list(raw_ts)

                stage_2 = process_pair_amount_sign(
                    transform.get('target_field'),        # Arg 1: target_field
                    transform.get('check_col'),           # Arg 2: check_col
                    transform.get('match_str'),           # Arg 3: match_str
                    transform.get('currency_col'),        # Arg 4: currency_col
                    transform.get('buy_curr_col'),        # Arg 5: buy_curr_col
                    transform.get('buy_amt_col'),         # Arg 6: buy_amt_col
                    transform.get('sell_amt_col'),        # Arg 7: sell_amt_col
                    transform.get('fallback_col_or_val'), # Arg 8: fallback_col_or_val
                    transformed_sources,                  # Arg 9: always a list
                    stage_2                               # Arg 10: source_data (stage_2)
                )

            if transform.get('type') == 'match_conditional_grouping':
                stage_2 = match_conditional_grouping(
                    transform.get('target_field'), transform.get('check_col'),transform.get('match_str', ""),transform.get('pair_col'),transform.get('fallback_col_or_val'), stage_2)
            if transform.get('type') == 'pair_amount_sign':
                stage_2 = process_pair_amount_sign(transform.get('target_field'),transform.get('check_col'),transform.get('match_str'),transform.get('currency_col'),transform.get('buy_curr_col'),transform.get('buy_amt_col'),transform.get('sell_amt_col'),transform.get('buy_curr_col'), transform.get('fallback_col_or_val'),stage_2)
            if transform.get('type') == 'length_check':
                            stage_2 = length_check_transform(transform.get('target_field'),transform.get('target_len'),transform.get('else_value'),transform.get('source'),stage_2)
            if transform.get('type') == 'length_routing':
                            stage_2 = length_routing_transform(transform.get('target_field'),transform.get('len_1'),transform.get('len_2'),transform.get('source'),stage_2)
            if transform.get('type')=="dynamic_conditional":
                stage_2 = dynamic_conditional_transform(transform.get('target_field'),transform.get('col_names'),transform.get('condition_string'),transform.get('get_field'),stage_2)
            if transform.get('type')=="custom_fx_currency":
                stage_2 = custom_fx_currency_transform(transform.get('target_field'),vendor, transform.get('join_on'), transform.get('source'), transform.get('source_filter'), transform.get('buy_sell_indicator'), transform.get('source_currency'), stage_2)
            if transform.get('type')=='consolidate_fx_record':
                stage_2 = consolidate_fx_record_to_single_row(transform.get('join_on'), vendor,transform.get('source'), transform.get('source_filter'), transform.get('buy_sell_indicator'),transform.get('cols_to_update') ,stage_2)
            if transform.get('type')=="custom_fx_pos_cur_par_and_pos_face":
                stage_2 = custom_fx_pos_cur_par_and_pos_face(transform.get('target_field'), transform.get('source'), transform.get('source_filter'), transform.get('source_list'),vendor,stage_2)
            if transform.get('type')=="custom_conditional":
                stage_2 = custom_conditional(transform.get('target_field'), vendor, transform.get('source'), transform.get('default_value'),stage_2)            
            if transform.get('type')=="absolute_value_transform":
                stage_2 = absolute_value_transform(transform.get('target_field'), transform.get('source'), stage_2)         
            if transform.get('type')=="null_check_conditional_transform":
                stage_2 = null_check_conditional_transform(transform.get('target_field', {}), transform.get('source', {}).upper(),transform.get('else_value',{}).upper(), stage_2)     
        
        return stage_2
    except Exception as e:
        print(f'Failed to transform attrbiutes: {e},',transform.get('name'))


def run_validation(validation_riules):
    for item in validation_riules:
        print(item)

def produce_unmapped(unmapped, stage_2):
    try:
        stage_3= stage_2.copy()
        fields = unmapped.get('unmapped_fields', [])
        for field in fields:
            stage_3[field]= np.nan

        return stage_3
        

    except Exception as e:
        print(e)
        return stage_2

def produce_expected_standard_file(attributes, stage_3):
    try:

        # print(stage_3.head(10))
        attributes_final= list()
        for attribute in attributes:
            attributes_final.append(attribute.get('name'))

        not_present = list()
        for att in attributes_final:
            if att not in stage_3.columns:
                not_present.append(att)  # Storing just the name makes formatting cleaner
        if not_present:
            # Join the missing column names with commas for the error message
            missing_str = ", ".join(not_present)
            raise ValueError(f"Required attributes missing from stage_3 columns: {missing_str}")


        stage_final= stage_3[attributes_final].copy()
        return stage_final
    
    except Exception as e:
        print(e)
        
def produce_source_file_name(transform_mapping, file_path, source_data):
    stage_2 = source_data.copy()
    try:
        # Convert path to string just in case, and get the filename
        clean_filename = os.path.basename(str(file_path))
        
        for transform in transform_mapping:
            if transform.get('type') == 'source_file_name':
                target_column = transform.get('target_field', 'SOURCE_FILE_NAME')
                stage_2[target_column] = clean_filename

        return stage_2
    except Exception as e:
        print(f"Error in produce_source_file_name: {e}")
        return stage_2
    
def produce_source_name(transform_mapping, file_path, source_data):
    stage_2 = source_data.copy()
    try:
        # Convert path to string just in case, and get the filename
        clean_filename = os.path.basename(str(file_path))
        source = str(clean_filename).strip().upper()
        print("file name ", clean_filename)
        if source.startswith('ICDCNA'):
            source = 'icdhardy'
        elif source.startswith('ICDTALBOT'):
            source = 'icdtalbot'
        elif source.startswith('ICDAXIS'):
            source = 'icdaxis'
        else:
            source = source
        print("source derived ", source)
        for transform in transform_mapping:
            if transform.get('type') == 'produce_source_name':
                target_column = transform.get('target_field', 'SOURCE')
                stage_2[target_column] = source

        return stage_2
    except Exception as e:
        print(f"Error in produce_source_file_name: {e}")
        return stage_2
    
def validate_and_populate_row_num(standard_file_actual, expected_standard_file, column_name='ROW_NUM'):
    """
    Validates shapes, aligns records row-by-row based on data content, 
    and regenerates/maps ROW_NUM using standard_file_actual as the base.
    """
    # 1. Validate Shape (Row and Column Counts)
    if len(standard_file_actual) != len(expected_standard_file):
        raise ValueError(
            f"Row count mismatch! Actual has {len(standard_file_actual)} rows, "
            f"Expected has {len(expected_standard_file)} rows."
        )
        
    if set(standard_file_actual.columns) != set(expected_standard_file.columns):
        raise ValueError("Column names do not match between Actual and Expected files.")

    # 2. Extract content columns (ignore row number column for matching)
    data_columns = [col for col in standard_file_actual.columns if col != column_name]

    # 3. Handle Actual File: Ensure it has clean, sequential row numbers if empty
    actual_is_empty = (
        standard_file_actual[column_name].isna().all() or 
        (standard_file_actual[column_name].astype(str).str.lower().str.strip().isin(['nan', '', 'missing_value'])).all()
    )
    
    if actual_is_empty:
        standard_file_actual[column_name] = pd.Series(
            np.arange(1, len(standard_file_actual) + 1), index=standard_file_actual.index
        ).astype("string")
    else:
        # If it has data, force it to the expected StringDtype to avoid type failures
        standard_file_actual[column_name] = standard_file_actual[column_name].astype("string")

    # 4. Sort the Actual File by its data content so we have a clean reference base
    standard_file_actual.sort_values(by=data_columns, inplace=True, ignore_index=True)

    # 5. Handle Expected File: Realign it row-by-row to match the Actual File layout
    # First, sort it by the exact same data columns to pair up the matching rows
    expected_standard_file.sort_values(by=data_columns, inplace=True, ignore_index=True)

    # 6. Base Mapping: Copy the row numbers directly from Actual into Expected
    # This guarantees they match perfectly in both value and <StringDtype>
    expected_standard_file[column_name] = standard_file_actual[column_name].copy()

    # 7. Final Verification: Check if the data matches row-by-row
    if not standard_file_actual.equals(expected_standard_file):
        # print("Actual ", standard_file_actual)
        # print("expected", expected_standard_file)
        print("Warning: Row numbers matched, but other data cell values do not match.")


    return standard_file_actual, expected_standard_file


def main(vendor, adapter_blob_map,env, test_data=False):
    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_colwidth', None)
    pd.set_option('display.width', None)
    
    config= read_automation_config(vendor)   
    standard_file_attributes= read_standard_file_config()
    attributes =standard_file_attributes.get('attributes')
    source_id , standard_file_id= get_source_adapter_blob_map(adapter_blob_map, env)
    direct_mapping, transform_mapping, validation_riules, unmapped, format_fields =get_source_adapter_config(config_json=config, vendor=vendor) 
    if test_data == False:
        print (f'Source ID: {source_id} and Standard File ID: {standard_file_id}')

        data_in, raw_path = read_blob_driver(env,[source_id])
        if isinstance(raw_path, (tuple, list)) or hasattr(raw_path, '__getitem__'):
            file_path = str(raw_path[2]) if len(raw_path) > 2 else str(raw_path[0])
        else:
            file_path = str(raw_path)
                
        source_data = data_in[0][0] if isinstance(data_in[0], tuple) else data_in[0]
        std_data_in, _ = read_blob_driver(env,[standard_file_id])
        standard_file = std_data_in[0][0] if isinstance(std_data_in[0], tuple) else std_data_in[0]
    elif test_data==True:
        source_data = pd.read_csv('../test_data/source_adapter/raw/BRIT_POSITIONS_20260630.csv')
        standard_file= None# pd.read_csv('../test_data/source_adapter/standard_file/standard_pos_file_wellington_20260708205825.csv')
        file_path='../test_data/source_adapter/raw/BRIT_POSITIONS_20260630.csv'
    else:
        quit('Exiting Source adapter because Test Data is set to True')

    # pd.set_option('display.max_colwidth', None)
    # pd.set_option('display.max_columns', None)
    # pd.set_option('display.width', 1000)

    if format_fields:
        source_data = format_data(source_data , format_fields, vendor)


    direct_mapping_stage= produce_direct_map(direct_mapping=direct_mapping, source_data=source_data)    
    source_file_name_stage = produce_source_file_name(transform_mapping, file_path, direct_mapping_stage)
    source_name_stage = produce_source_name(transform_mapping, file_path, source_file_name_stage)
    tranform_stage= produce_transform_map(transform_mapping,vendor, file_path, source_name_stage)
    
    unmapped_stage= produce_unmapped(unmapped, tranform_stage)
    expected_standard_file= produce_expected_standard_file(attributes,unmapped_stage)
    validate_and_populate_row_num(standard_file, expected_standard_file, column_name='ROW_NUM')

    # print(expected_standard_file[['CURRENCY','UNIQUE_KEY']], 'expected', vendor)
    # print(standard_file[['CURRENCY','UNIQUE_KEY']], 'standard file', vendor)
    # # for c in expected_standard_file.columns:print(c)
    # print(expected_standard_file.head())
    # print(standard_file.head())
    
    
    # print(expected_standard_file[['CURRENCY','SOURCE_FILE_NAME']].head(), 'expected', vendor)
    # print(standard_file[['CURRENCY','SOURCE_FILE_NAME']].head(), 'standard file', vendor)
    # for c in expected_standard_file.columns:print(c)
    # print(expected_standard_file.head())
    # print(standard_file.head())

    # print(standard_file['LOT_ID'].value_counts())
    # print(expected_standard_file['LOT_ID'].value_counts())
    # print('Length of standard file',len(standard_file) )
    # print('Length of expected standard file',len(expected_standard_file) )
    
    

    return (expected_standard_file, standard_file)


def validate_data_sample_data(expected_standard_file, standard_file):
    try:

        # To be used for validating sample data only.
        # Write custom code for checking data,]
        for col in standard_file.columns:
            if col not in expected_standard_file.columns:
                print(col, 'Not present')

    except Exception as e:
        print(e)


if __name__=='__main__':
    # Default values
    main('brit','5438',env='sys', test_data= False)
    # main('socgen','5025',env='sys', test_data= False)
    # expected_standard_file, standard_file = main('socgen','5171', test_data= False)
    # validate_data_sample_data(expected_standard_file, standard_file)