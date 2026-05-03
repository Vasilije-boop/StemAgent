from .SystemPrompt import systemPrompt
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from .modelOutput import ModelOutput

load_dotenv()
model = ChatOpenAI(
    model = "gpt-5",
    temperature = 0.0,
    max_tokens=16000,
)
model = model.with_structured_output(ModelOutput)

async def getResponse(usrPrompt):
    return await model.ainvoke([
        ("system", systemPrompt),
        ("human", usrPrompt),
    ])