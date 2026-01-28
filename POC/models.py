from pydantic import BaseModel, Field
from typing import List


# ---------- LISTING PAGE MODEL ----------

class OpportunityLinks(BaseModel):
    opportunityLinks: List[str] = Field(
        description="List of opportunity detail page URLs"
    )
    nextPageLink: str = Field(
        description="Pagination link to the next listing page"
    )


# ---------- DETAIL PAGE MODEL ----------

class Opportunity(BaseModel):
    unique_id: str = Field(..., description="Unique identifier for the opportunity")
    title: str = Field(..., description="Title of the opportunity")
    agency: str = Field(..., description="Agency offering the opportunity")
    description: str = Field(..., description="Detailed description")
    openDate: str = Field(..., description="Opening date")
    deadline: str = Field(..., description="Submission deadline")
    bidType: str = Field(..., description="Type of bid (RFP, RFQ, etc.)")
    contact_info: str = Field(..., description="Contact information")
    url: str = Field(..., description="Opportunity page URL")
    additional_info: str = Field(..., description="Any extra information")
