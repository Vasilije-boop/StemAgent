from pydantic import BaseModel, Field
from RiskCategory import RiskCategory

class ModelOutput(BaseModel):
    """
    Output of the model used during risk categorization.
    """
    cvssScore: float = Field(description="Decimal number of the CVSS score spaning from 0 to 10",ge=0.0,le=10.0)
    category: RiskCategory = Field(description="Category of the risk")
    description: str = Field(description="Description of the risk")