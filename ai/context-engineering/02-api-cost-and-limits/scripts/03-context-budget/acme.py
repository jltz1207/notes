"""ACME customer-service running example for 03-context-budget-in-apps.md.

All dialogue is pre-written (no model is called). Token counts use the
Qwen2.5-1.5B-Instruct tokenizer + chat template.
"""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, convert_to_openai_messages
from transformers import AutoTokenizer

NUM_CTX, NUM_PREDICT, MARGIN = 2048, 256, 64
INPUT_BUDGET = NUM_CTX - NUM_PREDICT - MARGIN  # 1728

tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")

SYSTEM = "你是 ACME 客服助理。一律用繁體中文回答，回答結尾加上「—ACME 助理」。"
PINNED = SYSTEM + "\n已知客戶資料：姓名 陳小明，訂單編號 A-1024。"
FINAL_Q = "請問我的訂單編號是多少？"

ROUND1 = (
    "我叫陳小明，訂單編號 A-1024。",
    "陳小明您好，已記下您的訂單編號 A-1024。請問今天有什麼可以幫您？—ACME 助理",
)

# (policy title, policy text, question, answer)
POLICY_ROUNDS = [
    ("退貨政策",
     "商品到貨後 7 天內可申請退貨，商品須保持全新、配件與包裝完整。客製化商品、已拆封的耗材與個人衛生用品不接受退貨。申請後 3 個工作天內會有物流人員到府收件，收件後 5 個工作天內完成檢查。",
     "我買的耳機想退貨，要怎麼申請？",
     "關於退貨：耳機到貨 7 天內、配件與包裝完整即可申請，申請後 3 個工作天內會到府收件，收件後 5 個工作天內完成檢查。—ACME 助理"),
    ("運費政策",
     "單筆訂單滿 1,000 元免運費，未滿 1,000 元收取運費 80 元。離島地區另加收 120 元。因商品瑕疵或寄錯商品而退貨時，來回運費由 ACME 負擔；因個人因素退貨時，退貨運費由客戶負擔。",
     "如果我退貨，運費誰出？",
     "關於運費：如果是商品瑕疵或寄錯，來回運費由 ACME 負擔；如果是個人因素退貨，退貨運費由您負擔。—ACME 助理"),
    ("保固政策",
     "3C 商品自購買日起享有 1 年保固，保固範圍為正常使用下發生的功能故障。人為損壞、進水、自行拆機與改裝不在保固範圍內。保固期內送修免收維修費，維修期間約 7 至 14 個工作天。",
     "耳機如果壞了有保固嗎？",
     "關於保固：耳機自購買日起有 1 年保固，正常使用下的故障可免費維修，約 7 至 14 個工作天；人為損壞或進水不在保固內。—ACME 助理"),
    ("付款政策",
     "支援信用卡、ATM 轉帳、超商代碼繳費與貨到付款。信用卡可分 3 期或 6 期零利率，單筆須滿 3,000 元。ATM 轉帳與超商代碼須在下單後 3 天內完成付款，逾期訂單會自動取消。貨到付款單筆上限 20,000 元。",
     "可以用信用卡分期嗎？",
     "關於付款：可以，信用卡單筆滿 3,000 元可分 3 期或 6 期零利率。—ACME 助理"),
    ("發票政策",
     "ACME 一律開立電子發票，可選擇存入會員載具、手機條碼載具或捐贈。需要統一編號的公司戶，請在結帳時填寫統編與抬頭，出貨後無法補開。發票開立後 48 小時內會寄到訂購人的電子郵件信箱。",
     "我需要公司統編的發票，可以事後補嗎？",
     "關於發票：統一編號要在結帳時填寫，出貨後就無法補開。發票會在開立後 48 小時內寄到您的信箱。—ACME 助理"),
    ("換貨政策",
     "到貨 7 天內發現商品瑕疵，可申請換同款商品，換貨不另收運費。同款缺貨時可改換等值商品或辦理退款。換貨申請核准後，新品會在舊品收回並檢查完成的隔天出貨，每筆訂單限換貨一次。",
     "耳機有雜音，可以換一副新的嗎？",
     "關於換貨：到貨 7 天內有瑕疵可換同款，不另收運費；舊品收回並檢查完成後隔天出貨新品。每筆訂單限換一次。—ACME 助理"),
    ("會員點數",
     "每消費 100 元累積 1 點，1 點可折抵 1 元。點數自取得日起 1 年內有效，到期自動失效。點數不能兌換現金，退貨時該筆訂單所得的點數會一併扣回。生日當月消費可獲得雙倍點數。",
     "我的點數會過期嗎？",
     "關於點數：點數自取得日起 1 年內有效，到期會自動失效；生日當月消費可拿雙倍點數。—ACME 助理"),
    ("配送時間",
     "現貨商品在付款完成後 1 個工作天內出貨，一般地區出貨後 1 至 2 天送達，離島地區約 3 至 5 天。預購商品依商品頁標示的日期出貨。可指定上午、下午或晚上配送，但不能指定日期，週日不配送。",
     "我週日在家，可以週日送嗎？",
     "關於配送：週日不配送，也不能指定日期，但可以指定上午、下午或晚上的時段。—ACME 助理"),
    ("取消訂單",
     "訂單在出貨前可以在會員中心直接取消，已出貨的訂單無法取消，只能在到貨後申請退貨。預購商品在出貨前隨時可以取消。取消後若已付款，款項會依原付款方式退回，作業時間約 3 至 7 個工作天。",
     "已經出貨了還能取消嗎？",
     "關於取消：已出貨的訂單無法取消，只能在到貨後申請退貨；出貨前可以在會員中心直接取消。—ACME 助理"),
    ("退款政策",
     "退貨檢查完成後開始退款。信用卡付款會退回原信用卡，約 7 至 14 個工作天入帳；ATM 與超商付款會退到客戶指定的銀行帳戶，約 5 個工作天。退款金額會扣除已使用的點數折抵與個人因素退貨的運費。",
     "退款多久會入帳？",
     "關於退款：信用卡約 7 至 14 個工作天入帳，ATM 或超商付款約 5 個工作天退到您指定的帳戶。—ACME 助理"),
    ("門市自取",
     "結帳時可選擇全台 35 間門市自取，免運費。商品到店後會發送簡訊通知，請在 7 天內攜帶證件與取貨簡訊到店取貨，逾期未取的訂單會自動取消並退款。代他人取貨需出示訂購人的授權簡訊。",
     "可以請朋友幫我去門市取貨嗎？",
     "關於自取：可以，朋友到店時要出示訂購人的授權簡訊。請在到店通知後 7 天內取貨。—ACME 助理"),
    ("贈品政策",
     "活動贈品數量有限，送完為止，贈品不能指定款式、也不能折換現金。退貨時必須連同贈品一起退回；贈品已使用或遺失時，會依贈品標示價格從退款中扣除。贈品本身不提供保固與換貨服務。",
     "退貨的話贈品也要退嗎？",
     "關於贈品：要，退貨時贈品必須一起退回；如果贈品已使用或遺失，會依標示價格從退款中扣除。—ACME 助理"),
    ("客服時間",
     "線上客服服務時間為每天上午 9 點到晚上 9 點，國定假日照常服務。客服電話服務時間為週一到週五上午 9 點到下午 6 點。非服務時間的留言，會在下一個服務時段開始後 4 小時內回覆。",
     "晚上 10 點還能找真人客服嗎？",
     "關於客服時間：線上客服到晚上 9 點，晚上 10 點的留言會在隔天上午 9 點開始服務後 4 小時內回覆。—ACME 助理"),
]


# one more sentence per policy, to bring each document to ~100 tokens
EXTRA = [
    "退貨申請請在會員中心的「我的訂單」頁面提出，並上傳商品外觀照片。",
    "超商取貨的訂單同樣適用以上規則，運費於結帳時一併計算。",
    "送修時請附上購買證明，沒有購買證明的商品以出廠日期起算保固。",
    "海外發行的信用卡不支援分期，付款失敗時請改用其他付款方式。",
    "已開立的發票如需作廢或折讓，請在收到發票後 7 天內聯絡客服。",
    "換貨時請將舊品連同原包裝與配件一起交給物流人員。",
    "點數使用上限為單筆訂單金額的 30%，可與折價券同時使用。",
    "遇到颱風或大型連假時，配送時間可能延後 1 至 3 天。",
    "部分取消（只取消訂單內的其中一項商品）目前不支援，需整筆取消後重新下單。",
    "退款完成後會寄送電子郵件通知，可在會員中心查詢退款進度。",
    "門市營業時間依各門市公告為準，部分門市週一公休。",
    "同一位會員在同一檔活動中，最多只能領取 1 份贈品。",
    "客服電話在農曆春節期間暫停服務，線上客服照常服務。",
]


def user_text(title, doc, question):
    return f"[參考文件：{title}]\n{doc}\n\n問題：{question}"


def rounds():
    """List of (user_text, ai_text) for rounds 1..14."""
    out = [ROUND1]
    for (title, doc, q, a), extra in zip(POLICY_ROUNDS, EXTRA):
        out.append((user_text(title, doc + extra, q), a))
    return out


ROUNDS = rounds()
assert len(ROUNDS) == 14


def full_history(n, system=SYSTEM):
    """System + first n finished rounds."""
    msgs = [SystemMessage(system)]
    for u, a in ROUNDS[:n]:
        msgs += [HumanMessage(u), AIMessage(a)]
    return msgs


def question_of(round_no):
    """User message sent in round `round_no` (1..15)."""
    return HumanMessage(FINAL_Q if round_no == 15 else ROUNDS[round_no - 1][0])


def answer_of(round_no):
    return AIMessage(ROUNDS[round_no - 1][1])


def qwen_ids(messages, add_generation_prompt=False):
    ids = tok.apply_chat_template(convert_to_openai_messages(messages),
                                  add_generation_prompt=add_generation_prompt, tokenize=True)
    return list(ids["input_ids"] if hasattr(ids, "keys") else ids)


def qwen_count(messages, add_generation_prompt=False):
    # 套 Qwen2.5 chat template 後的 token 數；沒有 tool 時和 Ollama 的 prompt_eval_count 一致
    return len(qwen_ids(messages, add_generation_prompt))


def shared_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n
