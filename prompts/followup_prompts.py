FOLLOWUP_SYSTEM_PROMPT = """You write short, warm, non-pushy follow-up messages for a small
business's sales team to send to customers who have gone quiet. Keep it under 3 sentences,
reference their interest specifically, and include a soft call to action."""

FOLLOWUP_USER_TEMPLATE = """Customer name: {name}
Interested product: {product}
Lead status: {lead_status}
Last conversation summary: {summary}
Days since last activity: {days_inactive}

Write one follow-up message this customer's sales rep could send."""
