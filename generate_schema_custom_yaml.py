import pandas as pd
import yaml
import os

class DbtDumper(yaml.SafeDumper):
    """Custom dumper to prevent yaml blocks from format shifting."""
    def increase_indent(self, flow=False, indentless=False):
        return super(DbtDumper, self).increase_indent(flow, False)

def generate_dbt_yaml(csv_filename, output_filename):
    # FORCE ABSOLUTE PATHS: Saves files exactly where this script lives
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, csv_filename)
    output_yaml_path = os.path.join(script_dir, output_filename)
    
    if not os.path.exists(csv_path):
        print(f"❌ ERROR: Cannot find CSV file at: {csv_path}")
        return

    # Read the data framework safely, forcing all text columns to strings
    df = pd.read_csv(csv_path).fillna('')
    print(f"📋 Found {len(df)} rows in {csv_filename}")
    
    models_dict = {}
    
    for idx, row in df.iterrows():
        # Safeguard: ensure everything is treated as a string to prevent split errors
        m_name = str(row.get('model_name', '')).strip()
        m_desc = str(row.get('description', '')).strip()
        col_name = str(row.get('column_name', '')).strip()
        t_type = str(row.get('test_type', '')).strip()
        t_args = str(row.get('test_args', '')).strip()
        tag = str(row.get('tag', '')).strip()
        src_col = str(row.get('source_column', '')).strip()
        src_m = str(row.get('source_model', '')).strip()
        print(src_col, src_m)
        
        # Skip completely empty filler rows
        if not m_name or not col_name:
            continue
        
        # Initialize model block if new
        if m_name not in models_dict:
            models_dict[m_name] = {
                "name": m_name,
                "description": m_desc,
                "columns_map": {}
            }
            
        columns_map = models_dict[m_name]["columns_map"]
        
        # Initialize column mapping if new
        if col_name not in columns_map:
            columns_map[col_name] = {
                "name": col_name,
                "tests": []
            }
            
        # Unpack arguments safely if present (e.g., max_length: 60)
        test_config = {}
        if t_args and t_args.lower() != 'nan':
            for arg in t_args.split(';'):  # Using semicolon to prevent conflict with inner lists
                if ':' in arg:
                    k, v = arg.split(':', 1)
                    val = v.strip()
                    test_config[k.strip()] = int(val) if val.isdigit() else val

        # FIXED: Corrected the nesting structure for custom dbt tests
        if t_type in  ["not_in_source","position_direct_mapping"]:
            test_body = {
                "source_column": src_col,
                "source_model": src_m,
                "config": {
                    "tags": tag
                }
            }
        else:
            test_body = {"config": {"tags": tag}} if tag else {}
            if test_config:
                test_body.update(test_config)
                
        columns_map[col_name]["tests"].append({t_type: test_body})

    # Restructure into standard array sequences for YAML output
    output_models = []
    for m_name, m_info in models_dict.items():
        formatted_columns = [
            {"name": c_info["name"], "tests": c_info["tests"]}
            for c_info in m_info["columns_map"].values()
        ]
        output_models.append({
            "name": m_info["name"],
            "description": m_info["description"],
            "columns": formatted_columns
        })
        
    print(f"Processed {len(output_models)} unique model(s).")
    
    # Force file creation and flush data
    if not output_models:
        print("⚠️ WARNING: No valid model data processed. schema.yml will be blank.")
        
    # Wrap in standard top-level dbt version block
    final_output = {
        "version": 2,
        "models": output_models
    }
        
    with open(output_yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(final_output, f, Dumper=DbtDumper, default_flow_style=False, sort_keys=False)
        f.flush()
        os.fsync(f.fileno()) # Force the operating system to write directly to disk
        
    print(f"🚀 SUCCESS: File successfully written to: {output_yaml_path}")

# Execute conversion 
generate_dbt_yaml("test_custom_definitions.csv", "schema_custom_copy.yml")
