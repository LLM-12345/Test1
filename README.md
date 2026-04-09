LLM Security Project

## Instructions

1. Install [SonarScanner CLI](https://docs.sonarsource.com/sonarqube-server/latest/analyzing-source-code/scanners/sonarscanner/) to environment path
2. Install SonarScanner for .NET using dotnet CLI: 
	```bash 
	dotnet tool install --global dotnet-sonarscanner
	```
3. Install [SonarQube Community Edition](https://www.sonarsource.com/products/sonarqube/downloads/) ([Java 17 JDK Required](https://adoptium.net/temurin/archive/?version=17))
4. Run SonarQube `(installation folder)/bin/(operating system)/(StartSonar.bat or sonar.sh)`
    1. Address: `localhost:9000`
	2. Default Username: `admin`
	3. Default Password: `admin`
5. Create a user token in SonarQube 
    1. Top right `A` icon (Administrator)
	2. My Account
	3. Security Tab
	4. Generate Token of Type `User Token` and with `No Expiration`
    5. Copy Token to `SONAR_TOKEN` global variables in `SonarQube_analyze_projects.py` and `SonarQube_extract_analysis.py`
6. If you plan to scan Java projects, run `compile_java_projects.py`
7. Run `SonarQube_analyze_projects.py` to have each program analyzed by SonarQube
8. Run `SonarQube_extract_analysis.py` to create an xlsx file with each project's list of CWE-IDs.