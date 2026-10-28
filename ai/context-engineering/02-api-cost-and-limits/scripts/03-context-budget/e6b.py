import e6
from e6 import *
from langchain_core.messages.utils import count_tokens_approximately
# 中介軟體在第 11–15 輪看到的 state（不含 system）用 approximate 數出多少
hist = []
for r in range(1, 16):
    state = hist + [question_of(r)]
    if r >= 11:
        print(f"round {r}: approx(state)={count_tokens_approximately(state)} real request={with_system(state)}")
    if r <= 14:
        hist += [question_of(r), answer_of(r)]
# 摘要呼叫：trim_tokens_to_summarize=1000
run("M6 keep 7 + trim_tokens_to_summarize=1000", trigger=("tokens", INPUT_BUDGET),
    token_counter=with_system, keep=("messages", 7), trim_tokens_to_summarize=1000)
to_sum = e6.SUMMARIZED[0]
prompt = DEFAULT_SUMMARY_PROMPT.format(messages=get_buffer_string(to_sum, format="xml")).rstrip()
print("M6 summarized msgs:", len(to_sum), "first:", to_sum[0].content[:12], "| prompt tokens:", qwen_count([HumanMessage(prompt)], True))
