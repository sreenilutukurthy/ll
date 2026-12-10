import xml.etree.ElementTree as ET
import pandas as pd

def parse_camt053_to_df(xml_file_path):
    tree = ET.parse(xml_file_path)
    root = tree.getroot()
    
    ns_prefix = ""
    if root.tag.startswith('{'):
        ns_prefix = root.tag.split('}')[0] + '}'
    
    stmt_path = f".//{ns_prefix}Stmt"
    iban_path = f"{ns_prefix}Acct/{ns_prefix}Id/{ns_prefix}IBAN"
    othr_path = f"{ns_prefix}Acct/{ns_prefix}Id/{ns_prefix}Othr/{ns_prefix}Id"


    bal_path = f"{ns_prefix}Bal"
    
    data_rows = []
    statements = root.findall(stmt_path)
    
    if not statements:
        print(f"WARNING: No <Stmt> tags found using namespace: {ns_prefix}")

    for stmt in statements:
        acct_id = stmt.findtext(iban_path)
        
        if not acct_id or acct_id.strip() == "":
            acct_id = stmt.findtext(othr_path)
            
        balances = stmt.findall(bal_path)
        
        for bal in balances:
            cd = bal.findtext(f"{ns_prefix}Tp/{ns_prefix}CdOrPrtry/{ns_prefix}Cd")

            if cd == "CLAV" : 
                amt_node = bal.find(f"{ns_prefix}Amt")
                amt_value = amt_node.text if amt_node is not None else None
                ccy = amt_node.get('Ccy') if amt_node is not None else None
                
                cdt_dbt = bal.findtext(f"{ns_prefix}CdtDbtInd")
                pos_date = bal.findtext(f"{ns_prefix}Dt/{ns_prefix}Dt")
                if not pos_date:
                    pos_date = bal.findtext(f"{ns_prefix}Dt/{ns_prefix}DtTm")
                
                data_rows.append({
                    'ID': acct_id, 'CCY': ccy, 'CD': cd, 
                    'AMT': amt_value, 'CdtDbtInd': cdt_dbt, 'POS_DATE': pos_date
                })
                
    return pd.DataFrame(data_rows)
