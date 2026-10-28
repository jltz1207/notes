import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import e6
from e6 import *
from langchain_core.messages import trim_messages
calls = []
def counted(m):
    calls.append(len(m)); return with_system(m)
# per-round trim (3.5 style): counter calls per round
hist = []
print("== trim_messages per round (PINNED, budget 1728)")
for r in range(1, 16):
    calls.clear()
    rq = [SystemMessage(PINNED)] + hist + [question_of(r)]
    trim_messages(rq, max_tokens=INPUT_BUDGET, token_counter=lambda m: qwen_count(m, True) if calls.append(len(m)) is None else 0,
                  strategy="last", include_system=True, start_on="human")
    if r in (1, 10, 11, 12, 15): print(f"round {r}: counter calls={len(calls)}")
    if r <= 14: hist += [question_of(r), answer_of(r)]
print("== SummarizationMiddleware keep=('messages',7)")
model = ReplayModel(answers=[a for _, a in ROUNDS])
mw = SummarizationMiddleware(model=model, summarizer=fixed_summary, trigger=("tokens", INPUT_BUDGET),
                             token_counter=counted, keep=("messages", 7))
agent = create_agent(model=model, system_prompt=PINNED, middleware=[mw], checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "x"}}
for r in range(1, 16):
    calls.clear()
    agent.invoke({"messages": [question_of(r)]}, cfg)
    if r in (1, 10, 11, 12, 15): print(f"round {r}: counter calls={len(calls)} sizes={calls}")
