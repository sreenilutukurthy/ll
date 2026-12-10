"""This Azure devops utility fetch the defects from ADO board based on the ids"""

import requests
from requests.auth import HTTPBasicAuth
from utilities.config_reader import read_config  # Assuming the existing config_reader module
from utilities.logger import Logger


logger = Logger()


class AzureDevOpsDefectUtilities:
    """This utility class fetch defects from Azure DevOps."""

    def __init__(self, env='dev'):
        """
        Initialize the Azure DevOps Defect API utility with environment-specific configurations.

        Args:
            env (str): The environment to use ('dev', 'qa', 'prod'). Defaults to 'dev'.
        """
        self.config = read_config(env)  # Load the environment-specific configuration
        self.organization = self.config.get('organization')
        self.project = self.config.get('project')
        self.personal_access_token = self.config.get('ado_personal_access_token')
        self.base_url = f"https://dev.azure.com/{self.organization}/{self.project}/_apis/wit"

        self.headers = {'Content-Type': 'application/json-patch+json'}

    def create_defect(self, title: str, description: str, state: str, severity: str, tags: str = "",
                      assigned_to: str = "", priority: int = 1, repro_steps: str = "", system_info: str = "", test_level: str = "") -> dict:
        """
        Create a new defect in Azure DevOps.

        Args:
            title (str): The title of the defect.
            description (str): The description of the defect.
            state (str): The state of the defect (e.g., 'New', 'Active').
            severity (str): The severity level of the defect (e.g., 'Critical', 'High').
            tags (str, optional): Semicolon-separated list of tags. Defaults to an empty string.
            assigned_to (str, optional): The user to assign the defect to. Defaults to an empty string.
            priority (int, optional): The priority of the defect. Defaults to 1.
            iteration_path (str): The iteration path for the defect.

        Returns:
            dict: A dictionary containing the response data or error details.
        """
        logger.info("Creating defect in azure devops dashborad")
        url = f"{self.base_url}/workitems/$Bug?api-version=5.1"
        payload = [
            {
                "op": "add",
                "path": "/fields/System.Title",
                "value": title
            },
            {
                "op": "add",
                "path": "/fields/System.Description",
                "value": description
            },
            {
                "op": "add",
                "path": "/fields/System.State",
                "value": state
            },
            {
                "op": "add",
                "path": "/fields/Microsoft.VSTS.Common.Severity",
                "value": severity
            },
            {
                "op": "add",
                "path": "/fields/System.Tags",
                "value": tags
            },
            {
                "op": "add",
                "path": "/fields/System.AssignedTo",
                "value": assigned_to
            },
            {
                "op": "add",
                "path": "/fields/Microsoft.VSTS.Common.Priority",
                "value": priority
            },
            # {
            #     "op": "add",
            #     "path": "/fields/Repro Steps",  # Updated field name
            #     "value": repro_steps
            # },
            # {
            #     "op": "add",
            #     "path": "/fields/System.SystemInfo",
            #     "value": system_info
            # }
            {
                "op": "add",
                "path": "/fields/48217610",  # Field ID for custom field 1
                "value": system_info  # Replace with your custom field value
            },
            {
                "op": "add",
                "path": "/fields/48217611",  # Field ID for custom field 2
                "value": repro_steps  # Replace with your custom field value
            },
            {
                "op": "add",
                "path": "/fields/Custom.TestLevel",
                "value": test_level
            }
        ]

        try:
            response = requests.post(
                url,
                auth=HTTPBasicAuth('', self.personal_access_token),
                json=payload,
                headers=self.headers
            )

            if response.status_code in [200, 201]:
                return {"status": "success", "data": response.json()}
            else:
                return {"status": "error", "code": response.status_code, "message": response.text}
        except Exception as e:
            logger.error(f"Defect createion Failed {e}")
            return {"status": "error", "message": str(e)}

    def update_defect_status(self, defect_id: int, new_state: str) -> dict:
        """
        Update the status of a defect in Azure DevOps.

        Args:
            defect_id (int): The ID of the defect to update.
            new_state (str): The new state of the defect (e.g., 'Active', 'Resolved', 'Closed').

        Returns:
            dict: A dictionary containing the response data or error details.
        """
        logger.info("Updating the defect status in azure dashboard")
        url = f"{self.base_url}/workitems/{defect_id}?api-version=5.1"
        payload = [
            {
                "op": "add",
                "path": "/fields/System.State",
                "value": new_state
            }
        ]

        try:
            response = requests.patch(
                url,
                auth=HTTPBasicAuth('', self.personal_access_token),
                json=payload,
                headers=self.headers
            )

            if response.status_code == 200:
                return {"status": "success", "data": response.json()}
            else:
                return {"status": "error", "code": response.status_code, "message": response.text}
        except Exception as e:
            logger.error(f"Failed to update defect status: {e}")
            return {"status": "error", "message": str(e)}


# def test_defect_utility():
# Example:
# # Initialize the AzureDevOpsDefectAPI
# defect_api = AzureDevOpsDefectUtilities(env='dev')
#
# repro_steps = """
# 1. Navigate to the application’s login page.
# 2. Enter a valid username and password.
# 3. Click the "Login" button.
# 4. Observe that the application shows a blank screen instead of redirecting to the dashboard.
# """
# system_info = """
# - Operating System: Windows 10 Pro, Version 20H2
# - Browser: Google Chrome, Version 89.0.4389.82 (Official Build) (64-bit)
# - Application Version: 1.2.3
# - Browser Extensions: None enabled
# - Network Configuration: Corporate VPN enabled
# - System Locale: English (United States)
# - Browser Language Settings: English
# """
#
# # Example 1: Create a new defect
# creation_response = defect_api.create_defect(
#     title="Critical Defect: API Failure",
#     description="API fails to return the expected response during heavy load.",
#     state="New",
#     severity="1 - Critical",
#     tags="API;Performance;Critical",
#     assigned_to="khilesh.fegade@accenture.com",
#     priority=1,
#     repro_steps=repro_steps,
#     test_level="Acceptance",
#     system_info=system_info
# )
#
# if creation_response["status"] == "success":
#     defect_id = creation_response["data"]["id"]
#     print(f"Defect created successfully with ID: {defect_id}")
# else:
#     print(f"Failed to create defect: {creation_response['message']}")


# Example2: Update the defect status
# Create an instance of AzureDevOpsDefectUtilities
# azure_devops_util = AzureDevOpsDefectUtilities(env='dev')  # Pass the environment ('dev', 'qa', 'prod') if needed
#
# # Defect ID and new state to update
# defect_id = 24  # Replace with your actual defect ID
# new_state = 'Resolved'  # Replace with the desired new state
#
# # Call the update_defect_status method
# result = azure_devops_util.update_defect_status(defect_id, new_state)
#
# # Print the result or handle it as needed
# print(result)
