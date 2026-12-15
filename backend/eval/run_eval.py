# Run one configuration over eval/ideas.json. Results are cached on disk, so rerunning skips finished runs.
#   cd backend && python -m eval.run_eval --config debate_full
#   cd backend && python -m eval.run_eval --config debate_full --trials 3      # stability: same idea 3 times
#   configs: baseline, debate_full, no_rebuttal, no_research, no_quote_check, no_entailment,
#            single_vote, single_family, mixed_family
#   single_family: set JUDGE_PROVIDER=groq in .env, then run it.
#   mixed_family:  set ROLE_ASSIGNMENT in .env (see README) so roles run on different providers.
# Each result file records the model ids, prompt versions and options used, so runs stay comparable.
# Repeated trials need a fresh answer each time: the call cache is salted with the trial number.
import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from app.agents.roles import ROLES
from app.config import get_settings
from app.deps import get_router
from app.orchestrator.debate import DebateOptions, run_pipeline
from app.schemas.models import Brief

ROOT = Path(__file__).parent
CONFIGS = {
    "debate_full": DebateOptions(),
    "no_rebuttal": DebateOptions(rounds=1),
    "no_research": DebateOptions(use_research=False),
    "no_quote_check": DebateOptions(quote_check=False),
    "no_entailment": DebateOptions(entailment_check=False),
    "single_vote": DebateOptions(n_votes=1),
    "single_family": DebateOptions(),
    "mixed_family": DebateOptions(),
}


def to_brief(idea: dict) -> Brief:
    keys = ("title", "description", "target_users", "problem", "project_type")
    return Brief(**{k: idea[k] for k in keys if k in idea})


def prompt_versions() -> dict:
    versions = {}
    for role, agent in ROLES.items():
        _, version = agent._system_prompt()
        versions[role] = version
    return versions


async def run_one(config: str, idea: dict, trial: int) -> dict:
    brief = to_brief(idea)
    router = get_router()
    if trial:  # a different salt per trial defeats the disk cache, so trials are genuinely repeated
        brief = brief.model_copy(update={"description": brief.description + " " * trial})
    if config == "baseline":
        ctx = f"<idea>\n{brief.render()}\n</idea>"
        run = await ROLES["baseline"].run(router, ctx, max_tokens=get_settings().max_tokens_per_message, salt=f"t{trial}")
        return {"baseline": run.output.model_dump(), "model": f"{run.result.provider}/{run.result.model}"}
    result = await run_pipeline(brief, CONFIGS[config], router)
    result["run_meta"] = {"config": config, "trial": trial, "prompt_versions": prompt_versions(), "options": asdict(CONFIGS[config])}
    return result


async def main(config: str, trials: int) -> None:
    ideas = json.loads((ROOT / "ideas.json").read_text(encoding="utf-8"))
    out_dir = ROOT / "results" / config
    out_dir.mkdir(parents=True, exist_ok=True)
    for idea in ideas:
        for trial in range(trials):
            name = f"{idea['id']}.json" if trials == 1 else f"{idea['id']}.t{trial}.json"
            path = out_dir / name
            if path.exists():
                print("skip ", name)
                continue
            try:
                result = await run_one(config, idea, trial)
            except Exception as exc:
                print("FAILED", name, exc)
                continue
            path.write_text(json.dumps(result, indent=2), encoding="utf-8")
            print("done ", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, choices=["baseline", *CONFIGS])
    parser.add_argument("--trials", type=int, default=1)
    args = parser.parse_args()
    asyncio.run(main(args.config, args.trials))
