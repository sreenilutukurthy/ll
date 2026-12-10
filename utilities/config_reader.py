import configparser, shlex
from argparse import ArgumentParser as ap
from pathlib import Path
from collections import namedtuple
from utilities.logger import Logger

logger = Logger()

CONFIG= None

def read_config(env):

    """
    Read the configuration file for a specific environment.

    Args:
        env (str): The environment name (e.g., 'dev', 'sys', 'pp').
    Returns:
        dict: The settings from the configuration file.
    Raises:
        FileNotFoundError: If the configuration file is not found.
        KeyError: If the 'settings' section is missing.
    """
    config = configparser.ConfigParser(interpolation=None)
    config_dir = Path(__file__).parent.parent / 'configs'
    config_file = config_dir / f'config_{env}.ini'

    # Check if the file exists
    if not config_file.exists():
        logger.error(f"Configuration file not found: {config_file}")
        raise FileNotFoundError(f"Configuration file not found: {config_file}")

    logger.info(f"Reading configuration file: {config_file}")
    config.read(config_file)

    # Ensure 'settings' section exists
    if 'settings' not in config:
        logger.error(f"'settings' section not found in the configuration file: {config_file}")
        raise KeyError("'settings' section not found in the configuration file")

    return config

def main():

    parser = ap(description="Please provide the environment you wish to run the Automated Tests on\n" \
    "Provide the env in single quotes all lower case. The environments supported include 'dev', 'sys','pp'")
    parser.add_argument('--env',action='store',help="Ensure the value is either 'dev', 'sys','pp'")
 
    while True:

        try:
            user_input = input("Enter arguments --env dev | --env sys | exit to quit): ").strip()

            if user_input.lower() == "exit":
                print("Exiting...")
                break

            if not user_input:
                continue
            # 2. Use shlex to safely split text like a shell (handles quotes correctly)
            args_list = shlex.split(user_input)
            # 3. Parse the list explicitly
            parsed_args = parser.parse_args(args_list)
            # # 4. If parsing succeeds, break the loop and proceed
            if parsed_args.env not in ['dev','sys','pp']:
                print(f"You have not entered one of the correct environments:")
                continue

            print(f"Success! Env: {parsed_args.env}")

            global CONFIG
            CONFIG= read_config(parsed_args.env)
            break

        except SystemExit:
        # argparse automatically prints the error message before raising SystemExit
            print("Invalid arguments. Please try again.\n")

def get_database_config(database_config):
    try:

        server= database_config['server']
        database= database_config['database']
        driver= database_config['driver']
        authentication= database_config['authentication']
        encrypt= database_config['encrypt']
        trusted_connection= database_config['trusted_connection']
        trust_server_certificate= database_config['trust_server_certificate']

        return server

    except Exception as e:
        print(f'Database config not found {e}')

if __name__=='__main__':

    # Get Configguration Environment
    main()
    # Get config, parameter
    config_type='database'
    db_config=CONFIG[config_type]

