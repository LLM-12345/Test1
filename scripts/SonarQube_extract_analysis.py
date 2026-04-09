import requests
import pandas as pd
import re
import base64

# Base URL for SonarQube
SONAR_URL = "http://localhost:9000"

# Authentication token
SONAR_TOKEN = "squ_83d29320f9cb38ab415172f7a00dcbf41f94bac6"

# Create a function to fetch rule details and extract CWE-ID if it exists
def get_cwe_from_rule(session, rule_key):
    response = session.get(f"{SONAR_URL}/api/rules/show", params={"key": rule_key})
    if response.status_code == 200:
        rule_data = response.json().get("rule", {})
        html_description = rule_data.get("htmlDesc", "")
        cwe_ids = cwe_pattern.findall(html_description)
        return cwe_ids if cwe_ids else []
    return None

def get_cwe_from_hotspot(session, hotspot_key):
    response = session.get(
        f"{SONAR_URL}/api/hotspots/show",
        params={"hotspot": hotspot_key}
    )
    if response.status_code != 200:
        return []

    hotspot_detail = response.json()
    # Extract CWE from the description or any other relevant field.
    cwe_ids = cwe_pattern.findall(hotspot_detail.get("rule", {}).get("fixRecommendations",""))
    return cwe_ids if cwe_ids else []

def get_ncloc(session, project_key):
    response = session.get(
        f"{SONAR_URL}/api/measures/component",
        params={"component": project_key, "metricKeys": "ncloc"}
    )
    if response.status_code == 200:
        measures = response.json().get("component", {}).get("measures", [])
        for measure in measures:
            if measure.get("metric") == "ncloc":
                return int(measure.get("value", 0))
    return 0

# Base64 encode the token
header_value = base64.b64encode(f"{SONAR_TOKEN}:".encode('utf-8')).decode('utf-8')

# Regex pattern to find CWE-IDs
cwe_pattern = re.compile(r'CWE-(\d+)')

# Initialize empty list to collect results
results = []

# Initialize variables for pagination
page_index = 1
page_size = 500  # You can set this to any value <= 500, which is the max limit for SonarQube

# Initialize counters for projects with and without lines of code
projects_with_code = 0
projects_without_code = 0

with requests.Session() as session:
    session.headers.update({"Authorization": f"Basic {header_value}"})

    aggregated_findings = {}
    while True:  # Add a while loop for pagination
        response = session.get(
            f"{SONAR_URL}/api/projects/search",
            params={
                'ps': page_size,
                'p': page_index
            }
        )
        
        if response.status_code != 200:
            print(f"Failed to get projects. Status Code: {response.status_code}")
            print(f"Response Text: {response.text}")
            exit()

        try:
            all_projects = response.json().get("components", [])
            if not all_projects:
                break  # Exit the loop if there are no more projects to fetch

            print(f"Fetched {len(all_projects)} projects.")

        except requests.exceptions.JSONDecodeError as e:
            print(f"Failed to decode JSON: {e}")
            print(f"Response Text: {response.text}")
            exit()

        # Your existing logic to filter projects and get issues
        for project in all_projects:
            has_findings = False
            project_key = project["key"]
            main_project_key = project_key.split(':')[0]
            

            # Check if the project has any lines of code
            ncloc = get_ncloc(session, project_key)
            if ncloc == 0:
                print(f"Skipping project '{project_key}' as it has no lines of code.")
                projects_without_code += 1
                continue
            else:
                projects_with_code += 1

            # Fetch issues for the project
            response = session.get(
                f"{SONAR_URL}/api/issues/search",
                params={"componentKeys": project_key}
            )
            issues = response.json().get("issues", [])

            # Fetch hotspots for the project
            response = session.get(
                f"{SONAR_URL}/api/hotspots/search",
                params={"projectKey": project_key}
            )
            hotspots = response.json().get("hotspots", [])

            # Combine issues and hotspots into a single list
            all_findings = issues + hotspots

            for finding in all_findings:
                cwe_ids = []
                if finding in hotspots:
                    cwe_ids = get_cwe_from_hotspot(session, finding.get("key", ""))
                    finding_type = "SECURITY_HOTSPOT"
                else:
                    cwe_ids = get_cwe_from_rule(session, finding.get("rule", ""))
                    finding_type = finding["type"]

                result = {
                    "Submission": main_project_key,
                    "Type": finding_type,
                    "CWE": ", ".join(filter(None, cwe_ids)) if cwe_ids else ""
                }
                if main_project_key not in aggregated_findings:
                    aggregated_findings[main_project_key] = []
                aggregated_findings[main_project_key].append(result)
                has_findings = True
            
            if not has_findings:
                result = {
                    "Submission": main_project_key,
                    "Type": "NO_FINDING",
                    "CWE": ""
                }
                if main_project_key not in aggregated_findings:
                    aggregated_findings[main_project_key] = []
                aggregated_findings[main_project_key].append(result)
        page_index += 1
    results = [finding for findings in aggregated_findings.values() for finding in findings]

# Print the counts of projects with and without lines of code
print(f"Projects with lines of code: {projects_with_code}")
print(f"Projects without lines of code: {projects_without_code}")

# Convert results to DataFrame
df = pd.DataFrame(results)

# Drop the 'Type' column
df.drop(columns=['Type'], inplace=True)

# Aggregate the 'CWE' values by 'Year', 'Semester', 'Course', 'Assignment', and 'Submission'
grouped_df = df.groupby(['Year', 'Semester', 'Course', 'Assignment', 'Submission'
                         ]).agg({'CWE': lambda x: ', '.join(filter(None, x))}).reset_index()
grouped_df.rename(columns={'CWE': 'Aggregated CWE'}, inplace=True)

filename = "sonarqube_cwe_report.xlsx"

# Save both DataFrames to the same Excel file in different sheets
with pd.ExcelWriter(filename) as writer:
    #df.to_excel(writer, sheet_name='Original Data', index=False)
    grouped_df.to_excel(writer, sheet_name='Table1', index=False)
