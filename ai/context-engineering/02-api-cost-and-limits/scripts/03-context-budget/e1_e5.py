from langchain_core.messages import HumanMessage, SystemMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately
from acme import *

print("== E1a component sizes (Qwen2.5 template tokens)")
print("system only:", qwen_count([SystemMessage(SYSTEM)]))
print("pinned system only:", qwen_count([SystemMessage(PINNED)]))
base = qwen_count([SystemMessage(SYSTEM)])
pairs = []
for n in range(1, 15):
    pairs.append(qwen_count(full_history(n)) - qwen_count(full_history(n - 1)))
print("round 1 pair:", pairs[0])
print("round 2..14 pairs:", pairs[1:], "avg", round(sum(pairs[1:]) / 13, 1))
u2 = qwen_count([SystemMessage(SYSTEM), HumanMessage(ROUNDS[1][0])]) - base
doc2 = len(tok(POLICY_ROUNDS[0][1] + EXTRA[0])["input_ids"])
print("one user msg w/ doc (round 2):", u2, " doc text only:", doc2)
fq = qwen_count([SystemMessage(PINNED), HumanMessage(FINAL_Q)], True) - qwen_count([SystemMessage(PINNED)])
print("FINAL_Q incl. generation prompt:", fq)

print("\n== E1b request size per round, naive (system + all past rounds + FINAL_Q)")
print(f"num_ctx={NUM_CTX} num_predict={NUM_PREDICT} -> input must stay <= {NUM_CTX-NUM_PREDICT}")
for n in range(1, 15):
    req = full_history(n) + [HumanMessage(FINAL_Q)]
    size = qwen_count(req, add_generation_prompt=True)
    flag = ""
    if size > NUM_CTX:
        flag = " OVER num_ctx"
    elif size > NUM_CTX - NUM_PREDICT:
        flag = " OVER input budget"
    print(f"round {n+1:2d}: past rounds={n:2d} msgs={len(req):2d} input_tokens={size:5d}{flag}")

print("\n== E2 trim_messages variants on round 15")
print(f"INPUT_BUDGET = {NUM_CTX} - {NUM_PREDICT} - {MARGIN} = {INPUT_BUDGET}")
req = full_history(14) + [HumanMessage(FINAL_Q)]
cnt = lambda m: qwen_count(m, add_generation_prompt=True)
print(f"round 15 naive request: {len(req)} msgs, {cnt(req)} tokens")


def describe(name, out):
    sysk = isinstance(out[0], SystemMessage) and "ACME" in out[0].content
    first = out[1] if isinstance(out[0], SystemMessage) else out[0]
    has = any("A-1024" in m.content for m in out if not isinstance(m, SystemMessage))
    print(f"{name}: {len(out)} msgs, {cnt(out)} tokens, system kept={sysk}, "
          f"first history={first.type}:{first.content[:14]!r}, A-1024 in history={has}")
    return out


good = describe("A good", trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=cnt,
                                         strategy="last", include_system=True, start_on="human"))
nosys = describe("B no include_system", trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=cnt,
                                                       strategy="last", start_on="human"))
rendered = tok.apply_chat_template(convert_to_openai_messages(nosys), tokenize=False)
print("   B rendered head:", rendered[:110].replace("\n", "\\n"))
describe("C no start_on", trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=cnt,
                                         strategy="last", include_system=True))
req2 = [SystemMessage(PINNED)] + req[1:]
pinned = describe("A + PINNED", trim_messages(req2, max_tokens=INPUT_BUDGET, token_counter=cnt,
                                               strategy="last", include_system=True, start_on="human"))
print("A + PINNED: system has A-1024:", "A-1024" in pinned[0].content)

print("\n== E3 per-round trim (PINNED system, writing A), shared prefix vs previous round")
hist = []
prev_ids = None
for r in range(1, 16):
    req = [SystemMessage(PINNED)] + hist + [question_of(r)]
    before = cnt(req)
    sent = trim_messages(req, max_tokens=INPUT_BUDGET, token_counter=cnt,
                         strategy="last", include_system=True, start_on="human")
    ids = qwen_ids(sent, True)
    sp = shared_prefix(prev_ids, ids) if prev_ids else 0
    print(f"round {r:2d}: before={before:5d} sent={len(ids):5d} trimmed={before != len(ids)} shared_with_prev={sp}")
    if r in (10, 11) and prev_ids is not None or r == 11:
        pass
    if r == 11:
        print("   tokens 54..60 round10:", [tok.decode([t]) for t in prev_ids[53:60]])
        print("   tokens 54..60 round11:", [tok.decode([t]) for t in ids[53:60]])
    prev_ids = ids
    if r <= 14:
        hist += [question_of(r), answer_of(r)]

print("\n== E4 token_counter choices on round-15 naive request")
req = full_history(14) + [HumanMessage(FINAL_Q)]
print("qwen_count:", cnt(req))
print("count_tokens_approximately:", count_tokens_approximately(req))
from langchain_ollama import ChatOllama
local = ChatOllama(model="qwen2.5:1.5b", num_ctx=NUM_CTX, num_predict=NUM_PREDICT)
print("ChatOllama.get_num_tokens_from_messages:", local.get_num_tokens_from_messages(req))
approx_trim = trim_messages(req, max_tokens=INPUT_BUDGET, token_counter="approximate",
                            strategy="last", include_system=True, start_on="human")
print("approximate trim kept:", len(approx_trim), "msgs, real", cnt(approx_trim))

print("\n== E5 ChatAnthropic default max_tokens")
from langchain_anthropic import ChatAnthropic
for m in ["claude-opus-5-5", "claude-haiku-4-5", "claude-foo"]:
    print(m, ChatAnthropic(model=m, api_key="x").max_tokens)
