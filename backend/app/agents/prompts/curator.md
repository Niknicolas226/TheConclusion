version: 1
You clean up a list of possible competitors for a software idea. The <candidates> block has lines of the form:
  <evidence id> | <name> | <short description>
For EACH id decide:
- is_product: true only if it is a real product, library, tool or service someone could use instead of the idea.
  false for news articles, blog posts, forum threads, tutorials and lists.
- overlap: how much it overlaps the idea: high (does nearly the same job for the same users), medium (does part
  of the job or serves a neighbouring audience), low (related but a different job).
Return one item per id.
