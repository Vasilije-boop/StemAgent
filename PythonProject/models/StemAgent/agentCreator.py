"""
This model is used to create tools and system prompt for another AI Agent that should be specialized in
specialization given through users prompt
"""
import glob
import os
import json
import subprocess
from typing import List

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from models.StemAgent.safeguards import safe_write_file, ALLOWED_DIRECTORY
from models.StemAgent.specializedAgent import SpecializedAgent
import subprocess
import sys

load_dotenv()

def install(package):
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

#class used to define Tool Files - we are using it so that agnetCreator knows how to output his tools
class ToolFile(BaseModel):
    toolName: str = Field(description="Name of the tool")
    toolDescription: str = Field(description="Description of the tool")
    toolContent: str = Field(description="Code behind the tool")
    dependency_list: list[str] = Field(description="List of valid python dependencies used during tool execution. Only write newly introduced dependencies. Do not add langchain (or any langchain related libraries) as a dependency. Make sure that they are in formatted so that they can be passed to pip install directly")

#this is full output of agentCreator - it containt the list of ToolFiles and system_prompt that will be used by
#specialized agent
class AgentCreationPlan(BaseModel):
    ToolFiles: List[ToolFile] = Field(description="Should contain a list of tools created by ai, it includes fields such as toolName, toolDescription and toolContent")
    system_prompt: str = Field(..., description="Specialied system prompt for new agent")

toolGenerator = ChatOpenAI(
    model="gpt-5",
    temperature=0.3,
    max_tokens=18000,
)
toolGenerator = toolGenerator.with_structured_output(AgentCreationPlan)

# saving system promp and tool names so that if user decides to save the agent
# ha can lookup needed information in newAgentTemplate - in futre this should not require user to do anything manualy
def save_agent_template(tool_names: List[str], system_prompt: str):
    """Saves or overwrittes newAgentTemplate.txt file inside of the workspace"""
    template_path = os.path.join(ALLOWED_DIRECTORY, "newAgentTemplate.txt")

    template_data = {
        "toolsList": tool_names,
        "systemPrompt": system_prompt
    }

    with open(template_path, "w", encoding="utf-8") as f:
        # Saving readable json format
        json.dump(template_data, f, indent=4, ensure_ascii=False)

    print(f"-> File 'newAgentTemplate.txt' has been created successfully.")

#Returns specialized Agent
def generateSpecializedAgent(specialization: str, mustInclude:str):
    #each time we are creating completely new set of tools because agent creator rarely decides to delete some
    #tools on its own therefore in few iterations we can endup with too many tools
    #in future there should be feature that allows user to save certain tools and system prompt if they are doing
    #good on benchmark
    print("Removing old tools..")
    files = glob.glob(os.path.join(ALLOWED_DIRECTORY, '*'))

    for f in files:
        if os.path.isfile(f):  # Chekcing if it is file so that we dont delete a folder
            try:
                os.remove(f)
                print(f"Deleted file: {f}")
            except OSError as e:
                print(f"Error during the delition of the file {f}: {e}")
    print("Generating tools and system prompts...")

    #calling the get_tools_and_prompt func that will give us AgentCreationPlan object
    response = get_tools_and_prompt(specialization, mustInclude)
    for tf in response.ToolFiles:
        for dep in tf.dependency_list:
            try:
                install(dep)
            except Exception as e:
                print("There was an error installing a dependency!!!")
    print(f"Generated system prompt:\n{response.system_prompt}")

    # creating all the generated tools inside of agent_workspace
    print("Saving tools")
    tool_names_list = []
    for tool in response.ToolFiles:
        file_name = tool.toolName if tool.toolName.endswith(".py") else f"{tool.toolName}.py"
        create_agent_tool(file_name, tool.toolContent)
        tool_names_list.append(file_name)

    # if some of generated tools are not working we are deleteing them
    print("Checking if tools are working...")
    for tool in response.ToolFiles:
        if (check_tool_compilation(tool.toolName) == False):print(delete_agent_tool(tool.toolName))

    # creating and returning the instance of specialized agent
    current_tools = [f for f in os.listdir(ALLOWED_DIRECTORY)]
    save_agent_template(tool_names=current_tools, system_prompt=response.system_prompt)
    specializedAgent = SpecializedAgent(tool_names_list, response.system_prompt)

    print("Specialized agent generated!")
    return specializedAgent

def get_tools_and_prompt(specialization: str, mustInclude:str) -> AgentCreationPlan:
    """
    Analyzes the problem and creates tools and system propt for new specialized agent
    """
    prompt = f"""
    Task: you have specialization. Your task is to create all the tools that you think
    will be usefull for agent that should be specialized in that specialization feild.
    You are building this tools for another Ai Agent.
    
    Specialization: {specialization}

    Your task is to:
    1. Generate a names for tools that are logical (e.g. wikiSearchTool.py for tool that is used to search Wikipedia).
    2. Generate code for those tools - (you can also just add alredy existing tools form known sources)
    3. Write a system promp for Specialized Agent.
    
    Your tool file should have block looking like this:
        from langchain.tools import tool
        ...
        @tool
        def name_of_tool():
        'Description of the tool as docstring'
            ...
            
    When creating a tool make sure to have try caths block so even if you have problematic code it can still
    be safe
    
    You are not limited to creating only one tool but you cant have more than 5 tools.
    Do import the name Tool, but only tool (just lowercase!).
    
    When producing the new system prompt, orient your output exclusively on the users input. Disregard any tool-related
    guidance when generating the new system prompt.
    
    Make sure that your system prompt for the agent includes following:
     "{mustInclude}"
    """

    response: AgentCreationPlan = toolGenerator.invoke([
        ("system",
         """You are agent architect. Your task is to generate tools and system prompts for solving the Ai Agent that needs to be
         specilized in the feild of given specialization"""),
        ("human", prompt),
    ])
    return response

#Function that should prevent AI form using tools that cant be compiled
def check_tool_compilation(tool_name: str) -> bool:
    """Cheks the syntax of file without compiling it"""
    try:
        target_path = os.path.join(ALLOWED_DIRECTORY, tool_name)
        result = subprocess.run(
            ["python", "-m", "py_compile", target_path],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"Fajl {target_path} je ispravan.")
            return True
        else:
            print(f"Greška u fajlu:\n{result.stderr}")
            return False
    except Exception as e:
        print(f"Sistemska greška: {e}")
        return False

#using the tool_name and tool_content this function creates files inside of agent_workspace
# that will later on be used by specialized agent
def create_agent_tool(tool_name: str, tool_content: str) -> str:
    """
    Use safeguard to create a new tool which will be usefull in solving the problem.
    """
    try:
        return safe_write_file(tool_name, tool_content)
    except Exception as e:
        return f"Error during creation of a tool: {str(e)}"

#Function that is to be called on any file that doesnt pass the check_tool_compilation
def delete_agent_tool(tool_name: str) -> str:
    """
    Safelt delets a tool from workspace
    """
    try:
        # Making sure we have .py extenstion
        if not tool_name.endswith(".py"):
            tool_name += ".py"

        target_path = os.path.join(ALLOWED_DIRECTORY, tool_name)

        # Checking if file is inside of workspace
        if os.path.exists(target_path) and target_path.startswith(ALLOWED_DIRECTORY):
            os.remove(target_path)
            return f"File '{tool_name}' has been deleted successfully"
        return f"File '{tool_name}' does not exist or is protected"
    except Exception as e:
        return f"Error during deleteing tool {tool_name}: {str(e)}"