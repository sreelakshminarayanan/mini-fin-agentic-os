#!/usr/bin/env python
import json
import sys
import warnings

from datetime import datetime

from finos.crew import Finos

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


def run():
    """Run the YAML-configured crew."""
    inputs = {
        "topic": "US business news",
        "current_year": str(datetime.now().year),
    }

    try:
        result = Finos().crew().kickoff(inputs=inputs)
        print(_pretty_format_result(result))
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")


def train():
    """Train the crew for a given number of iterations."""
    inputs = {
        "topic": "US business news",
        "current_year": str(datetime.now().year),
    }
    try:
        Finos().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")


def replay():
    """Replay the crew execution from a specific task."""
    try:
        Finos().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")


def test():
    """Test the crew execution and return the results."""
    inputs = {
        "topic": "US business news",
        "current_year": str(datetime.now().year),
    }

    try:
        Finos().crew().test(
            n_iterations=int(sys.argv[1]),
            eval_llm=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")


def run_with_trigger():
    """Run the crew with trigger payload."""
    import json

    if len(sys.argv) < 2:
        raise Exception("No trigger payload provided. Please provide JSON payload as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError:
        raise Exception("Invalid JSON payload provided as argument")

    inputs = {
        "crewai_trigger_payload": trigger_payload,
        "topic": "US business news",
        "current_year": str(datetime.now().year),
    }

    try:
        result = Finos().crew().kickoff(inputs=inputs)
        print(_pretty_format_result(result))
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew with trigger: {e}")


def _pretty_format_result(result) -> str:
    """Render CrewAI output in a readable JSON-first format."""
    if hasattr(result, "pydantic") and result.pydantic is not None:
        return json.dumps(result.pydantic.model_dump(by_alias=True), indent=2)

    if hasattr(result, "json_dict") and result.json_dict is not None:
        return json.dumps(result.json_dict, indent=2)

    if hasattr(result, "raw") and result.raw is not None:
        raw = result.raw
        if isinstance(raw, str):
            try:
                return json.dumps(json.loads(raw), indent=2)
            except json.JSONDecodeError:
                return raw
        if isinstance(raw, dict):
            return json.dumps(raw, indent=2)

    if hasattr(result, "model_dump"):
        return json.dumps(result.model_dump(by_alias=True), indent=2)

    if isinstance(result, dict):
        return json.dumps(result, indent=2)

    if isinstance(result, str):
        try:
            return json.dumps(json.loads(result), indent=2)
        except json.JSONDecodeError:
            return result

    return str(result)
