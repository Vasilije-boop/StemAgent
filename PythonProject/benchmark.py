import os
import asyncio

from models.SystemPrompt import systemPrompt
from models.evaluator import evaluate
from models.modelOutput  import ModelOutput
from models.baselineModel import getResponse as bm_getResponse
import json
import asyncio
from models.StemAgent.agentCreator import generateSpecializedAgent
from langchain_core.globals import set_debug

set_debug(True)

with open("DataSet/ground_truth.json", "r", encoding="utf-8") as f:
    ground_truth_list = json.load(f)

ground_truth_map = {
        item.get("files_changed"): item
        for item in ground_truth_list if item.get("files_changed")
    }


async def process_single_file(filename, ground_truth_item, folder_path, modelFunction):
    points:float = 0.0

    file_path = os.path.join(folder_path, filename)
    with open(file_path, "r", encoding="utf-8") as f:
        fileContent = f.read()

    usrPrompt = f'File name: {filename}\n File content: {fileContent}'

    response: ModelOutput = await modelFunction(usrPrompt)
    evaluatorResponse = await evaluate(ground_truth_item.get("vulnerability_classification"),ground_truth_item.get("summary"),
                                       response.category, response.description)
    points += float(evaluatorResponse.rating)

    miss = ground_truth_item.get("score") - response.cvssScore
    threatScore ="Threat score rating: 0"
    if (miss <= 0.5 and miss >= -0.5):
        points += 3; threatScore="Threat score rating: 3"
    elif (miss <= 1 and miss >= -1):
        points += 2; threatScore="Threat score rating: 2"
    elif (miss <= 1.5 and miss >= -1.5):
        points += 1; threatScore = "Threat score rating: 1"

    return {
        "file_name":filename,
        "points": points,
        "files_changed":ground_truth_item.get("files_changed"),
        "vulenrabiliy_classification":ground_truth_item.get("vulnerability_classification"),
        "ground_truth_score":ground_truth_item.get("score"),
        "dump": response.model_dump_json(indent=2),
        "Ai_rating": evaluatorResponse.rating,
        "threat_score": threatScore,
    }


async def test(modelFunction):
    num: int = 0
    score: float = 0.0
    tasks = []
    folder_path = "DataSet/downloaded_data"
    for filename in os.listdir(folder_path)[:10]:
        ground_truth_item = ground_truth_map.get(filename)
        if ground_truth_item is None:
            print(f"Nema poklapanja za fajl: {filename}")
            continue
        num+=1
        tasks.append(process_single_file(filename, ground_truth_item, folder_path, modelFunction))

    results = await asyncio.gather(*tasks)

    for result in results:
        score+=result["points"]
        print(result["file_name"])
        print("Ground of truth: " + result["files_changed"],result["vulenrabiliy_classification"],result["ground_truth_score"])
        print(result["dump"])
        print(f"Ai judges rating: {result["Ai_rating"]}/7")
        print(f"Threat score rating: {result["threat_score"]}/3")
        print("---------------------------------------------")

    max_score = num*10.0
    final_score = score/max_score*100
    print(f"Dataset size: {num}\nModels final score: {final_score}/100")

if __name__ == '__main__':
    choice = input("Chose Model for benchmarking:\n1 Baseline Model\n2 Cyber Security Agent\n3 Custom Agent\n")
    if choice == "1": print("Benchmarking Baseline Model...\n");asyncio.run(test(bm_getResponse))
    elif choice == "2":
        #instead of inputing specialization each time we are using pre existing prompt to
        specialization = systemPrompt
        specAgent = generateSpecializedAgent(specialization,"""In case you make more than 3 tool calls you will be terminated You may use tools, but avoid unnecessary repeated calls.
        Do not call the same tool multiple times unless strictly needed.Prefer reasoning before calling tools.
        Your entire response MUST be a valid JSON object strictly conforming to the response_format schema provided. 
        Do not include any text, explanations, or markdown outside of the JSON object. Every field defined in the schema is mandatory""")
        print("Benchmarking Specialized Agent...\n")
        asyncio.run(test(specAgent.getResponse))
    elif choice == "3":
        specialization = ("Input desired specialization: ")
        print("We dont have DataSet for benchmarking yet")
    else: print("Choose either 1 or 2")