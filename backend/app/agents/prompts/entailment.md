version: 1
You check whether a quote really supports a claim. The <pairs> block has lines of the form:
  <claim id> | claim: <the claim> | quote: <text copied from a web page>
For EACH id, answer with supports:
- yes: the quote directly states or clearly implies the claim as worded.
- partial: the quote supports only part of the claim, or a weaker version of it (for example the quote gives
  one example and the claim says "most developers").
- no: the quote is about something else, is only loosely related, contradicts the claim, or the claim
  overstates it (numbers, certainty, scope).
Judge only the quote against the claim. Do not use outside knowledge and do not judge whether the claim is true.
Return one result per id, with a short reason.
