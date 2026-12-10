"""
This utility provides the functions to create and delete testcases in ADO,
it also provide method to create test cases using excel.
"""

import requests
import pandas as pd
from requests.auth import HTTPBasicAuth
from utilities.config_reader import read_config  # Assuming the existing config_reader module
from utilities.logger import Logger

logger = Logger()


class AzureDevOpsTestCaseUtilities:
    """
    This class provides the functions to create and delete testcases in ADO,
    it also provide method to create test cases using excel.
    """
    def __init__(self, env='dev'):
        """
        Initialize the Azure DevOps Test Case API utility with environment-specific configurations.

        Args:
            env (str): The environment to use ('dev', 'qa', 'prod'). Defaults to 'dev'.
        """
        self.config = read_config(env)  # Load the environment-specific configuration
        self.organization = self.config.get('organization')
        self.project = self.config.get('project')
        self.personal_access_token = self.config.get('ado_personal_access_token')
        self.base_url = f"https://dev.azure.com/{self.organization}/{self.project}/_apis"
        self.work_item_type = "Test Case"
        self.headers = {
            # 'Content-Type': 'application/json-patch+json'
            'Content-Type': 'application/json-patch+json'

        }
        self.work_item_type = "Test Case"

    def create_test_case(self, payload: list) -> dict:
        """
        Create a new test case in Azure DevOps.

        Args:
            payload (list): The payload for creating the test case.

        Returns:
            dict: A dictionary containing the response data or error details.
        """
        url = f"{self.base_url}/wit/workitems/${self.work_item_type}?api-version=5.1"
        print(f"url : {url}")
        try:
            logger.info(" Create a new test case in Azure DevOps.")

            response = requests.post(
                url,
                auth=HTTPBasicAuth('', self.personal_access_token),  # Use PAT as password, username can be empty
                json=payload,
                headers=self.headers
            )
            print(response.status_code)
            if response.status_code in [200, 201]:
                return {"status": "success", "data": response.json()}
            else:
                print(response.text)
                return {"status": "error", "code": response.status_code, "message": response.text}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def create_test_cases_from_excel(self, file_path: str, sheet_name: str = None) -> list:

        """
        Create multiple test cases from an Excel file.

        Args:
            file_path (str): Path to the Excel file.
            sheet_name (str, optional): Specific sheet name in the Excel file. Defaults to None.

        Returns:
            list: A list of dictionaries containing the response for each test case creation.
        """
        try:
            logger.info(" Create a new test case in Azure DevOps.")

            payloads = self.generate_payload_from_excel(file_path, sheet_name)
            responses = []
            for payload in payloads:
                logger.info(f"payload: {payload}")
                response = self.create_test_case(payload)
                print(f"response values-- >{response.values()}")
                responses.append(response)
            return responses
        except Exception as e:
            print("Exception handled in Create a new test case in Azure DevOps.", {e})

    def delete_test_case(self, test_case_ids):
        """
        Delete one or more test cases in Azure DevOps.

        Args:
            test_case_ids (int | list): A single test case ID or a list of test case IDs to delete.

        Returns:
            dict: A dictionary containing the deletion status for each test case ID.
        """
        try:
            logger.info("Delete one or more test cases in Azure DevOps.")
            if not isinstance(test_case_ids, list):
                test_case_ids = [test_case_ids]
            results = {}
            for test_case_id in test_case_ids:
                url = f"{self.base_url}/test/testcases/{test_case_id}?api-version=5.1-preview.1"
                try:
                    response = requests.delete(
                        url,
                        auth=HTTPBasicAuth('', self.personal_access_token),  # Use PAT as password, username can be empty
                        headers=self.headers
                    )
                    if response.status_code == 204:
                        results[test_case_id] = "Successfully deleted"
                    else:
                        results[test_case_id] = f"Failed with status code {response.status_code}: {response.text}"
                except Exception as e:
                    results[test_case_id] = f"Error: {str(e)}"
            return results
        except Exception as e:
            print("Delete one or more test cases in Azure DevOps", {e})

    @staticmethod
    def generate_payload_from_excel(file_path: str = '../test_data/test_case_file/azure_devops_testcases.xlsx',
                                    sheet_name: str = None) -> list:
        """
        Generate payload JSON arrays for Azure DevOps from an Excel file.

        Args:
            file_path (str, optional): Path to the Excel file. Defaults to 'test_data/test_case_file/azure_devops_testcases.xlsx'.
            sheet_name (str, optional): Specific sheet name in the Excel file. Defaults to None (reads the first sheet).

        Returns:
            list: A list of payloads, one for each row in the Excel file.
        """
        try:
            logger.info(" Generate payload JSON arrays for Azure DevOps from an Excel file.")

            # Read the Excel file
            data = pd.read_excel(file_path, sheet_name=sheet_name)

            # If multiple sheets are loaded (data is a dict), use the first sheet
            if isinstance(data, dict):
                first_sheet_name = list(data.keys())[0]  # Get the first sheet name
                print(f"Multiple sheets detected. Defaulting to the first sheet: {first_sheet_name}")
                data = data[first_sheet_name]

            if not isinstance(data, pd.DataFrame):
                raise ValueError(f"The loaded object is not a DataFrame. Type: {type(data)}")

            # List to store generated payloads
            payloads = []

            # Iterate over each row and generate the payload
            for _, row in data.iterrows():
                payload = [
                    {
                        "op": "add",
                        "path": "/fields/System.Title",
                        "value": row.get("System.Title", "")
                    },
                    {
                        "op": "add",
                        "path": "/fields/System.Description",
                        "value": row.get("System.Description", "")
                    },
                    {
                        "op": "add",
                        "path": "/fields/Microsoft.VSTS.TCM.ReproSteps",
                        "value": row.get("ReproSteps", "")
                    },
                    {
                        "op": "add",
                        "path": "/fields/System.State",
                        "value": row.get("System.State", "")
                    },
                    {
                        "op": "add",
                        "path": "/fields/System.Tags",
                        "value": row.get("System.Tags", "")  # Handling optional Tags
                    }
                ]
                payloads.append(payload)

            return payloads

        except FileNotFoundError as e:
            raise FileNotFoundError(f"The file at path '{file_path}' does not exist. Please provide a valid file path.") from e
        except Exception as e:
            raise Exception(f"An error occurred while processing the Excel file: {str(e)}") from e


# Example:
# # Initialize the API class

FILE_PATH = '../test_data/test_case_file/azure_devops_testcases.xlsx'
SHEET_NAME = None  # Or specify a sheet name
utility = AzureDevOpsTestCaseUtilities()
try:
    utility.create_test_cases_from_excel("../test_data/test_case_file/azure_devops_testcases.xlsx", "TestScenario")
except Exception as e:
    print(f"Error: {e}")

#
# # Delete specific test cases
# deletion_responses = AzureDevOpsTestCaseUtilities().delete_test_case([23])
# print(deletion_responses)
