"""
    This utility provide functions to update the test cases status
"""
import xml.etree.ElementTree as ET
import requests
from utilities.logger import Logger
from utilities.config_reader import read_config


logger = Logger()


class AzureDevOpsTestPlanStatusUpdateUtilities:
    """
    This class provide functions to update the test cases status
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
        self.report_dir = 'test_output/reports'
        self.results_file = f"{self.report_dir}/results.xml"

    def parse_test_results(self):
        """Method to fetch the xml results generated and map the test case id to the test case results"""
        logger.info("Parsing test if and outcome from the results file")
        try:
            test_results = []
            tree = ET.parse(self.results_file)
            root = tree.getroot()

            for testcase in root.findall(".//testcase"):
                test_case_id = None
                outcome = "Passed"

                for prop in testcase.findall(".//property"):
                    if prop.get("name") == "test_case_id":
                        test_case_id = prop.get("value")

                if testcase.find("failure") is not None:
                    outcome = "Failed"
                elif testcase.find("skipped") is not None:
                    outcome = "NotExecuted"

                if test_case_id:
                    test_results.append({"id": test_case_id, "outcome": outcome})

            print(f"Test results from xml file: {test_results}")
            return test_results
        except Exception as e:
            print(f"Exception occured, {e}")
            logger.error("Could not parse xml file")
            raise

    def update_individual_test_case_result(self, test_case_id, outcome, azure_token):
        """
        Update the individual test case outcome based on run results
        """
        url = f"{self.base_url}/wit/workitems/{test_case_id}?api-version=6.0"
        print(f"Url to update individual test case is {url}")
        logger.info("Updating tets case results to ADO")
        payload = [
            {
                "op": "add",
                "path": "/fields/Custom.ExecutionStatus",
                "value": outcome,
            }]
        print(f"Payload to update individual test case is {payload}")

        headers = {
            "Content-Type": "application/json-patch+json",
            "Authorization": f"Bearer {azure_token}",
        }
        try:
            logger.info("Posting patch request to update test case results")
            response = requests.patch(url, json=payload, headers=headers)

            if response.status_code == 200:
                return {"status": "success", "data": response.json()}
            else:
                return {"status": "error", "code": response.status_code, "message": response.text}

        except Exception as e:
            return {"status": "error", "message": str(e)}

    def run_test_update_result(self, azure_token):
        """Final method to parse results and update individual test case results to ADO"""
        print("Parsing test results...............")
        test_results = self.parse_test_results()
        logger.info("Parsing of result file completed")

        if not test_results:
            print("No test results found")
            exit(1)

        selected_ids_outcome = {}

        for result in test_results:
            test_case_id = result["id"]
            outcome = result["outcome"]
            selected_ids_outcome[test_case_id] = outcome

        for test_case_id, outcome in selected_ids_outcome.items():
            print(f"Updating individual test case results: test case {test_case_id} outcome {outcome}")
            outcome = outcome.capitalize()
            self.update_individual_test_case_result(test_case_id, outcome, azure_token)
        logger.info("Test case results in ADO test case updated")


def test_update_test_plan(azure_token):
    """
       This function used to run the function run_test_update_result.
    """
    runner = AzureDevOpsTestPlanStatusUpdateUtilities()

    print(f" token fetched is : {azure_token}")
    if not azure_token:
        raise ValueError("Azure Devops token is missing First step")
    runner.run_test_update_result(azure_token)
