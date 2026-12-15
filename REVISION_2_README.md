# Revision 2 additions to the README

## New environment variables
OPENAI_API_KEY, ANTHROPIC_API_KEY, MISTRAL_API_KEY, DEEPSEEK_API_KEY, TOGETHER_API_KEY, ROLE_ASSIGNMENT,
ALLOW_USER_KEYS, INVITE_CODE, TRUSTED_PROXY_HOPS, ADMIN_TOKEN, PARALLEL_VOTES, ENTAILMENT_CHECK, SMART_QUERIES.

## Multi-model debates
1. Your own keys: set the keys and ROLE_ASSIGNMENT in backend/.env, set MOCK_MODE=false, run
   `python -m scripts.run_debate "title" "description"` or the eval harness.
2. Visitors' keys: the New idea form has "Use my own models and API keys". Keys travel over HTTPS, live in server
   memory for that one debate, and are never written to the database, the cache or the logs.

## Evaluation: the ablation that matters
    python -m eval.run_eval --config single_family      # JUDGE_PROVIDER=groq
    python -m eval.run_eval --config mixed_family       # ROLE_ASSIGNMENT with three providers
    python -m eval.run_eval --config debate_full --trials 3
    python -m eval.analyze
Report the result whichever way it goes. "Mixed families made no difference" is a finding.

## Honest status line (keep it in the README until true)
Unit tests for the pure logic pass. The first run against real models and the first browser run are still
to be done by you; the Revision 2 checklist says exactly what to check.
