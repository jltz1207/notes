from langchain_core.messages import (AIMessage, HumanMessage, SystemMessage,
                                     convert_to_openai_messages, trim_messages)
from transformers import AutoTokenizer

from acme import ROUNDS  # 第 1–14 輪預寫好的 (user, assistant) 對話

# ① 預算：window − 輸出 − 邊際
NUM_CTX, NUM_PREDICT, MARGIN = 2048, 256, 64
INPUT_BUDGET = NUM_CTX - NUM_PREDICT - MARGIN  # 1728

SYSTEM = "你是 ACME 客服助理。一律用繁體中文回答，回答結尾加上「—ACME 助理」。"
FINAL_Q = "請問我的訂單編號是多少？"

# ② token_counter：用模型自己的 tokenizer + chat template 數
tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")


def qwen_count(messages):
    # add_generation_prompt=True：連 assistant 開頭標記一起算，等於實際送出的 request
    ids = tok.apply_chat_template(convert_to_openai_messages(messages),
                                  add_generation_prompt=True, tokenize=True)
    return len(ids["input_ids"] if hasattr(ids, "keys") else ids)


# ③ 第 15 輪、還沒裁剪的 request：system + 第 1–14 輪 + 這輪問題
req = [SystemMessage(SYSTEM)]
for user, assistant in ROUNDS:
    req += [HumanMessage(user), AIMessage(assistant)]
req.append(HumanMessage(FINAL_Q))
print(f"INPUT_BUDGET = {NUM_CTX} - {NUM_PREDICT} - {MARGIN} = {INPUT_BUDGET}")
print(f"before trim: {len(req)} msgs, {qwen_count(req)} tokens")


# ④ 裁剪：保留 system，從最新往回放，歷史從使用者訊息開始
trimmed = trim_messages(
    req,
    max_tokens=INPUT_BUDGET,
    token_counter=qwen_count,
    strategy="last",
    include_system=True,
    start_on="human",
)

# 看四件事：大小、system 還在不在、歷史從誰開始、第 1 輪還在不在
first = trimmed[1]
print(f"after trim : {len(trimmed)} msgs, {qwen_count(trimmed)} tokens")
print(f"system kept: {isinstance(trimmed[0], SystemMessage)}")
print(f"first history: {first.type} | {first.content[:20]!r}")
print(f"A-1024 in history: {any('A-1024' in m.content for m in trimmed[1:])}")
