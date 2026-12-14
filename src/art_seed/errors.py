"""Error taxonomy.

ToolError and its subclasses are returned to the model as a tool result: the next model call can fix them.
LLMError and its subclasses are handled by the harness and never reach the model.
Any other exception is a harness bug and is allowed to crash the run.
"""


class ToolError(Exception):
    """A tool failed for a reason the model can fix (bad args, missing file, non-unique edit, timeout)."""


class PolicyViolation(ToolError):
    """The harness refused the call. The model is told, but it cannot override the decision."""


class LLMError(Exception):
    """Transport or API failure that survived retries."""


class ContextOverflowError(LLMError):
    """The request did not fit into the model's context window."""
