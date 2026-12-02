"""01-minimal-span — The smallest possible Langfuse trace.

WHY this matters
----------------
Before adding LLM calls, prompts, or evaluations, you need one working
trace in Langfuse.  This file is that proof-of-concept: a single timed
span with no dependencies beyond the SDK and your credentials.

Key concepts
------------
- A **trace** is created automatically when you open the first span.
- A **span** is a named, timed unit of work inside a trace.
- `start_observation()` opens the span; `.end()` closes it and records
  the duration.
- `langfuse.flush()` must be called before a script exits to ensure
  queued events are delivered (in long-running servers this is automatic).

Run
---
    uv run python main.py
"""

import os
import time

from langfuse import Langfuse, propagate_attributes
from dotenv import load_dotenv

load_dotenv()

# Create the Langfuse client.  Credentials come from the .env file.
# Every trace and span in this script will be sent to the project
# identified by these keys.
langfuse = Langfuse(
    public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
    secret_key=os.environ["LANGFUSE_SECRET_KEY"],
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# Tags set via propagate_attributes flow through to the trace so you
# can filter all module-01 traces in the Langfuse UI with one click.
with propagate_attributes(tags=["01-minimal-span"]):
    # Open a span.  Langfuse implicitly creates a new trace to hold it.
    # The name appears in the UI trace tree — pick something meaningful.
    span = langfuse.start_observation(
        name="01-minimal-span",
        as_type="span",
    )

    # Simulate work.  The SDK records real wall-clock time between
    # start_observation() and .end(), so latency appears in the dashboard.
    time.sleep(0.2)

    # Close the span.  Without this call the span never gets a finish
    # timestamp and remains "open" in Langfuse indefinitely.
    span.end()

# Flush queued events before the script exits.
# Langfuse batches sends asynchronously; flush() blocks until done.
langfuse.flush()
print("Span sent. Open http://localhost:3000 and check the Traces view.")
