"""
    This utility contains functions to fetch test case ids, create test run, update test case results,
    complete test run and parse the results.
"""
import re
import json
import subprocess
import requests
from requests.auth import HTTPBasicAuth
from utilities.logger import Logger
from utilities.config_reader import read_config


logger = Logger()


class AzureDevOpsTestCaseStatusUpdateUtilities:
    """
        This class contains the function to update the status of Azure test cases.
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
        self.test_plan_id = ""
        self.test_suite_id = ""
        self.report_dir = 'test_output/reports'
        self.headers = {
            'Content-Type': 'application/json-patch+json'
        }

        # Set up authentication
        self.auth = HTTPBasicAuth('', self.personal_access_token)  # Username is empty; PAT goes as the password

    def fetch_test_point_ids(self):
        """
        Fetch test point from Azure DevOps Test Plan and Suite
        """

        url = f"{self.base_url}/test/Plans/{self.test_plan_id}/Suites/{self.test_suite_id}/testcases?api-version=7.0"
        print(f"=============url is : {url} =============================")
        try:
            response = requests.get(url, auth=self.auth)
            logger.info("Fetching test Points")
            print(f"Fetching test points from: {url}")
            print(f"Response status code: {response.status_code}")
            response.raise_for_status()     # Raise error id request fails
            data = response.json()

            if "value" in data and isinstance(data["value"], list):
                test_case_ids = [int(item["testCase"]["id"]) for item in data["value"] if "testCase" in item and "id" in item["testCase"]]
                print(f"Extracted test case ids: {test_case_ids}")
                return test_case_ids
            else:
                print("No test cases found or response is empty")
                return None
        except requests.exceptions.RequestException as e:
            print(f"Error fetching test points: {e}")
            return

    def create_test_run(self, test_cases):
        """
        Create a new test run in Azure DevOps.
        """
        url = f"{self.base_url}/test/runs?api-version=6.0"
        print(f"create test run url is : {url}")
        logger.info("Creating a test run")

        payload = {
            "name": "Automated Test Run",
            "plan": {"id": self.test_plan_id},
            "suite": {"id": self.test_suite_id},
            "testCases": [{"id": test_case_id} for test_case_id in test_cases],
            "automated": True
        }
        print(f"Payload for create test run is: {payload}")
        try:
            response = requests.post(url, json=payload, auth=self.auth)
            logger.info("Creating test results")
            print(f"Creating test run at : {url}")
            response.raise_for_status()
            run_data = response.json()
            print(f"Test run created successfully: {run_data['id']}")
            return run_data["id"]
        except requests.exceptions.HTTPError as e:
            print(f"HTTP error occured while creating a test run: {e}")
            print(f"Response status code: {response.status_code}")
            raise

    def update_test_case_results(self, run_id, test_case_id, outcome):
        """
        Update the test case results is Azure Devops
        """
        logger.info("Updating test case results")
        url = f"{self.base_url}/test/Runs/{run_id}/results?api-version=6.0"
        payload = [{
            "testPoint": {"id": test_case_id},
            "testCase": {"id": test_case_id},
            "testCaseRevision": 1,
            "testCasetitle": f"Test Case {test_case_id}",
            "outcome": outcome,
            "state": "Completed",
        }]
        try:
            logger.info("Sending request to update test case")
            response = requests.post(url, json=payload, auth=self.auth)
            response.raise_for_status()
            print(f"Test case {test_case_id} result updated to : {outcome}")
        except requests.exceptions.RequestException as e:
            print(f"Error updating the test case results: {e}")
            raise

    def update_individual_test_case_result(self, test_case_id, outcome):
        """
        Update the individual test case outcome based on run results
        """
        logger.info("Updating test case in ADO with outcome")
        url = f"{self.base_url}/wit/workitems/{test_case_id}?api-version=6.0"
        print(f"Url to update individual test case is {url}")
        payload = [
            {
                "op": "add",
                "path": "/fields/Custom.ExecutionStatus",
                "value": outcome,
            }]
        print(f"Payload to update individual test case is {payload}")
        try:
            response = requests.patch(url, json=payload, auth=self.auth, headers=self.headers)

            if response.status_code == 200:
                return {"status": "success", "data": response.json()}
            else:
                return {"status": "error", "code": response.status_code, "message": response.text}

        except Exception as e:
            return {"status": "error", "message": str(e)}

    def complete_test_run(self, run_id):
        """
        Marks test run as completed
        """
        logger.info("Marking test run as complete")
        url = f"{self.base_url}/test/runs/{run_id}?api-version=6.0"
        print(url)
        payload = {"state": "Completed"}
        try:
            response = requests.patch(url, json=payload, auth=self.auth)
            print(f"Completing test run at {url}")
            response.raise_for_status()
            print(f"Test run {run_id} marked as completed.")
        except requests.exceptions.RequestException as e:
            print(f"Error completing test run: {e}")

    def parse_test_results(self, file_path):
        """
        Parse the json test report to extract test case outcomes
        """
        try:
            logger.info("Parsing test results")
            with open(file_path, 'r', encoding="utf-8") as f:
                report = json.load(f)
            test_case_results = {}
            for test in report.get('tests', []):
                outcome = test.get('outcome')
                print(f"Outcome from report===========: {outcome}")
                keywords = test.get('keywords', [])
                test_case_id = None
                for keyword in keywords:
                    match = re.match(r'ado_test_case_id=(\d+)', keyword)
                    if match:
                        test_case_id = match.group(1)
                        print(f"test case id from report=========: {test_case_id}")
                        break
                if test_case_id and outcome:
                    test_case_results[test_case_id] = outcome
            return test_case_results
        except Exception as e:
            print("Exception handled in Parsing test results.", {e})

    def run_test_and_update_results(self):
        """
        Run tests using pytest and update results in Azure Devops
        """
        try:
            logger.info("pytest and update results in Azure Devops")
            test_cases = self.fetch_test_point_ids()
            print(f"Test points: {test_cases}")

            run_id = self.create_test_run(test_cases)

            selected_ids_outcome = {}

            print(f"========= Triggering the test case based on ID: {test_cases}")
            command = ['pytest', '-s', 'tests/ui/test_crystal.py', f'--ado-test-cases={','.join(map(str, test_cases))}', f'--html={self.report_dir}/execution_report.html', '--json-report', f'--json-report-file={self.report_dir}/report.json']

            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            print(f"Test run output: {result.stdout}")
            print(f"Test run error: {result.stderr}")

            test_results = self.parse_test_results('test_output/reports/report.json')
            print(f"Test results after execution is :  {test_results}")

            for test_case_id, outcome in test_results.items():
                selected_ids_outcome[test_case_id] = outcome

            for test_case_id, outcome in selected_ids_outcome.items():
                print(f" run_id is :{run_id}   test_case_id is {test_case_id}  outcome is {outcome}")
                self.update_test_case_results(run_id, test_case_id, outcome)

            for test_case_id, outcome in selected_ids_outcome.items():
                print(f"Updating individual test case results: test case {test_case_id} outcome {outcome}")
                outcome = outcome.capitalize()
                self.update_individual_test_case_result(test_case_id, outcome)

            self.complete_test_run(run_id)
        except Exception as e:
            print("Exception handled in pytest and update results in Azure Devops.", {e})


def test_ado_updation():
    runner = AzureDevOpsTestCaseStatusUpdateUtilities()
    runner.run_test_and_update_results()
