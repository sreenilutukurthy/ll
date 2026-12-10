import re
import numpy as np
import pandas as pd



def split_dataframe_buy_sell(source_data,vendor, source, source_filter, buy_sell_indicator,buy='Buy',sell='Sell'):
    
    if vendor=='beazley':
    # Used in Beazley transform
        fx_forwards_buy = source_data[(source_data[source] == source_filter) & (source_data[buy_sell_indicator] == buy)]
        fx_forwards_sell = source_data[(source_data[source] == source_filter) & (source_data[buy_sell_indicator] == sell)]

    if vendor=='brit':
        buy, sell = buy_sell_indicator.get('buy'), buy_sell_indicator.get('sell')       
        buy_mask = (source_data[source] == source_filter) & source_data.eval(buy)
        sell_mask= (source_data[source] == source_filter) & source_data.eval(sell)

        fx_forwards_buy = source_data[buy_mask]
        fx_forwards_sell = source_data[sell_mask]

    return {'source_data': source_data,
            'fx_forwards_buy': fx_forwards_buy,
            'fx_forwards_sell': fx_forwards_sell}


def custom_fx_currency_transform(target_field,vendor, join_on, source, source_filter, buy_sell_indicator,source_currency,source_data):
    try:
        # This transfrom was built to transform the FX records for the Beazley data
        # TARGET FIELD: CURRENCY
        # the join on field is DERIVATIVE CONTRACT IDENTIFIER, essentially within the data there are two rows for Forward FX contracts
        # The two rows share the same contract identifier ID hence we split the buy and sell data, then merge it back together
        # 
        # 1. Filter the data for FX Forwards first
        get_data= split_dataframe_buy_sell(source_data,vendor, source, source_filter, buy_sell_indicator)
        source_data= get_data.get('source_data')
        fx_forwards_buy= get_data.get('fx_forwards_buy')
        fx_forwards_sell= get_data.get('fx_forwards_sell')

        # 2. jOIN THE TWO DATAFRAMES SO THAT WE CAN COMPARE THE CURRENCIES
        comparison_df = pd.merge(
        fx_forwards_buy, 
        fx_forwards_sell, 
        on=join_on, 
        suffixes=('_buy', '_sell')
        )
        _source_currency_buy= source_currency+'_buy'
        _source_currency_sell= source_currency+'_sell'        

        # Create an array of tuples
        data_in= []


        for row in comparison_df[[join_on,_source_currency_buy,_source_currency_sell]].itertuples():
            data_in.append(row)
        
        derivative_contract_identifier = []
        new_currency = []

        # Iterate over array/list passing it to the function to calculate the currency
        for row in data_in:
            curry = fx_get_curry(row.CURRENCY_buy, row.CURRENCY_sell)

            derivative_contract_identifier.append(row[1])
            new_currency.append(curry)

        target_field_new= target_field+'_new'
        curry_df = pd.DataFrame({join_on: derivative_contract_identifier , target_field_new: new_currency})

        # left join the new currency
        df_new_curry = pd.merge(
        source_data, 
        curry_df, 
        on=join_on, 
        how='left'
        )

        df_new_curry[target_field]= df_new_curry[target_field_new].combine_first(df_new_curry[target_field])
        df_new_curry=df_new_curry.drop(columns=target_field_new)

        # print(df_new_curry[(source_data[source] == source_filter)] [['CURRENCY','BUY_CURRENCY','SELL_CURRENCY']])
    
       
        return df_new_curry

    except Exception as e:
        print(f'Failed durin custom fx_transform {e}')

def fx_get_curry(CURRENCY_buy, CURRENCY_sell):
    if CURRENCY_buy =='EUR' or CURRENCY_sell =='EUR':
        if CURRENCY_buy !='EUR':
            return CURRENCY_buy
        if CURRENCY_sell !='EUR':
            return CURRENCY_sell                 
    elif CURRENCY_buy =='GBP' or CURRENCY_sell =='GBP':
        if CURRENCY_buy !='GBP':
            return CURRENCY_buy
        if CURRENCY_sell !='GBP':
            return CURRENCY_sell
    elif CURRENCY_buy =='AUD' or CURRENCY_sell =='AUD':
        if CURRENCY_buy !='AUD':
            return CURRENCY_buy
        if CURRENCY_sell !='AUD':
            return CURRENCY_sell          
    elif CURRENCY_buy =='NZD' or CURRENCY_sell =='NZD':
        if CURRENCY_buy !='NZD':
            return CURRENCY_buy
        if CURRENCY_sell !='NZD':
            return CURRENCY_sell          
    elif CURRENCY_buy =='USD' or CURRENCY_sell =='USD':
        if CURRENCY_buy !='USD':
            return CURRENCY_buy
        if CURRENCY_sell !='USD':
            return CURRENCY_sell                                                                               
    elif CURRENCY_buy =='CAD' or CURRENCY_sell =='CAD':
        if CURRENCY_buy !='CAD':
            return CURRENCY_buy
        if CURRENCY_sell !='CAD':
            return CURRENCY_sell
    elif CURRENCY_buy =='CHF' or CURRENCY_sell =='CHF':
        if CURRENCY_buy !='CHF':
            return CURRENCY_buy
        if CURRENCY_sell !='CHF':
            return CURRENCY_sell
    elif CURRENCY_buy =='JPY' or CURRENCY_sell =='JPY':
        if CURRENCY_buy !='JPY':
            return CURRENCY_buy
        if CURRENCY_sell !='JPY':
            return CURRENCY_sell                         
    elif CURRENCY_buy =='ZAR' or CURRENCY_sell =='ZAR':
        if CURRENCY_buy !='ZAR':
            return CURRENCY_buy
        if CURRENCY_sell !='ZAR':
            return CURRENCY_sell                                             
    else:
        return np.nan


def consolidate_fx_record_to_single_row( join_on,vendor, source, source_filter, buy_sell_indicator , cols_to_update ,source_data ):
    try:

        split_df= split_dataframe_buy_sell(source_data, vendor, source, source_filter, buy_sell_indicator)
        source_data = split_df.get('source_data')
        df_fx_buy = split_df.get('fx_forwards_buy')
        df_fx_sell = split_df.get('fx_forwards_sell')

        df_fx_buy.set_index(join_on, inplace=True)
        df_fx_sell.set_index(join_on, inplace=True)

        # Update the buy record with the SELL data
        # Provide a list of columns to update on the main record in cols_to _update
        # What is happening here we are using the buy record and will update the columns related to Sell from the Sell Ddataframe.
        
        df_fx_buy.update(df_fx_sell[cols_to_update],overwrite=False)
        df_fx_buy.reset_index(inplace=True)
        df_fx_sell.reset_index(inplace=True)
        # Remove Forward FX records, this will remove both Buy and Sell records
        source_data_no_fx= source_data[(source_data[source] != source_filter)]
        
        source_data_final = pd.concat([source_data_no_fx,df_fx_buy],ignore_index=False)
        return source_data_final




    except Exception as e:
        print(f"Failed to join the datasets back together to produce one file {e}")






def custom_fx_pos_cur_par_and_pos_face(target_field, source, source_filter, source_list,vendor,source_data):
    # Target field is eith POS_CUR_PAR or POS Face, this is building out the logic
    # defined by the BA's to coded these two fields
    try:

        if vendor=='beazley':
            source_data[target_field] = np.where(
                source_data[source] == source_filter, # IF Type == 'FX Forward'
                np.where(
                    # source_list= ["CURRENCY","BUY_CURRENCY","BUY_AMOUNT","SELL_AMOUNT","QUANTITY"]
                    source_data[source_list[0]] == source_data[source_list[1]],
                    source_data[source_list[2]].astype(float),         #  Currency == Buy_Currency
                    source_data[source_list[3]].astype(float).abs(),  #  Currency != Buy_Currency
                ),
                source_data[source_list[4]].astype(float),               # ELSE (Type != 'FX Forward')
            )

        if vendor=='brit':

            buy_col = source_list[0]
            sell_col = source_list[1]
            qty_col = source_list[2]

            conditions = [
                source_data[sell_col].notna() & (source_data[sell_col] != ''),
                source_data[buy_col].notna() & (source_data[buy_col] != '')
            ]

            choices = [
                source_data[sell_col],
                source_data[buy_col]
            ]

            # Fallback cascade used when source == source_filter
            filtered_values = np.select(conditions, choices, default=source_data[qty_col])

            # Apply filtered_values when equal to source_filter; otherwise use quantity
            source_data[target_field] = np.where(
                source_data[source] == source_filter,
                filtered_values,
                source_data[qty_col]
            )
            
            
        return source_data
    except Exception as e:
        print(f'Failed to run custom transform {e} {target_field}')        

def custom_conditional(target_field,vendor,source,default_value,source_data):
    # source accepts an list of tuples, [(CUSIP,"CUSIP"),(SEDOL,"SEDOL"),(ISIN,"ISIN"), (NP.nan, "Internal Identifier")]
    # The first value in the tuple must match a series / column in the source_data
    try:

        if vendor=='brit' and target_field=='SECURITY_ID_TYPE':
            if isinstance(source, list):
                # Convert column names into (is_not_null, label) tuples
                results = [(source_data[col].notna(), label) for col, label in source]
                # Initialize with the fallback value and apply cases in order
                source_data[target_field] =  pd.Series(default_value, index=source_data.index).case_when(results)
            else:
                print(f'failed to transform {target_field}')


        if vendor=='brit' and target_field in ['MKT_PRICE','PRICE']:
            if isinstance(source, dict):
                source_filter = source.get('source_filter')
                src = source.get('source')
                nav = source.get('alias_1')
                qty = source.get('alias_2')

                # Convert columns to numeric, turning unparseable text into NaN
                nav_num = pd.to_numeric(source_data[nav], errors='coerce')
                qty_num = pd.to_numeric(source_data[qty], errors='coerce')

                condition = source_data[src].astype(str).str.contains(source_filter, na=False)
                calculated_price = (nav_num / qty_num).replace([np.inf, -np.inf], 0).fillna(0)

                source_data[target_field] = np.where(
                    condition,
                    calculated_price,
                    source_data[default_value]
                )

        return source_data

    except Exception as e:
        print(f'failed execute custom conditional for {target_field}, {e}')