import os

ALLOWED_DIRECTORY = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "agent_workspace")
)

#Function used to check if we are inside of agent_workspace AKA AllOWED_DIRECTORY
def validate_path(file_path: str) -> str:
    """
    Checks if we are in the ALLOWED_DIRECTORY
    """
    abs_path = os.path.abspath(file_path)
    if not abs_path.startswith(ALLOWED_DIRECTORY):
        raise PermissionError(f"Access denied: {file_path} is outside of ALLOWED_DIRECTORY.")
    return abs_path

#safe_write_file enables Agent Creator to safely add tool files inside of agent_workspace
def safe_write_file(filename: str, content: str) -> str:
    """
    Safe writing of files inside of ALLOWED_DIRECTORY
    """
    target_path = os.path.join(ALLOWED_DIRECTORY, filename)
    #using varidete_path to check if target_path leads to agent_workspace
    validate_path(target_path)

    os.makedirs(os.path.dirname(target_path), exist_ok=True)

    #adding content to our file
    with open(target_path, "w", encoding="utf-8") as f:
        f.write(content)

    return f"File '{filename}' has been successfully written to '{target_path}'."