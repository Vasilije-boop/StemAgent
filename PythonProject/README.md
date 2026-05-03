# Stem Agent

> *A stem cell doesn't know what it will become — it reads its environment and transforms. What if AI agents worked the same way?*

A agent creator - specialized agent combination used for generating
new prompts and tools and later on impementing them to achive the goal


---

### Key Components

| Component             | Role                                                                                                   |
|-----------------------|--------------------------------------------------------------------------------------------------------|
| **Architect Agent**   | Analyzes the user input, creates tools and generates system prompt for specialized agent               |
| **Specialized Agent** | Gains context based on generated prompt. Uses tools to solve complex problems he was built for         |
| **Evaluator**         | Recives ground truth and specialized agents output. Comparing these two he provides the rate of sucess |

---

## Concept

Idea is to have one agent to create tools and systempromt, other to 
implement them and third to evaluate thus creating a loop

This creates enviroment in wich the system can be running untill it 
perfects itself - Idea is to run benchmarks on each time on new model
until new models scores at least x% better score than previous best.
After that, new model should be tested N more times in case great score
was result of luck. Finally human user would decide if he wants to save 
model or not - once saved it becomes the standard that new model should
surpass.
---

## How It Works

### Phase 1 — Domain Analysis (Architect)

- The architect agent receives a prompt describing the desired agent 
- Identifies what tools are needed for given specialization
- Generates tools and system prompt for specialized agent
- Checks if his tools are compilable and if not deletes them

### Phase 2 — Problem Solving 

Given the blueprint and the tools:
- Agent is able to achieve better performance than baseline model
- Due to paralelization the system can run faster through big amounts of files
- Given that model is not permanent alowes for natural evolvment

### Phase 3 — Benchmarking

Benchmark for Cyber Security Agent is design as following
- Each file can earn a model up to 10 points
- Evaluator gives maximum of 7/10 point based on how well
    the model has classified and described the vulnerability in his response
- Rest of the points (3/10) are given bsed on models output 
  regarding the threat score - closer to ground truth - more points for model
- In the end the avrage score is calculated using following formula:
  scoredPoints/maxPoints * 100

### Phase 4 - Loop (future implementation)
- Greatest final score is stored localy.
- In case that the new final score is at least x% higher than the previous 
  model is going to be benchmarked N more times
- If the model shows continuity in his performances human user can decide to 
  save him therefore becoming the new greatest final score holder

---

## Setup

### Prerequisites

- Python 3.11+
- An OpenAI API key
- `pip` or `uv`

### Installation

```bash
git clone theUrl
cd StemAgent


# Install dependencies
pip install langchain, langchain_openai

# Configure environment variables
cp .env.example .env
# Edit .env and add your API key:
# OPENAI_API_KEY=sk-...
```
---

### Approach

Performance is measured **before and after** specialization on a task-specific benchmark:

Base Model - scored around 13/100 on avrage

Specialized Model V1 - scored around 19/100 on avrage

Specialized Model V2 - N/A

*Note:  Specialized Model is what is currently shown in files. It was created
in order to further better the improvment possibilities of V1 model. Model V1 didn't
use tools as much as expected and its improvment is mainly because of Creators ability
to generate great system prompts.
Unfortuantely due to lack of time for fine tuning and 
AI generative errors Specialized Model V2 is not very stable.
Main satbacks 
1) Models calling tools way over limit 
2) Agent Creator generating tools that cause exceptions or errors
3) Specialized Model not alligning output with given calss of ModelOutput


---

## Experiments & Findings

> *This section documents what happened during development — especially what failed.*

### What Worked

- The Architect agent reliably produces system prompts that have produced better outputs
- Tool generation via structured prompting and checks produces functional Python code in most cases
- Switching to better model (gpt-5-nano to gpt-4o or gpt-5) lowers the error rate of the output
- Safeguards are keeping all the Ai generated files inside of agent_workspace
- Evaluator even though very strict, does great job at evaluating the responses

### What Surprised Me

- The Agents denial to stop using tools even after telling him to stop multiple times  
- Evaluation being very tricky. Creating a good way of benchmarking models was one of the
  greatest challanges. Having a model that outputs right categories but not exaclty how 
  it was expected should still bring him points, but making a system that rewards even when 
  structure is not what was expected is a challange.
- Challange of finding usable data set. One of the main challanges when begining with this project
  was finding a big data set that is structured in a way so it can be used for benchmarking (having
  classified threats, threat score, description...)
- Lack of CWE & CVE ID classification scripts online. I hoped to ask models to classify vulnerabilities
    into one of few suggested classes (DoS, SQLINJECTION... , Safe) and than comper thei classification with
    the CVE/CWE ID by using a function that would turn CVE/CWE ID into a category. This impementation would
    remove the need for AI evaluator. Unfortuantely there isnt a systemic way to categorize CWE/CVE ID's so
   I opted to implement AI as part of benchmark.

### What Failed

- Middleware designed to remove tools once agent goes over the limit. Main functionality worked as intended - tools were removed
  however this didnt stop agent from trying to call them somehow.
- The idea of systemic benchmarking. While my inital idea was to not rely on another model to evaluates the output of the models
,I couldnt find a way to do that properly. One option was to remove description from being evaluated but I considered this to be the core part of
 analysis - I couldnt think of a way to compare two descripions without using the AI. One idea was to do it based on wordes used in descripions but
that isnt as presice. I did however keep this systemic way of benchmarking when it came to security threat score in wich I was giving point based on how
close the model came to ground truth
-  Allowing Creator Agent to delete only certain tools between two itterations and keep the rest. Idea was to give my Creator agent data
on how much was certain tool called upon during the successful benchmarkings thus giving him idea on wich files he could get rid of and wich
he should keep in order to create best possible Cyber Security Agent. This failed due to Creator rarely deleting anything
wich led to having too many tools. Becouse of this new idea was implemented - to have creator create new set of tools each time.


### What I'd Do With More Time

- **Stabilize the Version 2**: with more time I'm sure that newer version would be much more stable and produce better outputs.
I would acieve this by solving previously mentioned problems with version2.
- **Finish the loop**: add a simple while loop inside of benchmark that would run either untill x% impovment is met or until
Y amount of iterations have gone by. In case the improvement was achieved it would run benchmark few more times to check if the output
is constantly coming out with this better final grade
- **Save model option**:  tools and prompt are currently being stored inside of agent_workspace - a directory that is constantly being deleted
and generated over. This option would come up after the successful loop (the loop that have created a better model). If user chose to save the model
its tools and prompt could've been saved elsewhere so they are ready to be used again when needed



*Built as a submission for the JetBrains Stem Agent challenge.*