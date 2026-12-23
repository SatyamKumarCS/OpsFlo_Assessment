"""Usage: python cli.py "Pump P-101 is making a grinding noise" """

import json
import sys

from dotenv import load_dotenv
from openai import OpenAIError

from maintenance_agent.agent import AgentError, MaintenanceAgent


def main() -> int:
    load_dotenv()
    complaint = " ".join(sys.argv[1:])
    if not complaint:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        result = MaintenanceAgent.from_env().process(complaint)
    except (AgentError, ValueError, OpenAIError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
