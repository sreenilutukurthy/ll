"""This Azure devops utility fetch the work itmes from ADO board based on the ids"""

import requests
from requests.auth import HTTPBasicAuth
from utilities.config_reader import read_config  # Assuming your existing config reader module
from utilities.logger import Logger


logger = Logger()


class AzureDevOpsWorkItemsUtilities:
    """This utility class fetch work items from Azure DevOps."""
    def __init__(self, env='dev'):
        """
        Initialize the Azure DevOps API utility with environment-specific configurations.

        Args:
            env (str): The environment to use ('dev', 'qa', 'prod'). Defaults to 'dev'.
        """
        self.config = read_config(env)  # Read environment-specific config
        self.organization = self.config.get('organization')
        self.project = self.config.get('project')
        self.personal_access_token = self.config.get('ado_personal_access_token')
        self.base_url = f"https://dev.azure.com/{self.organization}/{self.project}/_apis/wit"
        self.headers = {
            'Content-Type': 'application/json'
        }

    def get_work_items(self, work_item_ids: list[int] = None, api_version: str = "5.1") -> dict:
        """
        Fetch work items from Azure DevOps.

        Args:
            work_item_ids (list[int], optional): List of work item IDs to fetch. Defaults to None (fetch all).
            api_version (str, optional): API version. Defaults to "5.1".

        Returns:
            dict: A dictionary containing the response data or error details.
        """
        logger.info("get work items from azure dashboard")
        # Construct the URL
        ids_param = f"ids={','.join(map(str, work_item_ids))}" if work_item_ids else ""
        url = f"{self.base_url}/workitems?{ids_param}&api-version={api_version}"

        # Send GET request
        try:
            response = requests.get(
                url,
                auth=HTTPBasicAuth('', self.personal_access_token),  # Use PAT as password, username can be empty
                headers=self.headers
            )

            # Handle the response
            if response.status_code == 200:
                return {"status": "success", "data": response.json()}
            else:
                return {"status": "error", "code": response.status_code, "message": response.text}
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Failed to get work items: {e}")
            return {"status": "error", "message": str(e)}
        except Exception as e:
            logger.error(f"Failed to get work items: {e}")
            return {"status": "error", "message": str(e)}


# # example:
# # Initialize the utility for the desired environment
# azure_api = AzureDevOpsAPI(env='dev')
#
# # Fetch specific work items
# work_item_ids = [1, 2, 3]
# response = azure_api.get_work_items(work_item_ids)
#
# if response["status"] == "success":
#     print("Work items retrieved successfully:")
#     print(response["data"])
# else:
#     print(f"Failed to fetch work items: {response['message']}")
