"""E6: LangChain SummarizationMiddleware inside a real create_agent loop.

The chat model is a recording fake that replays the pre-written ACME answers,
and the summary text is a fixed string (summarizer=...), so no LLM is called.
Everything else (trigger check, cutoff, state rewrite, checkpointer) is the
real langchain 1.4.7 code path.
"""
import sys
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain.agents.middleware.summarization import DEFAULT_SUMMARY_PROMPT
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, get_buffer_string
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import InMemorySaver

from acme import *

SUMMARY = ("客戶陳小明（訂單 A-1024）先後詢問退貨、運費、保固、付款、發票、換貨等政策，"
           "都已依參考文件回答；目前沒有未完成的申請。")

SENT = []          # every request the model received (system included)
SUMMARIZED = []    # messages handed to the summarizer


class ReplayModel(BaseChatModel):
    """Fake chat model: records each request, replays the pre-written answer."""
    answers: list[str]
    i: int = 0
    report_usage: bool = False   # 模擬 ChatOllama：回報 usage_metadata 與 model_provider

    def _get_ls_params(self, stop=None, **kw):
        p = super()._get_ls_params(stop=stop, **kw)
        if self.report_usage:
            p["ls_provider"] = "ollama"
        return p

    @property
    def _llm_type(self) -> str:
        return "replay"

    def _generate(self, messages, stop=None, run_manager=None, **kw: Any) -> ChatResult:
        SENT.append(list(messages))
        text = self.answers[self.i] if self.i < len(self.answers) else "（第 15 輪回答，未使用）"
        self.i += 1
        msg = AIMessage(text)
        if self.report_usage:
            n_in = qwen_count(messages, add_generation_prompt=True)
            n_out = len(tok(text)["input_ids"]) + 1
            msg = AIMessage(text, usage_metadata={"input_tokens": n_in, "output_tokens": n_out,
                                                  "total_tokens": n_in + n_out},
                            response_metadata={"model_provider": "ollama"})
        return ChatResult(generations=[ChatGeneration(message=msg)])


def fixed_summary(messages):
    SUMMARIZED.append(list(messages))
    return SUMMARY


def with_system(messages):
    # 把 system 和 generation prompt 一起算進去，數字才等於實際送出的 request
    return qwen_count([SystemMessage(PINNED), *messages], add_generation_prompt=True)


def state_only(messages):
    # middleware 只拿到 state 裡的 messages，不含 system
    return qwen_count(messages, add_generation_prompt=True)


def run(label, report_usage=False, **mw_kwargs):
    SENT.clear(); SUMMARIZED.clear()
    model = ReplayModel(answers=[a for _, a in ROUNDS], report_usage=report_usage)
    mw = SummarizationMiddleware(model=model, summarizer=fixed_summary, **mw_kwargs)
    agent = create_agent(model=model, system_prompt=PINNED, middleware=[mw],
                         checkpointer=InMemorySaver())
    cfg = {"configurable": {"thread_id": "acme"}}
    print(f"\n== {label}")
    prev = None
    events = []
    for r in range(1, 16):
        n_sum_before = len(SUMMARIZED)
        agent.invoke({"messages": [question_of(r)]}, cfg)
        req = SENT[-1]
        ids = qwen_ids(req, True)
        sp = shared_prefix(prev, ids) if prev else 0
        compacted = len(SUMMARIZED) > n_sum_before
        first = req[1]
        tag = ""
        if compacted:
            tag = f" COMPACT(summarized {len(SUMMARIZED[-1])} msgs)"
            events.append(r)
        over = " OVER num_ctx" if len(ids) > NUM_CTX else (" OVER budget" if len(ids) > INPUT_BUDGET else "")
        print(f"round {r:2d}: sent={len(ids):5d} msgs={len(req):2d} shared_with_prev={sp:5d}"
              f" first_after_system={first.type}:{first.content[:16]!r}{tag}{over}")
        if compacted:
            print("   request roles:", [m.type for m in req])
        prev = ids
    st = agent.get_state(cfg)
    print("compactions at rounds:", events)
    msgs = st.values["messages"]
    print("final state msgs:", len(msgs), "| round-1 text in state:",
          any("我叫陳小明" in m.content for m in msgs), "| first state msg:", msgs[0].type,
          msgs[0].additional_kwargs, repr(msgs[0].content[:50]))
    hist = list(agent.get_state_history(cfg))
    print("checkpoints:", len(hist), "| any checkpoint still holds round-1 text:",
          any(any("我叫陳小明" in m.content for m in h.values.get("messages", [])) for h in hist))
    return events


# M0: 只設 trigger，其餘全用預設（count_tokens_approximately、keep 20 則）
run("M0 trigger=('tokens', 1728), defaults otherwise", trigger=("tokens", INPUT_BUDGET))

# M0b: 同 M0，但 model 回報 usage_metadata（模擬 ChatOllama）
run("M0b defaults + reported usage_metadata", report_usage=True, trigger=("tokens", INPUT_BUDGET))

# M1: token_counter 換成 Qwen，但只數 state（不含 system）
run("M1 + token_counter=state_only (no system)", trigger=("tokens", INPUT_BUDGET),
    token_counter=state_only)

# M2: token_counter 含 system，keep 仍是預設 20 則
run("M2 + token_counter=with_system, keep default 20 msgs", trigger=("tokens", INPUT_BUDGET),
    token_counter=with_system)

# M3: keep 改成 6 則
run("M3 keep=('messages', 6)", trigger=("tokens", INPUT_BUDGET),
    token_counter=with_system, keep=("messages", 6))

# M4: keep 改成 7 則
run("M4 keep=('messages', 7)", trigger=("tokens", INPUT_BUDGET),
    token_counter=with_system, keep=("messages", 7))

# M5: keep 用 token 數
run("M5 keep=('tokens', 600)", trigger=("tokens", INPUT_BUDGET),
    token_counter=with_system, keep=("tokens", 600))

# 摘要那一次 LLM 呼叫的 input 大小（預設 summary_prompt，套 Qwen template）
run("M4 again for summary-call size", trigger=("tokens", INPUT_BUDGET),
    token_counter=with_system, keep=("messages", 7))
to_sum = SUMMARIZED[0]
prompt = DEFAULT_SUMMARY_PROMPT.format(messages=get_buffer_string(to_sum, format="xml")).rstrip()
print("summary call: messages summarized =", len(to_sum),
      "| prompt tokens (Qwen template) =", qwen_count([HumanMessage(prompt)], True),
      "| default prompt alone =", qwen_count([HumanMessage(DEFAULT_SUMMARY_PROMPT.format(messages=""))], True))
print("summary message tokens:",
      qwen_count([SystemMessage(PINNED), HumanMessage(
          f"Here is a summary of the conversation to date:\n\n{SUMMARY}")]) - qwen_count([SystemMessage(PINNED)]))
