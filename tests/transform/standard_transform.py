import re
import numpy as np
import pandas as pd
import math

def concat_transform(target_field, columns_to_join, sep, transformed_sources, source_data):
    """
    Concatenates columns or literals row-wise using a separator.
    Matches runner signature: (target_field, _source, sep, transformed_sources, stage_2)
    """
    try:
        if isinstance(columns_to_join, str):
            columns_to_join = [columns_to_join]

        transformed_set = {str(c).strip().lower() for c in (transformed_sources or [])}
        exact_cols = set(source_data.columns)
        col_mapping = {str(col).strip().lower(): col for col in source_data.columns}

        processed_series_list = []

        for item in columns_to_join:
            item_str = str(item).strip()
            item_lower = item_str.lower()

            if item_lower in transformed_set:
                # Explicitly marked as a transformed column: prefer exact match, then case-insensitive
                if item_str in exact_cols:
                    col_series = source_data[item_str]
                elif item_lower in col_mapping:
                    col_series = source_data[col_mapping[item_lower]]
                else:
                    print(f"Warning: Transformed column '{item_str}' not found in stage_2")
                    col_series = pd.Series([''] * len(source_data), index=source_data.index)
            elif item_str in exact_cols:
                col_series = source_data[item_str]
            elif item_lower in col_mapping:
                col_series = source_data[col_mapping[item_lower]]
            else:
                # Literal string value
                col_series = pd.Series([item_str] * len(source_data), index=source_data.index)

            cleaned_col = (
                col_series
                .fillna('')
                .astype(str)
                .str.strip()
                .replace({'nan': '', 'NaN': '', 'None': '', 'NONE': '', '<NA>': ''})
            )
            processed_series_list.append(cleaned_col)

        temp_df = pd.concat(processed_series_list, axis=1)

        def join_row(row):
            valid_parts = [val for val in row if val != '']
            return sep.join(valid_parts)

        source_data[target_field] = temp_df.agg(join_row, axis=1)
        return source_data

    except Exception as e:
        print(f"Error transforming columns {columns_to_join} into '{target_field}': {e}")
        return source_data


def default_transform(target_field, default_value, source_data):
    try:
        source_data[target_field] = default_value
        return source_data
    except Exception as e:
        print(e)

def prefix_transform(target_field, source, prefix_value,source_data):
    try:
        source_data[target_field]= prefix_value + source_data[source].astype(str) 
        return source_data
    except Exception as e:
        print(e)

def postfix_transform(target_field, source, postfix_value,source_data):
    try:
        source_data[target_field]= source_data[source].astype(str) + postfix_value
        return source_data
    except Exception as e:
        print(e)

def get_column_or_value(row, target, col_map):
    """
    Helper function to determine if a target reference string is a column name.
    If it matches a column in our dataset, returns that row's cleaned cell value.
    Otherwise, returns the literal target value.
    """
    if isinstance(target, str):
        target_upper = target.strip().upper()
        if target_upper in col_map:
            val = row[col_map[target_upper]]
            return val.strip() if isinstance(val, str) else val
    return target



def evaluate_row(row, source_col, if_then, else_value, col_map, operator="in", fallback_value=None):
    # 1. Safely extract raw value from the source column
    if source_col not in row:
        return get_column_or_value(row, else_value, col_map)
        
    source_val = row[source_col]
    if pd.isna(source_val):
        return get_column_or_value(row, else_value, col_map)
    if isinstance(source_val, str):
        source_val = source_val.strip()

    is_match = False
    target_ref = None

    # 2. Operator Routing Evaluation
    if operator == "not_in":
        is_match = (source_val not in if_then)
        target_ref = fallback_value if fallback_value is not None else else_value

    elif operator == "like":
        # Force source value to string for a substring comparison
        source_str = str(source_val).strip().upper()
        
        for key, val in if_then.items():
            key_upper = str(key).strip().upper()
            
            # SQL LIKE condition: checks if keyword is present inside the source column string
            if key_upper in source_str:
                is_match = True
                target_ref = val
                break  # Exit on first match sequence

    else:  # Default to exact match ("in")
        is_match = (source_val in if_then)
        if is_match:
            target_ref = if_then.get(source_val)

    # 3. Compile structural outputs
    if is_match:
        return get_column_or_value(row, target_ref, col_map)

    return get_column_or_value(row, else_value, col_map)


def conditional_transform(target_field, if_then, else_value, source, source_data, operator="in", fallback_value=None, **kwargs):
    try:
        # Pre-compute case-insensitive map to find original column casings safely
        col_map = {col.upper(): col for col in source_data.columns}
        # Resolve real system casing for the source target
        actual_source_col = col_map.get(str(source).strip().upper(), source)

        # Apply evaluation across each row
        source_data[target_field] = source_data.apply(
            evaluate_row, 
            axis=1, 
            source_col=actual_source_col, 
            if_then=if_then, 
            else_value=else_value,
            col_map=col_map,
            operator=operator,
            fallback_value=fallback_value
        )
        return source_data

    except Exception as e:
        print(f"Error in conditional_transform: {e}")
        return source_data
    
def prefix_and_postfix_transform(target_field, source, prefix_value, postfix_value,source_data):
    try:
        source_data[target_field]= prefix_value + source_data[source].astype(str) + postfix_value
        return source_data
    except Exception as e:
        print(e)

def custom_concat(target_field,source,source_data):
    try:

        source_data[target_field]= eval(source)
        return source_data
    except Exception as e:
        print(e)
        
def split_text_and_add_text(target_field, source, text, source_data):
    try:
        if source_data is None:
            print("[ERROR] split_text_and_add_text received None instead of a DataFrame!")
            return None 
            
        if source not in source_data.columns:
            print(f"[ERROR] Column '{source}' not found in DataFrame columns: {list(source_data.columns)}")
            return source_data

        source_data[target_field] = (source_data[source].astype(str)).str.replace(r'\d+', '', regex=True) + str(text)
        return source_data
        
    except Exception as e:
        print(f"Error executing split_text_and_add_text: {e}")
        return source_data

import pandas as pd

def split_numeric(target_field, source, source_data):
    try:
        if source_data is None:
            print("[ERROR] split_numeric received None instead of a DataFrame!")
            return None

        if source not in source_data.columns:
            print(f"[ERROR] Column '{source}' not found in DataFrame columns: {list(source_data.columns)}")
            return source_data 

        source_data = source_data.copy()

        source_data[target_field] = source_data[source].astype(str).str.extract(r'(\d+)')
        return source_data
        
    except Exception as e:
        print(f"[ERROR] Error executing split_numeric: {e}")
        return source_data 

def extract_left_of_currency(target_field, source, source_data):
    try:
        if source_data is None:
            print("[ERROR] extract_left_of_currency received None instead of a DataFrame!")
            return None

        if source not in source_data.columns:
            print(f"[ERROR] Column '{source}' not found in DataFrame columns: {list(source_data.columns)}")
            return source_data 
        
        source_data = source_data.copy()

        source_data[target_field] = source_data[source].astype(str).str.extract(r'^(.*?)[A-Z]{3}(?=\d)')
        return source_data
        
    except Exception as e:
        print(f"[ERROR] Error executing extract_left_of_currency: {e}")
        return source_data

def field_value_trunc(position, num_chars, target_field , source,  source_data):
    print("source data in method ", source_data)
    try:
        if source_data is None:
            print("[ERROR] field_value_trunc received None instead of a DataFrame!")
            return None

        if source not in source_data.columns:
            print(f"[ERROR] Column '{source}' not found in DataFrame columns: {list(source_data.columns)}")
            return source_data

        if num_chars <= 0:
            print(f"[WARNING] num_chars ({num_chars}) must be greater than 0.")
            return source_data

        source_data = source_data.copy()
        side = position.upper().strip()

        if side == "LEFT":
            source_data[target_field] = source_data[source].astype(str).str[:num_chars]
        elif side == "RIGHT":
            source_data[target_field] = source_data[source].astype(str).str[-num_chars:]
        else:
            print(f"[ERROR] Invalid position '{position}'. Must be 'LEFT' or 'RIGHT'.")
            return source_data

        return source_data

    except Exception as e:
        print(f"[ERROR] Error executing field_value_trunc: {e}")
        return source_data

def literal_conditional_transform(target_field, if_then, else_value, source, source_data):
    """
    Evaluates: IF source_column <> "" THEN literal string "CUSIP" ELSE literal string "ISIN"
    Bypasses standard column lookups to safely write hardcoded text labels.
    """
    try:
        # 1. Resolve case-insensitive column names from the data
        col_mapping = {col.lower(): col for col in source_data.columns}
        real_source_col = col_mapping.get(str(source).strip().lower())
        
        if not real_source_col:
            raise KeyError(f"Primary source column '{source}' not found in source data.")
            
        # 2. Extract values for true/false outputs from the JSON configuration
        true_literal = if_then.get("true_value", "CUSIP")
        else_literal = else_value
        
        # 3. Create a series mask to isolate valid cells (not NaN, not empty, not just whitespace)
        s_source = source_data[real_source_col]
        is_valid_source = s_source.notna() & (s_source.astype(str).str.strip() != '')
        
        # 4. Map hardcoded text strings directly across rows using vectorised operations
        source_data[target_field] = np.where(is_valid_source, true_literal, else_literal)
        
        return source_data

    except Exception as e:
        print(f"Error in literal_conditional_transform for {target_field}: {e}")
        return source_data

def match_conditional(target_field, check_col, match_str, col_c, fallback_col_or_val, df):

    try:
        # 1. Standardise column casings
        col_map = {col.upper(): col for col in df.columns}
        
        check_col = col_map.get(str(check_col).upper(), check_col)
        col_c = col_map.get(str(col_c).upper(), col_c)
        
        # 2. Check if the string match exists ANYWHERE in the dataset for check_col
        # .any() reduces the boolean series to a single True/False value for the whole table
        dataset_has_match = df[check_col].astype(str).str.upper().str.contains(str(match_str).upper(), na=False).any()
        
        # 3. Check which specific rows have Column C populated
        col_c_populated = df[col_c].notna() & (df[col_c].astype(str).str.strip() != "")
        
        # Combine: The dataset qualifies globally AND this specific row has data in C
        final_condition = dataset_has_match & col_c_populated
        
        # 4. Resolve the fallback source
        fallback_upper = str(fallback_col_or_val).upper()
        if fallback_upper in col_map:
            fallback_series = df[col_map[fallback_upper]]
        else:
            fallback_series = pd.Series(fallback_col_or_val, index=df.index)
            
        # 5. Execute vectorised assignment
        df[target_field] = np.where(final_condition, df[col_c], fallback_series)
        
        return df

    except Exception as e:
        print(f"Error in apply_global_conditional: {e}")
        return df


def match_conditional_grouping(target_field, check_col, match_str, pair_col, fallback_col_or_val, source_data):
    """
    Handles pair-wise FX Forward currency logic based on positional arguments
    passed from the transformation engine router.
    Matches the pattern and structure of default_transform.
    """
    try:
        # 1. Fallback / Default array preparation if fallback column is missing
        if fallback_col_or_val in source_data.columns:
            fallback_val = source_data[fallback_col_or_val].fillna('').astype(str)
        else:
            fallback_val = pd.Series('', index=source_data.index)
            
        # Pre-populate the target field with fallback values for all rows upfront
        source_data[target_field] = fallback_val

        # If the check column is missing, stop here safely
        if check_col not in source_data.columns:
            return source_data

        # 2. Standardise and isolate rows where the check column matches the string
        source_data[check_col] = source_data[check_col].fillna('').astype(str)
        fx_mask = source_data[check_col].str.contains(match_str, case=False, na=False)
        
        # 3. Hardcoded priority list matching your rules (EUR first down to JPY)
        priority_ccys = ['EUR', 'GBP', 'AUD', 'NZD', 'USD', 'CAD', 'CHF', 'JPY']
        
        # 4. Group by the identifier column to look at pairs
        if pair_col in source_data.columns:
            # Only group across rows that match the FX mask condition layout
            fx_df = source_data[fx_mask]
            
            if not fx_df.empty:
                grouped = fx_df.groupby(pair_col)
                resolved_mapping = {}
                
                for group_id, group_df in grouped:
                    # Collect unique currencies present in 'Buy Currency' and 'Sell Currency' across the pair
                    buy_ccys = set(group_df.get('Buy Currency', pd.Series(dtype='object')).dropna().unique())
                    sell_ccys = set(group_df.get('Sell Currency', pd.Series(dtype='object')).dropna().unique())
                    currencies = buy_ccys | sell_ccys
                    
                    resolved_ccy = None
                    
                    # Apply your conditional priority logic
                    for priority_ccy in priority_ccys:
                        if priority_ccy in currencies:
                            other_ccys = currencies - {priority_ccy}
                            if other_ccys:
                                resolved_ccy = list(other_ccys)[0] # Extract the attribute that is <> priority
                            else:
                                resolved_ccy = priority_ccy
                            break
                    
                    # If neither currency matches the priority list, handle the 'Else Currency' fallback
                    if not resolved_ccy and currencies:
                        if fallback_col_or_val in group_df.columns:
                            valid_fallbacks = group_df[fallback_col_or_val].dropna()
                            resolved_ccy = valid_fallbacks.iloc[0] if not valid_fallbacks.empty else list(currencies)[0]
                        else:
                            resolved_ccy = list(currencies)[0]
                            
                    resolved_mapping[group_id] = resolved_ccy

                # Map values back to the target field on matched rows
                source_data.loc[fx_mask, target_field] = source_data.loc[fx_mask, pair_col].map(resolved_mapping)
                
                # Fill any remaining unmapped NaN fields under the target field filter with fallback tracking values
                source_data.loc[fx_mask, target_field] = source_data.loc[fx_mask, target_field].fillna(fallback_val)
                
        return source_data

    except Exception as e:
        print(f"Failed to transform attributes: '{target_field}'")
        print(e)
        return source_data

def process_pair_amount_sign(
    target_field,
    check_col,
    match_str,
    currency_col,
    buy_curr_col,
    buy_amt_col,
    sell_amt_col,
    fallback_col_or_val,
    transformed_sources,
    source_data
):
    """
    If CLIENT_SEC_TYPE like 'FX Forward':
        IF [CURRENCY] == [BUY_CURRENCY] then [BUY_AMOUNT]
        ELSE [SELL_AMOUNT] (always negative: if > 0, multiply by -1)
    Else fallback_col_or_val ('L_Position Quantity / Face / Amount')
    """
    if source_data is None:
        return source_data

    is_list = isinstance(source_data, list)
    df = pd.DataFrame(source_data) if is_list else source_data

    try:
        exact_cols = set(df.columns)
        col_map = {str(col).strip().lower(): col for col in df.columns}

        def resolve_column(col_name):
            if not isinstance(col_name, str) or not col_name.strip():
                return None
            col_str = col_name.strip()
            col_lower = col_str.lower()

            if col_str in exact_cols:
                res = df[col_str]
            elif col_lower in col_map:
                res = df[col_map[col_lower]]
            else:
                return None

            # Guarantee a 1D Series even if duplicate column names exist in stage_2
            if isinstance(res, pd.DataFrame):
                res = res.iloc[:, -1]
            return res

        def get_clean_str(col_name, upper=True):
            s = resolve_column(col_name)
            if s is None:
                return pd.Series('', index=df.index)
            cleaned = (
                s.fillna('')
                .astype(str)
                .str.strip()
                .replace({'nan': '', 'NaN': '', 'None': '', 'NONE': '', '<NA>': ''})
            )
            return cleaned.str.upper() if upper else cleaned

        def get_clean_numeric(col_name, default_fill=0.0):
            s = resolve_column(col_name)
            if s is None:
                try:
                    return pd.Series(float(col_name), index=df.index)
                except (ValueError, TypeError):
                    return pd.Series(default_fill, index=df.index)
            cleaned_str = s.astype(str).str.replace(',', '', regex=False).str.strip()
            numeric_s = pd.to_numeric(cleaned_str, errors='coerce')
            return numeric_s.fillna(default_fill) if default_fill is not None else numeric_s

        # 1. Fallback for non-FX Forward rows
        fallback_val = get_clean_numeric(fallback_col_or_val, default_fill=np.nan)
        df[target_field] = fallback_val

        # 2. Check column
        if resolve_column(check_col) is None:
            return df.to_dict(orient='records') if is_list else df

        # 3. Isolate FX Forward rows
        check_series = get_clean_str(check_col, upper=False)
        fwrd_mask = check_series.str.contains(str(match_str), case=False, na=False, regex=True)

        if not fwrd_mask.any():
            return df.to_dict(orient='records') if is_list else df

        # 4. Extract currency & amount columns
        currency = get_clean_str(currency_col, upper=True)
        buy_currency = get_clean_str(buy_curr_col, upper=True)
        buy_amt = get_clean_numeric(buy_amt_col, default_fill=0.0)
        sell_amt = get_clean_numeric(sell_amt_col, default_fill=0.0)

        # 5. Enforce negative sign on SELL_AMOUNT (If > 0 then * -1)
        enforced_sell_amt = np.where(sell_amt > 0, sell_amt * -1.0, sell_amt)

        # 6. IF [CURRENCY] == [BUY_CURRENCY] then [BUY_AMOUNT] ELSE enforced [SELL_AMOUNT]
        is_buy_side = (currency == buy_currency) & (currency != '')
        resolved_amounts = np.where(is_buy_side, buy_amt, enforced_sell_amt)

        # 7. Overwrite ONLY FX Forward rows
        df.loc[fwrd_mask, target_field] = resolved_amounts[fwrd_mask]
        return df.to_dict(orient='records') if is_list else df

    except Exception as e:
        print(f"Failed to transform '{target_field}' in process_pair_amount_sign: {e}")
        return source_data



def process_forward_currency_priority(target_field, check_col, match_str, buy_col, sell_col, fallback_col, source_data):
    """
    Evaluates currency priority rules row-by-row for FX Forward rows.
    Case-insensitively resolves source columns and matches 'FX Forward' / 'FWRD'.
    """
    try:
        # Case-insensitive column lookup map
        col_map = {str(col).strip().lower(): col for col in source_data.columns}

        def get_clean_series(col_name, upper=True):
            if not col_name:
                return pd.Series('', index=source_data.index)
            key = str(col_name).strip().lower()
            if key in col_map:
                s = (
                    source_data[col_map[key]]
                    .fillna('')
                    .astype(str)
                    .str.strip()
                    .replace({'nan': '', 'NaN': '', 'None': '', 'NONE': '', '<NA>': ''})
                )
                return s.str.upper() if upper else s
            return pd.Series('', index=source_data.index)

        # 1. Prepare fallback values (for non-FX Forward rows and default fallback)
        fallback_val = get_clean_series(fallback_col, upper=True)
        source_data[target_field] = fallback_val

        # 2. Check if check_col exists (case-insensitive)
        check_key = str(check_col).strip().lower() if check_col else ''
        if check_key not in col_map:
            print(f"Warning: check_col '{check_col}' not found in columns: {list(source_data.columns)}")
            return source_data

        # 3. Isolate FX Forward rows (supports regex like 'FX Forward|FWRD')
        check_series = get_clean_series(check_col, upper=False)
        fwrd_mask = check_series.str.contains(match_str, case=False, na=False, regex=True)

        if not fwrd_mask.any():
            return source_data

        # 4. Extract and standardize Buy and Sell currencies
        buy_ccy = get_clean_series(buy_col, upper=True)
        sell_ccy = get_clean_series(sell_col, upper=True)

        # 5. Priority ladder in exact spec order:
        # IF Buy or Sell is 'EUR' THEN display the attribute <> 'EUR', etc.
        priority_ccys = ['EUR', 'GBP', 'AUD', 'NZD', 'USD', 'CAD', 'CHF', 'JPY']

        conditions = []
        choices = []

        for ccy in priority_ccys:
            cond = (buy_ccy == ccy) | (sell_ccy == ccy)
            conditions.append(cond)
            choice = np.where(buy_ccy == ccy, sell_ccy, buy_ccy)
            choices.append(choice)

        # 6. Apply priority ladder with NumPy-safe default array
        resolved_array = np.select(conditions, choices, default=fallback_val.to_numpy())

        # 7. Overwrite ONLY the FX Forward rows
        source_data.loc[fwrd_mask, target_field] = resolved_array[fwrd_mask]

        return source_data

    except Exception as e:
        print(f"Failed to transform attributes: '{buy_col}', '{sell_col}' -> '{target_field}': {e}")
        return source_data

import pandas as pd
import numpy as np

def process_pair_amount_sign(
    target_field,
    check_col,
    match_str,
    currency_col,
    buy_curr_col,
    buy_amt_col,
    sell_amt_col,
    fallback_col_or_val,
    transformed_sources,
    source_data
):
    """
    Uses `transformed_sources` to explicitly distinguish transformed target columns
    (e.g., 'CURRENCY') from raw source columns (e.g., 'Currency').
    """
    if source_data is None:
        return source_data

    is_list = isinstance(source_data, list)
    df = pd.DataFrame(source_data) if is_list else source_data

    try:
        transformed_set = {str(c).strip().lower() for c in (transformed_sources or [])}
        exact_cols = set(df.columns)
        col_map = {str(col).strip().lower(): col for col in df.columns}

        def resolve_column(col_name):
            if not isinstance(col_name, str) or not col_name.strip():
                return None
            col_str = col_name.strip()
            col_lower = col_str.lower()
            is_transformed = col_lower in transformed_set

            if is_transformed:
                # 1. Explicitly marked as transformed: require exact transformed column first
                if col_str in exact_cols:
                    res = df[col_str]
                elif col_lower in col_map:
                    res = df[col_map[col_lower]]
                else:
                    print(f"Warning: Transformed column '{col_str}' in transformed_sources not found yet!")
                    return None
                # If duplicate columns exist, take the latest (rightmost) transformed column
                return res.iloc[:, -1] if isinstance(res, pd.DataFrame) else res
            else:
                # 2. Raw source column: prefer raw/first column if duplicates exist
                if col_str in exact_cols:
                    res = df[col_str]
                elif col_lower in col_map:
                    res = df[col_map[col_lower]]
                else:
                    return None
                return res.iloc[:, 0] if isinstance(res, pd.DataFrame) else res

        def get_clean_str(col_name, upper=True):
            s = resolve_column(col_name)
            if s is None:
                return pd.Series('', index=df.index)
            cleaned = (
                s.fillna('')
                .astype(str)
                .str.strip()
                .replace({'nan': '', 'NaN': '', 'None': '', 'NONE': '', '<NA>': ''})
            )
            return cleaned.str.upper() if upper else cleaned

        def get_clean_numeric(col_name, default_fill=0.0):
            s = resolve_column(col_name)
            if s is None:
                try:
                    return pd.Series(float(col_name), index=df.index)
                except (ValueError, TypeError):
                    return pd.Series(default_fill, index=df.index)
            cleaned_str = s.astype(str).str.replace(',', '', regex=False).str.strip()
            numeric_s = pd.to_numeric(cleaned_str, errors='coerce')
            return numeric_s.fillna(default_fill) if default_fill is not None else numeric_s

        # 1. Fallback for non-FX Forward rows
        fallback_val = get_clean_numeric(fallback_col_or_val, default_fill=np.nan)
        df[target_field] = fallback_val

        # 2. Check column
        if resolve_column(check_col) is None:
            return df.to_dict(orient='records') if is_list else df

        # 3. Isolate FX Forward rows
        check_series = get_clean_str(check_col, upper=False)
        fwrd_mask = check_series.str.contains(str(match_str), case=False, na=False, regex=True)

        if not fwrd_mask.any():
            return df.to_dict(orient='records') if is_list else df

        # 4. Extract currency & amount columns
        currency = get_clean_str(currency_col, upper=True)
        buy_currency = get_clean_str(buy_curr_col, upper=True)
        buy_amt = get_clean_numeric(buy_amt_col, default_fill=0.0)
        sell_amt = get_clean_numeric(sell_amt_col, default_fill=0.0)

        # 5. Enforce negative sign on SELL_AMOUNT (If > 0 then * -1)
        enforced_sell_amt = np.where(sell_amt > 0, sell_amt * -1.0, sell_amt)

        # 6. IF [CURRENCY] == [BUY_CURRENCY] then [BUY_AMOUNT] ELSE enforced [SELL_AMOUNT]
        is_buy_side = (currency == buy_currency) & (currency != '')
        resolved_amounts = np.where(is_buy_side, buy_amt, enforced_sell_amt)
        
                # Right before step 6 (is_buy_side):
        mask_debug = fwrd_mask & (sell_amt.abs() == 68400000)
        if mask_debug.any():
            print("DEBUG FX Forward Row:")
            print("  Available currency cols:", [c for c in df.columns if 'curr' in c.lower() or 'ccy' in c.lower()])
            print("  Resolved currency:", currency[mask_debug].tolist())
            print("  Resolved buy_currency:", buy_currency[mask_debug].tolist())
            print("  buy_amt:", buy_amt[mask_debug].tolist(), "sell_amt:", sell_amt[mask_debug].tolist())

        
        

        # 7. Overwrite ONLY FX Forward rows
        df.loc[fwrd_mask, target_field] = resolved_amounts[fwrd_mask]
        return df.to_dict(orient='records') if is_list else df

    except Exception as e:
        print(f"Failed to transform '{target_field}' in process_pair_amount_sign: {e}")
        return source_data


def length_check_transform(target_field, target_len, else_value, source, source_data):

    target_len = int(target_len)
    
    source_val = str(source_data.get(source, ""))
    
    if len(source_val) == target_len:
        source_data[target_field] = source_val
    else:
        source_data[target_field] = else_value

    return source_data

def length_routing_transform(target_field, len_1, len_2, source, source_data):

    source_val = str(source_data.get(source, "")).strip()
    val_len = len(source_val)
    
    if val_len == int(len_1):
        source_data[target_field] = "CUSIP"
    elif val_len == int(len_2):
        source_data[target_field] = "ISIN"
    else:
        source_data[target_field] = "Internal Security Identifier"

    return source_data

def evaluate_identifier_source(target_field, sources, else_value, source_data):

    try:
        if isinstance(sources, str):
            sources = [sources]
            
        # Create a mapping of lowercase column names to their actual DataFrame column names
        col_mapping = {col.lower(): col for col in source_data.columns}
        
        # Row-wise fallback logic
        def determine_source_type(row):
            for field in sources:
                field_str = str(field).strip()
                field_lower = field_str.lower()
                
                # Check case-insensitively if column exists in the dataset
                if field_lower in col_mapping:
                    actual_column_name = col_mapping[field_lower]
                    val = row[actual_column_name]
                    
                    # If the cell has an actual valid value, return the original intended field name
                    if pd.notna(val) and str(val).strip() != '':
                        return field_str
                        
            # Return fallback string literal if all checked fields are empty/NaN
            return str(else_value).strip()

        # Execute row-by-row mapping and commit to the target field
        source_data[target_field] = source_data.apply(determine_source_type, axis=1)
        return source_data
        
    except Exception as e:
        print(f"Error evaluating identifier sources {sources} for target {target_field}: {e}")
        return source_data

def conditional_concat_transform(target_field, condition_field, operator, condition_value, if_columns, else_columns, source_data):

    try:
        # Create a mapping of lowercase column names to actual DataFrame column names
        col_mapping = {col.lower(): col for col in source_data.columns}
        cond_field_lower = str(condition_field).strip().lower()

        # Helper function to generate an aligned text payload for a list of tokens/columns
        def build_side_by_side_df(column_list):
            processed_series_list = []
            for item in column_list:
                item_str = str(item) # Keep exact whitespace (do not strip)
                item_lower = item_str.lower().strip()
                
                if item_lower in col_mapping:
                    actual_name = col_mapping[item_lower]
                    processed_series_list.append(source_data[actual_name])
                else:
                    # Treat as a literal string value if it doesn't match any columns
                    processed_series_list.append(pd.Series([item_str] * len(source_data), index=source_data.index))
            return pd.concat(processed_series_list, axis=1)

        # Build side-by-side matrices for both paths upfront
        if_matrix = build_side_by_side_df(if_columns)
        else_matrix = build_side_by_side_df(else_columns)

        # Row-joining loop that safely filters out empty items or NaNs
        def compile_tokens(row):
            return "".join([str(val) for val in row if pd.notna(val) and str(val) != ''])

        # Pre-compile the concatenated strings row-wise
        if_joined_series = if_matrix.agg(compile_tokens, axis=1)
        else_joined_series = else_matrix.agg(compile_tokens, axis=1)

        # Fallback tracking if condition column is totally missing from input payload
        if cond_field_lower not in col_mapping:
            print(f"Warning: Condition column '{condition_field}' missing. Routing entirely to ELSE block.")
            source_data[target_field] = else_joined_series
            return source_data

        actual_cond_col = col_mapping[cond_field_lower]

        # Row-by-row application loop to evaluate the boolean trigger condition
        def evaluate_row(row, idx):
            current_val = str(row[actual_cond_col]).strip()
            target_match_val = str(condition_value).strip()

            # Operator evaluation matrix (can be expanded to EQ, GT, LT, etc.)
            is_match = False
            if operator == "NE":
                is_match = current_val != target_match_val
            elif operator == "EQ":
                is_match = current_val == target_match_val

            return if_joined_series.loc[idx] if is_match else else_joined_series.loc[idx]

        # Assign values back to source dataset sequentially using the series indexes
        source_data[target_field] = [evaluate_row(row, idx) for idx, row in source_data.iterrows()]
        return source_data

    except Exception as e:
        print(f"Error executing conditional concatenation transformation on target {target_field}: {e}")
        return source_data

def complex_conditional_transform(target_field, conditions, logical_gate, if_value_source, else_value_source, source_data):

    try:

        col_mapping = {col.lower(): col for col in source_data.columns}

        def get_source_value(row, field_or_literal):
            """Helper to extract a column value or fallback to a string literal securely."""
            if not field_or_literal:
                return None
            field_lower = str(field_or_literal).strip().lower()
            if field_lower in col_mapping:
                return row[col_mapping[field_lower]]
            return field_or_literal

        def evaluate_row(row):
            condition_results = []
            
            for cond in conditions:
                field_lower = str(cond["field"]).strip().lower()
                operator = cond["operator"]
                target_val = str(cond["value"]).strip().lower()
                

                if field_lower not in col_mapping:
                    condition_results.append(False)
                    continue
                    
                actual_col = col_mapping[field_lower]
                row_val = str(row[actual_col]).strip().lower() if pd.notna(row[actual_col]) else ""
                
                # Operator logic router
                if operator == "EQ":
                    condition_results.append(row_val == target_val)
                elif operator == "LIKE_ENDS_WITH":
                    condition_results.append(row_val.endswith(target_val))
                elif operator == "LIKE_STARTS_WITH":
                    condition_results.append(row_val.startswith(target_val))
                else:
                    condition_results.append(False)
            
            # Combine individual criteria flags via the configuration gate setting
            if logical_gate.upper() == "AND":
                is_match = all(condition_results) if condition_results else False
            elif logical_gate.upper() == "OR":
                is_match = any(condition_results) if condition_results else False
            else:
                is_match = False

            # Assign outputs based on truthiness resolution
            if is_match:
                return get_source_value(row, if_value_source)
            else:
                return get_source_value(row, else_value_source)

        # Run row logic down the input matrix
        source_data[target_field] = source_data.apply(evaluate_row, axis=1)
        return source_data

    except Exception as e:
        print(f"Error executing complex conditional transformation on target {target_field}: {e}")
        return source_data

def identifier_type_transform(target_field, source, if_then, else_value, source_data):
    try:
        conditions = []
        choices = []

        # Map lowercase column names to actual DataFrame column names
        col_lookup = {col.lower(): col for col in source_data.columns}

        actual_source = col_lookup.get(source.lower())
        if not actual_source:
            raise KeyError(f"Source column '{source}' not found. Available columns: {list(source_data.columns)}")

        source_series = source_data[actual_source].fillna("").astype(str).str.strip()

        for key, output_val in if_then.items():
            matched_col = col_lookup.get(key.lower())

            # Check if key matches another column in source_data (e.g., CUSIP/CINS, ISIN, SEDOL <> "")
            if matched_col and matched_col != actual_source:
                col_series = source_data[matched_col].fillna("").astype(str).str.strip()
                conditions.append(col_series != "")
            # Otherwise match value against primary source column (e.g., ASSET TYPE DESCRIPTION == "CASH")
            else:
                conditions.append(source_series.str.upper() == str(key).strip().upper())

            choices.append(output_val)

        source_data[target_field] = np.select(conditions, choices, default=else_value)
        return source_data

    except Exception as e:
        print(f"Error in identifier_type_transform: {e}")
        return source_data

def dynamic_conditional_transform(target_field, col_names,condition_string, get_field,source_data ):
    try:
        # Used in Beazley transform
        mask = eval(condition_string.format(**col_names))
        
        # if  get_field!='QUANTITY':
        source_data[target_field] = np.select([mask], [source_data[get_field]], default=np.nan)
        
        return source_data

    except Exception as e:

        print(f"Error in applying dynaminc conditional transform {e}")

def absolute_value_transform(target_field, source,source_data):
    try:
        source_data[target_field]=source_data[source].abs()
        return source_data
    except Exception as e:
        print('Failed to apply absolute value to column {target_field}')

def security_id_type_transform(target_field, cusip_source, isin_source, source_data):
    """
    Evaluates cascading fallback rules for Security ID Types.
    Defensively handles missing configuration arguments or missing column keys.
    """
    try:
        # 1. Catch if the config didn't pass the source names properly
        if cusip_source is None:
            raise ValueError("cusip_source argument received a NoneType object.")
        if isin_source is None:
            raise ValueError("isin_source argument received a NoneType object.")

        # 2. Resolve case-insensitive column names from the data
        col_mapping = {col.lower(): col for col in source_data.columns if col is not None}
        
        real_cusip_col = col_mapping.get(str(cusip_source).strip().lower())
        real_isin_col = col_mapping.get(str(isin_source).strip().lower())
        
        if not real_cusip_col:
            raise KeyError(f"CUSIP source column '{cusip_source}' not found in source data columns: {list(source_data.columns)}")
        if not real_isin_col:
            raise KeyError(f"ISIN source column '{isin_source}' not found in source data columns: {list(source_data.columns)}")
            
        # 3. Create validation series masks safely converting entries to string
        # Using .astype(str) can fail if elements are purely NaN/None in a specific pandas sequence format.
        # This approach safely checks for non-empty string components.
        s_cusip = source_data[real_cusip_col]
        has_cusip = s_cusip.notna() & (s_cusip.astype(str).str.strip().str.len() > 0) & (s_cusip.astype(str) != 'nan')
        
        s_isin = source_data[real_isin_col]
        has_isin = s_isin.notna() & (s_isin.astype(str).str.strip().str.len() > 0) & (s_isin.astype(str) != 'nan')
        
        # 4. Apply the dynamic conditional waterfall using np.select
        conditions = [
            has_cusip,  
            has_isin    
        ]
        
        choices = [
            "CUSIP",    
            "ISIN"      
        ]
        
        source_data[target_field] = np.select(
            conditions, 
            choices, 
            default="Internal Security Identifier"
        )
        
        return source_data

    except Exception as e:
        print(f"Error in security_id_type_transform for {target_field}: {e}")
        # Return the original data unmodified so your entire execution line doesn't crash
        return source_data        

def null_check_conditional_transform(target_field, source, else_value, source_data):
    try:
        # Check for NaN, None, empty string "", whitespace, or "EMPTY_CELL"
        is_blank = (
            source_data[source].isna() |
            (source_data[source].astype(str).str.strip().isin(["", "None", "nan", "NaN", "EMPTY_CELL"]))
        )
        
        source_data[target_field] = np.where(
            is_blank,
            source_data[else_value],
            source_data[source]
        )
        return source_data
    except Exception as e:
        print(e)
        return source_data


