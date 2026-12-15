# Week 1 entry point: run the whole debate from the terminal, no server, no database.
#   cd backend && python -m scripts.run_debate "Idea title" "Describe the idea in a few sentences."
# To use different providers per role from the terminal, set ROLE_ASSIGNMENT in .env (see README).
import asyncio
import json
import sys

from app.deps import get_router
from app.orchestrator.debate import DebateOptions, run_pipeline
from app.reports.markdown import to_markdown
from app.schemas.models import Brief


async def main(title: str, description: str) -> None:
    brief = Brief(title=title, description=description)

    async def on_message(role: str, round_no: int, run) -> None:
        print(f"\n=== {role.upper()} (round {round_no}) [{run.result.provider}/{run.result.model}] ===")
        print(run.output.model_dump_json(indent=2))

    report = await run_pipeline(brief, DebateOptions(rounds=2), get_router(), on_message=on_message)
    print("\n=== VERDICT ===")
    print(json.dumps(report["verdict"], indent=2))
    print("\n" + to_markdown(report))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit('usage: python -m scripts.run_debate "title" "description"')
    asyncio.run(main(sys.argv[1], sys.argv[2]))
