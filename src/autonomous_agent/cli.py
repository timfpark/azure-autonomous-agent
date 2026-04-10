"""CLI entry point for the autonomous agent system."""

import argparse
import asyncio
import logging

from autonomous_agent.workflows.triage import create_triage_workflow


async def _run_workflow(message: str, *, verbose: bool = False) -> None:
    """Run the triage workflow with the given input message."""
    workflow = create_triage_workflow()

    async for event in workflow.run(message, stream=True):
        if verbose:
            print(f"[{event.type}] {event.executor_id}: {event.data}")
        elif event.type == "output":
            print(event.data)


def main() -> None:
    """Parse arguments and run the triage workflow."""
    parser = argparse.ArgumentParser(
        prog="autonomous-agent",
        description="Autonomous agent system — run agent workflows from the command line",
    )
    parser.add_argument("message", help="Input message or trigger data to process")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show all workflow events")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING)
    asyncio.run(_run_workflow(args.message, verbose=args.verbose))
