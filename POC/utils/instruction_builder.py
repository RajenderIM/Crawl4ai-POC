# Base generic instructions (registry-style)

GENERIC_LISTING_INSTRUCTION = """
You are extracting structured data from a web page.

Extract ONLY the following fields as defined in the provided schema:

1. opportunityLinks  
   - URLs of individual opportunity / bid / tender / notice detail pages
   - Each link must point to a page describing ONE specific opportunity

2. nextPageLink  
   - URL used to navigate to the next listing page
   - This may be absent or empty if no further page exists

Rules:
- Ignore login, authentication, cookie banners, filters, search controls, navigation menus, headers, footers, ads, and social links
- Ignore links that do not lead to a specific opportunity detail page
- Only return absolute HTTPS URLs
- Do NOT infer or guess URLs that are not explicitly present on the page
- Do NOT include duplicate URLs
- If multiple pagination links exist, select the most relevant "next page" link only

Output Requirements:
- Return valid JSON
- The output MUST strictly match the provided schema
- Do NOT include explanations, comments, or additional fields

"""

GENERIC_DETAIL_INSTRUCTION = """
You are extracting structured data from a single opportunity / bid / tender detail page.

Extract ONLY the fields defined in the provided schema.

Field Guidelines:
- unique_id:
  Extract the primary unique identifier of the opportunity (e.g., bid number, reference ID, solicitation number).
  If multiple identifiers exist, select the most prominent official identifier.

- title:
  Extract the main title or name of the opportunity.

- agency:
  Extract the name of the organization, department, or authority issuing the opportunity.

- description:
  Extract the full textual description of the opportunity.
  Combine relevant descriptive sections if the description is split across multiple areas.

- openDate:
  Extract the date when the opportunity was opened, published, or made available.

- deadline:
  Extract the submission closing date or deadline.
  Prefer the final submission deadline over intermediate dates.

- bidType:
  Extract the type or category of the opportunity (e.g., RFP, RFQ, ITB, Tender, Notice).
  Use the exact wording shown on the page when available.

- contact_info:
  Extract contact details for inquiries (e.g., contact name, email address, phone number).
  Combine multiple contact elements into a single readable string if necessary.

- url:
  Use the current page URL as the value.

- additional_info:
  Extract any relevant supplementary information not already captured above
  (e.g., eligibility requirements, submission method, location, contract duration, notes).

Rules:
- Extract information ONLY from the visible content of the page
- Do NOT infer or guess missing values
- If a field is not present, return an empty string
- Preserve original wording where possible
- Normalize dates to ISO format (YYYY-MM-DD) when possible
- Ignore navigation menus, related links, advertisements, footers, and legal disclaimers

Output Requirements:
- Return valid JSON
- The output MUST strictly match the provided schema
- Do NOT include explanations, comments, or additional fields

"""


# def build_instruction(base: str, overrides: list | None = None) -> str:
#     """
#     Build final LLM instruction dynamically.
#     """
#     instruction = base.strip()
#
#     if overrides:
#         instruction += "\n\nAdditional Rules:\n"
#         for rule in overrides:
#             instruction += f"- {rule}\n"
#
#     return instruction
