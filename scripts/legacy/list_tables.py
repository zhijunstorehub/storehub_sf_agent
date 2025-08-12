
import os
import requests
from dotenv import load_dotenv

def describe_table_schema():
    load_dotenv()
    
    supabase_url = os.getenv("SUPABASE_URL")
    service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    if not supabase_url or not service_role_key:
        print("Supabase URL or Service Role Key not found in .env file.")
        return

    try:
        spec_url = f"{supabase_url}/rest/v1/"
        
        headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}"
        }
        
        response = requests.get(spec_url, headers=headers)
        response.raise_for_status()
        
        spec = response.json()
        
        table_name = 'analysis_jobs'
        table_definition = spec.get('definitions', {}).get(table_name)
        
        if table_definition:
            print(f"Schema for table: {table_name}")
            properties = table_definition.get('properties', {})
            for column, details in properties.items():
                print(f"- {column}: {details.get('type')} (format: {details.get('format')}, default: {details.get('default')})")
        else:
            print(f"Table '{table_name}' not found in the OpenAPI specification.")

    except requests.exceptions.RequestException as e:
        print(f"An HTTP error occurred: {e}")
    except KeyError:
        print("Failed to parse the OpenAPI specification.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    describe_table_schema()
