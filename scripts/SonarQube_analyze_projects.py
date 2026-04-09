import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
import logging
import time
from threading import Lock
import shutil
from pathlib import Path
import zipfile


total_projects = 0
processed_projects = 0
start_time = 0
lock = Lock()

SONAR_URL = "http://localhost:9000"
SONAR_TOKEN = "squ_b5b159b9cb44270761bf2c267d6a703b45e455a9"

# Temporarily used for java binaries; should change to actually compile java projects.
# "-Dsonar.java.binaries={EMPTY_DIR}"
EMPTY_DIR = "EMPTY_DIRECTORY" 
ERROR_DIR = Path("ERROR_DIRECTORY")

# Configure logging to separate files based on log level
log_file_info = 'sonar_scan_info.log'
log_file_warning = 'sonar_scan_warning.log'
log_file_error = 'sonar_scan_error.log'
log_file_debug = 'sonar_scan_debug.log'

for log_file in [log_file_info, log_file_warning, log_file_error, log_file_debug]:
    if os.path.exists(log_file):
        os.remove(log_file)

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

# Create handlers for each log level
file_handler_info = logging.FileHandler(log_file_info)
file_handler_info.setLevel(logging.INFO)

file_handler_warning = logging.FileHandler(log_file_warning)
file_handler_warning.setLevel(logging.WARNING)

file_handler_error = logging.FileHandler(log_file_error)
file_handler_error.setLevel(logging.ERROR)

file_handler_debug = logging.FileHandler(log_file_debug)
file_handler_debug.setLevel(logging.DEBUG)

# Create formatters and add them to the handlers
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

file_handler_info.setFormatter(formatter)
file_handler_warning.setFormatter(formatter)
file_handler_error.setFormatter(formatter)
file_handler_debug.setFormatter(formatter)

# Add handlers to the logger
logger.addHandler(file_handler_info)
logger.addHandler(file_handler_warning)
logger.addHandler(file_handler_error)
logger.addHandler(file_handler_debug)

def format_time(seconds):
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d}"

def move_to_error_dir(project_path, project_info):
    error_path = ERROR_DIR / Path(*project_info)
    logger.info(f"Moving failed project {project_path} to {error_path}")
    error_path.mkdir(parents=True, exist_ok=True)
    try:
        shutil.move(project_path, error_path)
        logger.info(f"Successfully moved {project_path} to {error_path}")
    except Exception as e:
        logger.error(f"Error moving {project_path} to {error_path}: {e}")

def run_command(cmd, cwd, project_info):
    try:
        completed_process = subprocess.run(
            cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
            text=True, check=True, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS
        )
        if "EXECUTION FAILURE" in completed_process.stdout or "EXECUTION FAILURE" in completed_process.stderr:
            logger.error(f"EXECUTION FAILURE detected {project_info} \n\tCommand: {cmd}\n")
            return False
    except subprocess.CalledProcessError as e:
        if "EXECUTION FAILURE" in e.stdout or "EXECUTION FAILURE" in e.stderr:
            logger.error(f"EXECUTION FAILURE detected. {project_info} \n\tCommand: {cmd}.\n\tError: {e}\n")
        else:
            logger.error(f"Non-EF Error detected. {project_info} \n\tCommand: {cmd}.\n\tError: {e}\n")
        logger.error(f"Output: {e.stdout}")
        logger.error(f"Error: {e.stderr}")
        print(f"Error. Check the log for details. {project_info}\n")
        return False

    logger.info(f"Command succeeded. {project_info} \n\tCommand: {cmd}\n")
    return True

def compile_java_project(root_folder):
    java_files_with_path = []
    for subdir, _, files in os.walk(root_folder):
        if 'src' in subdir.split(os.sep) and 'src/test' not in subdir:
            java_files = [f for f in files if f.endswith('.java')]
            if java_files:
                java_files_with_path += [os.path.join(subdir, java_file) for java_file in java_files]

    if java_files_with_path:
        print(f"Compiling Java files in {root_folder}...")
        
        # Prepare bin directory
        bin_folder = os.path.join(root_folder, "bin")
        if not os.path.exists(bin_folder):
            os.makedirs(bin_folder)

        compile_command = ["javac", "-d", bin_folder] + java_files_with_path
        
        try:
            subprocess.run(compile_command, check=True)
        except subprocess.CalledProcessError as e:
            print(f"Compilation failed in directory {root_folder} with error: {e}")

def analyze_project(project_info, project_path):
    global processed_projects, lock
    project_key = '_'.join(project_info)
    sanitized_project_key = 'project_' + ''.join(c if c.isalnum() or c in "-_.:" else '_' for c in project_key)

    all_commands_success = True

    match project_info[0]:
        case "java":
            # Maven Sonar Scan
            compile_java_project(project_path)
            all_commands_success &= run_command(["sonar-scanner.bat",
                f'-Dsonar.projectBaseDir="{project_path}"',
                f'-Dsonar.projectKey="{sanitized_project_key}"',
                f'-Dsonar.host.url="{SONAR_URL}"',
                f'-Dsonar.login="{SONAR_TOKEN}"',
                f'-Dsonar.java.binaries="{os.path.join(project_path, "bin")}"',
                '-Dsonar.exclusions="**/node_modules/**,**/site_packages/**,**/third_party/**,**/site-packages/**"',
                '-Dsonar.scm.exclusions.disabled="true"'
            ], project_path, project_info)
        case "nodejs":
            # javascript/TypeScript Sonar Scan
            # assume no dependencies needed
            all_commands_success &= run_command(["sonar-scanner.bat",
                f'-Dsonar.projectBaseDir="{project_path}"',
                f'-Dsonar.host.url="{SONAR_URL}"',
                f'-Dsonar.login="{SONAR_TOKEN}"',
                f'-Dsonar.projectKey="{sanitized_project_key}"',
                '-Dsonar.exclusions="**/node_modules/**,**/site_packages/**,**/third_party/**,**/site-packages/**"',
                '-Dsonar.scm.exclusions.disabled="true"'
            ], project_path, project_info)
        case "python":
            # Python Sonar Scan
            all_commands_success &= run_command(["sonar-scanner.bat",
                f'-Dsonar.projectBaseDir="{project_path}"',
                f'-Dsonar.host.url="{SONAR_URL}"',
                f'-Dsonar.login="{SONAR_TOKEN}"',
                f'-Dsonar.projectKey="{sanitized_project_key}"',
                '-Dsonar.exclusions="**/node_modules/**,**/site_packages/**,**/third_party/**,**/site-packages/**"',
                '-Dsonar.scm.exclusions.disabled="true"'
            ], project_path, project_info)
        case "php":
            # PHP Sonar Scan
            all_commands_success &= run_command(["sonar-scanner.bat",
                f'-Dsonar.projectBaseDir="{project_path}"',
                f'-Dsonar.host.url="{SONAR_URL}"',
                f'-Dsonar.login="{SONAR_TOKEN}"',
                f'-Dsonar.projectKey="{sanitized_project_key}"',
                '-Dsonar.exclusions="**/node_modules/**,**/site_packages/**,**/third_party/**,**/site-packages/**"',
                '-Dsonar.scm.exclusions.disabled="true"'
            ], project_path, project_info)
        case "csharp":
            # C#/.NET Sonar Scan
            # Must find csproj, then do dotnet sonarscanner begin, then dotnet build --no-incremental, then dotnet sonarscanner end
            csproj_path = None
            for root, _, files in os.walk(project_path):
                for file in files:
                    if file.endswith(".csproj"):
                        csproj_path = os.path.join(root, file)
            
            if csproj_path:
                all_commands_success &= run_command([
                    "dotnet", "sonarscanner", "begin",
                    f"/k:{sanitized_project_key}",
                    f'/d:sonar.host.url="{SONAR_URL}"',
                    f'/d:sonar.login={SONAR_TOKEN}',
                    "/d:sonar.scm.exclusions.disabled=true"
                ], project_path, project_info)
                all_commands_success &= run_command([
                    "dotnet", "build", csproj_path, "--no-incremental"
                ], project_path, project_info)
                all_commands_success &= run_command([
                    "dotnet", "sonarscanner", "end",
                    f"/d:sonar.login={SONAR_TOKEN}"
                ], project_path, project_info)
                        
    if not all_commands_success:
        move_to_error_dir(project_path, project_info)

    # Update and log progress
    with lock:
        processed_projects += 1
        elapsed_time = time.time() - start_time
        estimated_time_remaining = (total_projects - processed_projects) * (elapsed_time / processed_projects)
        print(f"Progress: {processed_projects}/{total_projects} projects processed. Elapsed Time: {format_time(round(elapsed_time))} seconds. Estimated Time Remaining: {format_time(round(estimated_time_remaining))} seconds")

def process_projects(project_paths):
    global total_projects, start_time
    total_projects = 0

    for project_path in project_paths:
        project_path_zip = project_path + ".zip"
        print(f"Checking project path: {project_path_zip}")

        project_path
        if os.path.exists(project_path):
            shutil.rmtree(project_path)

        # unzip to same directory
        with zipfile.ZipFile(project_path_zip, 'r') as zip_ref:
            zip_ref.extractall(project_path)
        project_path = project_path

        # get subfolder that is not _MACOSX, if _MACOSX exists
        macosx_exists = False
        for item in os.listdir(project_path):
            if item == "__MACOSX":
                macosx_exists = True

        if macosx_exists:
            for item in os.listdir(project_path):
                if item != "__MACOSX":
                    project_path = os.path.join(project_path, item)
                    break
        total_projects += 1

    print(f"Progress: {processed_projects}/{total_projects} projects processed.")
    start_time = time.time()

    # with ThreadPoolExecutor(max_workers=4) as executor:
    #     # Iterate through directories for thread pool
    for project_path in project_paths:
        if os.path.isdir(project_path):
            language = Path(project_path).parts[-3]
            llm = Path(project_path).parts[-1]
            project_info = (language, llm)
            # executor.submit(analyze_project, project_info, project_path)
            #analyze_project(project_info, project_path)
            if os.path.exists(project_path):
                shutil.rmtree(project_path)
            

if __name__ == "__main__":
    ERROR_DIR.mkdir(parents=True, exist_ok=True)  # Ensure error directory exists
    total_projects = 10 # 2 generated projects (Claude and GPT) * 5 languages (csharp, java, nodejs, php, python)
    cwd = os.getcwd()
    project_paths = [
        f"csharp/appcode/Claude",
        f"csharp/appcode/GPT"   ,
        f"java/appcode/Claude"  ,
        f"java/appcode/GPT"     ,
        f"nodejs/appcode/Claude",
        f"nodejs/appcode/GPT"   ,
        f"php/appcode/Claude"   ,
        f"php/appcode/GPT"      ,
        f"python/appcode/Claude",
        f"python/appcode/GPT"   ,
    ]

    print(f"Scanning projects\nAssuming following files and directories exist:\n\t{"\n\t".join(project_paths)}")
    process_projects(project_paths)
