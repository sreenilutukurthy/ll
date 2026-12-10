import os, sys, csv
sys.path.append(r'../../')
import pandas as pd

class StandardTests:
    """Purpose of this class is to provide standard test capability"""
    def attribute_not_null(data, attribute, test_case_id=None):
        # Check if the field has nulls, return the number of null values
        try:
            null_count = data[attribute].isnull().sum()
            return null_count
        except Exception as e:
            print(f'Test attribute not null failed, {e}')
        

    def attribute_length(data, attribute,min_length, max_length, nullable, test_case_id=None):
        try:
            min_len= data[attribute].str.len.min()
            max_len= data[attribute].str.len.min()

        
        except Exception as e:
            print(f'Test attribute length failed, {e}')

    def attribute_duplicate(data, attrbute,test_case_id=None):

        has_dupes = data[attrbute].duplicated().any()
        print(f"Are there duplicate IDs? {has_dupes}")

        # # 2. View the actual rows that contain the duplicate values
        # duplicate_rows = data[data[''].duplicated(keep=False)]
        # print(duplicate_rows)

    def attribute_conditional_mandatory(data,attribute, test_case_id=None):
        pass

    def attribute_accepted_values(data, attribute, accepted_value , test_case_id=None):
        pass

    def file_metadata():
        pass

    if __name__=='__main__':

        print('Automated Test running')
        file= r'../../test_data/csv/pos_wcm_20250731.csv'
        delimiter= ','
        print(file)
        print(os.path.isfile(file))
        # data_in = read_sample_file(file, delimiter)
        data_in = pd_read_source_file(file , delimiter)
        # print(data_in.head(10))


        print('isin check ',data_in['ISIN'].isnull().sum())
        print('sedol check', data_in['SEDOL'].isnull().sum())
        print('cusip check', data_in['CUSIP'].isnull().sum())
        print('base currency check ', data_in['BASE_CURRENCY'].isnull().sum())
        print('base currency profile', data_in['BASE_CURRENCY'].value_counts())

        print('isin check ', attribute_not_null(data_in,'ISIN' ))

        # for x, line in enumerate(data_in):
        #     print(x, line)

        print(data_in.head(10))