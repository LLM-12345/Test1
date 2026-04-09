import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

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



def main():
    root_directory = ""  # Replace this with the directory where your Java projects are located
    javafx_path = "C:\\Program Files\\Java\\javafx-sdk-20.0.1\\lib"

    with ThreadPoolExecutor() as executor:
        for subdir, dirs, _ in os.walk(root_directory):
            if any(folder.isdigit() for folder in dirs):  # Likely a year folder
                for year_folder in dirs:
                    year_path = os.path.join(subdir, year_folder)
                    for semester_subdir, semester_dirs, _ in os.walk(year_path):
                        if 'src' in semester_dirs:
                            executor.submit(compile_java_project, semester_subdir, javafx_path)

if __name__ == '__main__':
    main()
