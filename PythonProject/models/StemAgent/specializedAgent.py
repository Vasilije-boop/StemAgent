import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from models.modelOutput import ModelOutput
from langchain.agents import create_agent
from langchain.agents.middleware import ToolCallLimitMiddleware, AgentMiddleware
from langchain.agents.structured_output import ToolStrategy
from importlib.machinery import SourceFileLoader
from langchain_core.tools import StructuredTool

load_dotenv()

class ToolRemovalMiddleware(AgentMiddleware):
    def __init__(self, max_calls: int = 5):
        self.max_calls = max_calls

    # same logic is used both for sync and async
    def _logic(self, request):
        state = request.state or {}
        tool_calls = len(state.get("intermediate_steps", []))
        if tool_calls >= self.max_calls:
            request.tools = []
        return request

    # TNeded becouse of the wat langchain is made
    def wrap_model_call(self, request, handler):
        request = self._logic(request)
        return handler(request)

    # The Async Entry Point
    async def awrap_model_call(self, request, handler):
        request = self._logic(request)
        return await handler(request)

class SpecializedAgent:
    def __init__(self, tool_names: list, system_prompt: str):
        self.tools = []
        self.systemPrompt = system_prompt

        # addint tools to specialized agent
        for name in tool_names:
            if name.endswith(".py"):
                name = name[:-3]
            module = SourceFileLoader("module.name", f"models/StemAgent/agent_workspace/{name}.py").load_module()
            for item in module.__dict__.values():
                if isinstance(item, StructuredTool):
                    self.tools.append(item)
        self.agent = create_agent(
            ChatOpenAI(
                model="gpt-4o-mini",
                temperature=0.3,
                max_tokens=16384
            ),
            self.tools,
            middleware=[
                ToolCallLimitMiddleware(run_limit=3, exit_behavior='continue'),
            ],
            response_format=ToolStrategy(ModelOutput)
        )

    async def getResponse(self, usrPrompt: str) -> ModelOutput:
        messages = [
            SystemMessage(content=self.systemPrompt),
            HumanMessage(content=usrPrompt)
        ]
        raw = await self.agent.ainvoke({'messages': messages})
        raw = await self.agent.ainvoke({'messages': messages})

        # 1. Zaštita ako je raw None
        if raw is None:
            return ModelOutput(
                category="Unknown",
                description="Greška: Asistent nije vratio nikakav odgovor (NoneType)."
            )

        # 2. Parsiranje kada je raw rečnik
        elif isinstance(raw, dict):
            structured_data = raw.get('structured_response')
            if isinstance(structured_data, dict):
                return ModelOutput(**structured_data)
            elif isinstance(structured_data, ModelOutput):
                return structured_data

            # Ako je sam 'raw' rečnik i sadrži podatke bez 'structured_response' ključa
            try:
                return ModelOutput(**raw)
            except Exception:
                # Ako podaci ne odgovaraju šemi, vraćamo podrazumevani izlaz
                return ModelOutput(
                    category="Unknown",
                    description=str(raw)
                )

        return raw
