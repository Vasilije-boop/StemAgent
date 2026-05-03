from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

class EvaluatorOutput(BaseModel):
    """
    Output of the evaluator that should help in benchmarking the quality of cyber security agent
    """
    rating: float = Field(description="Decimal number representing the similarity between truth and model outup", ge=0.0,le=7.0)

load_dotenv()
evaluator = ChatOpenAI(
    model="gpt-5-nano",
    temperature=0.0,
    max_tokens=8192,
)
evaluator = evaluator.with_structured_output(EvaluatorOutput)

async def evaluate(truthCategory:str,truthDescription:str, outputCategory:str,outputDescription:str):
    evaluation_prompt = f"""
            You are an expert evaluator. Your task is to compare two categorizations of the vulnerability
            and compere how similar they are as well as compare their descriptions. 

            Text 1.1 (Ground Truth Categorization): {truthCategory}
            Text 2.1 (Model Answer Categorization): {outputCategory}
            
            Text 1.2 (Ground Truth Description): {truthDescription}
            Text 2.2 (Model Answer Description): {outputDescription}

            Answer with a decimal number between 0 and 7 
            This answer should represent how close Model Answer is to the Ground Truth
            7 being they are same just differently written
            0 being there is no corelation between the two
            
            If the catrgory that you've got from Ground Truth Categorization is 'nan' give points only
            on how similar descriptions are. If category from Ground Truth Categorization is anything else
            your final rate should be raing on complete Model output (category and description)
            
            When rating description focus on the story these descriptions are telling not the similarity in words used.
            For example these two: "This is sql injection" and "This is xss" shold get no point while "This is sql injection"
            and "Its sqlin" should get almost max points
            """
    return await evaluator.ainvoke([
        ("system", """You are a strict evaluator of a cyber security agent. 
        Your answer should contain only a decimal number between 0 and 7"""),
        ("human", evaluation_prompt)
    ])